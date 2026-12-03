"""Narrated echo: the player's own action told as one natural Dutch sentence (docs/design/02-narrated-echo.md).

An echo is filled from item and NPC data (`number`, `pronoun`, `indef`, `npc_pronoun` ...), optionally followed by
one reaction from the person involved, and then by the existing status line. It is reading input only: never graded,
never evidence. Every Dutch word lives in `resources/content/engine/echo.json` (writer). While that file is missing,
empty or damaged, or a variant cannot be filled from known data, nothing is printed here and the caller prints
the terse line it printed before (`act` returns False). Nothing is ever guessed: a field whose data is unknown makes
the variants that use it unavailable.

Content shape of `echo.json` (all sections optional):
    person_titles           list of lower-case title words (bewaker, koopvrouw ...)           [R4]
    echo.<action>           list of variants (a string, or {"text": ..., "tags": [...]})
    item.<item_id>.<action> optional item-specific variants, preferred over echo.<action>
    item_group.<name>       {"items": [item ids], "<action>": variants}: one block for several items; used after
                            the item's own variants and before echo.<action>
    reaction.<event>.<manner>[.bekend]   generic reaction pools, `manner` in MANNERS
    status.<key>            status line printed after the echo: the money column's key (`betaald`, `ontvangen`; {price});
                            `over` ({left}) / `leeg` the money left; `honger`/`verzadigd`, `dorst`/`gelest` after eet/drink
    (item-only actions, `vul`: no echo.vul; only item.water.vul and item.lampolie.vul)
    messages.<key>          texts of the `vertelling` command
Template fields: see FIELDS. The variant memory lives on the Game object (per session), never in the save.
"""
from functools import cache
import json
import os
from pathlib import Path
from typing import NamedTuple
import random
import re

from taalreiziger.paths import DATA_DIR
from taalreiziger.paths import CONTENT_DIR
from taalreiziger.engine.money import _Value, money, number, purse
from taalreiziger.language import person_names
from taalreiziger.terminal_colors import spoken_line

CONTENT_FILE = CONTENT_DIR / 'engine' / 'echo.json'

MODES = ('volledig', 'kort', 'uit')
DEFAULT_MODE = 'volledig'
SETTING_COMMAND = 'vertelling'
MANNERS = ('vriendelijk', 'formeel', 'druk', 'nors')
DEFAULT_MANNER = 'vriendelijk'
EVENTS = ('bedankt', 'verkoopt', 'koopt_in', 'weigert', 'begroet')
KNOWN_ONLY_EVENTS = frozenset({'begroet'})    # [R31] only `.bekend` pools: a stranger is not greeted


class Action(NamedTuple):
    """One row of the action table (spec 02, 10.1). The validator reads the same table."""
    minimum: int                  # minimum variants of the generic list
    person: bool = False          # a person is part of the echo
    count: bool = False           # [R20] the hook passes a count
    money: str | None = None      # money column: the `status.<key>` price line of a payment (`betaald`) or a receipt
    need: str | None = None       # `honger` | `dorst`: the hook passes `need_left`, the status line follows the echo
    items: tuple | None = None    # item-only action: no generic list, only `item.<id>.<action>` for these ids
    exclusive: tuple = ()         # [B4] items that never use the generic list or a group (`owned_horse`): only their own list


ACTIONS = {
    'neem': Action(5), 'koop': Action(5, count=True, money='betaald', exclusive=('owned_horse',)),     # D1: `koop <aantal> <ding>` passes a count
    'verkoop': Action(3, count=True, money='ontvangen', exclusive=('owned_horse',)),     # E1: `verkoop <aantal> <ding>` passes a count
    'in_rugzak': Action(5), 'uit_rugzak': Action(3),
    'geef': Action(5, True), 'bied_aan': Action(3, True),
    'draag': Action(3), 'trek_uit': Action(3), 'eet': Action(5, need='honger'), 'drink': Action(3, need='dorst'),
    'vul': Action(3, items=('water', 'lampolie')),
    # B4: doors (a fixture is the item) and the stable (`paard voer`: item-only, the horse; paid, or free with a feed voucher)
    'open': Action(3), 'ontgrendel': Action(3),
    'voer': Action(3, money='betaald', items=('owned_horse',)),
}
# Actions whose hook sometimes charges nothing (the feed voucher): one variant has to work without `{price}`.
SOMETIMES_FREE = frozenset({'voer'})
# need -> the status key used when nothing is left (at 0), the other key is used while some remains
NEEDS = {'honger': 'verzadigd', 'dorst': 'gelest'}
REACTION_MIN = 3
EXCLUSIVE_MINIMUM = 3     # [B4] the own list of an exclusive item (the horse): at least 3 variants and a safe one
# D2 (Marcio, 2026-12-03, "D2 yes"): the answer echoes of `werk antwoord` and `opdracht antwoord` are shown whatever
# `vertelling` says (also `kort` and `uit`), as the museum interview is. The quest reaction that goes with them
# (`answer_reaction`) is narration and shows only in `volledig`. Set the constant to False and `uit` gives the old
# lines again.
ANSWER_ECHO_ALWAYS = True
REPEAT_GUARD = 3          # the third identical action in a row and later show the `kort` form
RECENT_WINDOW = 2
COUNT_MINIMUM = 3                 # the generic list of an action with a count column: variants that name the count
MAX_ECHO_CHARS = 120
MAX_REACTION_CHARS = 160

ITEM_FIELDS = frozenset({'item', 'Item', 'item_bare', 'item_een', 'item_deze', 'it', 'It', 'it_subj'})
PERSON_FIELDS = frozenset({'person', 'Person', 'p_subj', 'P_subj', 'p_obj', 'p_poss'})
AGREEMENT_FIELDS = frozenset({'n', 'p'})        # {n:ligt|liggen}, {p:je|u}
EXTRA_FIELDS = frozenset({'price', 'count', 'left'})
COUNT_FIELDS = frozenset({'count', 'item_count'})   # [R20] only in an action whose hook passes a count (ACTIONS, third column)
FIELDS = ITEM_FIELDS | PERSON_FIELDS | AGREEMENT_FIELDS | EXTRA_FIELDS | {'item_count'}
SAFE_FIELDS = frozenset({'item', 'Item', 'Person', 'price'})   # present whenever the data is valid (4.5)

FIELD = re.compile(r'\{([A-Za-z_]+)(?::([^{}]*))?\}')
ARTICLE = re.compile(r'^(de|het|een)\s+', re.IGNORECASE)
LOWER_ARTICLE = re.compile(r'^(de|het) (\S.*)$')
PREPOSITIONS = frozenset({'van', 'met', 'voor', 'uit', 'in', 'op', 'aan', 'bij', 'zonder', 'tegen', 'naar', 'om'})
SUBJECT = {'hem': 'hij', 'ze': 'ze', 'het': 'het'}
PERSON_PRONOUNS = {'zij': ('ze', 'haar', 'haar'), 'hij': ('hij', 'hem', 'zijn')}


# --- helpers shared by the whole game ------------------------------------------------------------------

def capitalize_first(text):
    """Capitalise the first letter of `text` and change nothing else (`de Speld van Twee Vakken` becomes
    `De Speld van Twee Vakken`). Dutch *ij* is one letter: `ijs` becomes `IJs`. Leading punctuation is skipped."""
    text = str(text)
    for at, char in enumerate(text):
        if char.isalnum():
            if text[at:at + 2].lower() == 'ij':
                return text[:at] + 'IJ' + text[at + 2:]
            return text[:at] + char.upper() + text[at + 1:]
    return text


def name_key(text):
    """A name as the code compares it: no leading article, no case. `Gewaxte verzendkoker`, `de gewaxte
    verzendkoker` and `De gewaxte verzendkoker` have the same key, so code that matches on an item's `nl`
    does not depend on its capital or its article."""
    return ARTICLE.sub('', ' '.join(str(text).split())).casefold()


# --- content ---------------------------------------------------------------------------------------------

_override = None


def use_content(data):
    """Tests: replace the content (a dict), or pass None to read `echo.json` again."""
    global _override
    _override = data
    _file_content.cache_clear()


@cache
def _file_content():
    from taalreiziger.content_loader import read_content

    try:
        data = read_content(CONTENT_FILE) if CONTENT_FILE.is_file() else {}
    except (ValueError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def content():
    data = _override if _override is not None else _file_content()
    return data if isinstance(data, dict) else {}


def _section(*path):
    node = content()
    for step in path:
        node = node.get(step) if isinstance(node, dict) else None
    return node


def variant_text(variant):
    """The text of one variant, or None when the entry is not a usable variant."""
    if isinstance(variant, dict):
        variant = variant.get('text')
    return variant if isinstance(variant, str) and variant.strip() else None


def variants_of(node):
    return [text for text in map(variant_text, node)] if isinstance(node, list) else []


def message(key, **fields):
    text = _section('messages', key)
    if not isinstance(text, str) or not text:
        return None
    try:
        return text.format(**fields)
    except Exception:  # a damaged text ({mode.foo}, {0}, a bad format spec) never crashes the game
        return None


# --- lexicon -----------------------------------------------------------------------------------------------

@cache
def _lexicon():
    try:
        data = json.loads((DATA_DIR / 'noun_lexicon.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def head_index(words):
    """The position of the head noun in a list of words: before the first preposition, else the last word."""
    for at, word in enumerate(words):
        if at and word in PREPOSITIONS:
            return at - 1
    return max(len(words) - 1, 0)


def head_noun(bare):
    """The head noun of a bare name: the word before the first preposition, else the last word."""
    words = bare.split()
    return words[head_index(words)] if words else ''


# --- item and person facts ------------------------------------------------------------------------------------

class Item:
    """What is known about one item. A value is None when unknown; nothing is guessed (4.5)."""

    def __init__(self, record):
        record = record or {}
        nl = record.get('nl') or record.get('name')
        self.id = record.get('id', '')
        self.nl = nl if isinstance(nl, str) and nl.strip() else None
        self.proper = record.get('proper') is True
        match = LOWER_ARTICLE.match(self.nl) if self.nl else None
        self.article = match.group(1) if match else None
        self.bare = match.group(2) if match else None
        if self.nl and not match and self.proper and self.nl[0].isupper() and not re.match(r'(De|Het) ', self.nl):
            self.bare = self.nl          # a proper name without an article (`Prisma`)
        lexicon = _lexicon().get(head_noun(self.bare), {}) if self.bare and not self.proper else {}
        self.number = self._number(record, lexicon)
        self.pronoun = self._pronoun(record, lexicon)
        self.countable = record.get('countable') if isinstance(record.get('countable'), bool) else None
        indef = record.get('indef')
        self.indef = indef if isinstance(indef, str) and indef.strip() else None
        plural = record.get('plural')
        self.plural = plural.strip() if isinstance(plural, str) and plural.strip() else None
        indef_number = record.get('indef_number')
        self.indef_number = indef_number if self.indef and indef_number in ('sg', 'pl') else None

    def _number(self, record, lexicon):
        if record.get('number') in ('sg', 'pl'):
            return record['number']
        if self.article == 'het':
            return 'sg'                  # a plural takes `de`, so a `het` name is singular
        if lexicon.get('pluralOf'):
            return 'pl'
        return None

    def _pronoun(self, record, lexicon):
        explicit = record.get('pronoun') if record.get('pronoun') in ('hem', 'ze', 'het') else None
        if self.number == 'pl':
            return 'ze' if explicit in (None, 'ze') else None
        if self.article == 'het' and self.number == 'sg':
            return 'het' if explicit in (None, 'het') else None
        if explicit:
            if self.article == 'de' and explicit == 'het':
                return None
            return explicit
        inherited = lexicon.get('pronoun')
        if (inherited in ('hem', 'ze') and self.article == 'de' and not lexicon.get('pluralOf')
                and self.number != 'pl'):
            return inherited
        return None

    # name forms ---------------------------------------------------------------------------------------
    def item(self):
        if self.nl is None or (self.article is None and not (self.proper and self.bare)):
            return None
        return self.nl

    def item_bare(self):
        return self.bare if self.article and not self.proper else None

    def item_een(self):
        if self.proper or self.item() is None:
            return None
        if self.indef:
            return self.indef
        if self.bare is None or self.number is None or self.countable is not True:
            return None
        if self.number == 'pl':
            return self.bare
        first = self.bare.split()[0]
        if self.article == 'het' and len(self.bare.split()) > 1 and first.endswith('e'):
            return None                  # `het groene vest` needs `indef` (no -e after `een` before a het-word)
        return 'een ' + self.bare

    def item_plural(self):
        """[R20] The item's plural phrase without a count (*broden*, *porties drinkwater*): its own `plural` field, else
        the bare name with its head noun replaced by the lexicon plural. None for a proper name, for a mass noun
        without `plural`, and when the lexicon has no plural for the head noun."""
        if self.proper or self.bare is None:
            return None
        if self.plural:
            return self.plural
        if self.number == 'pl' and self.indef_number == 'sg':
            return None                  # a pair (*een paar leren laarzen*): three of them are 3 *paar*, which needs `plural`
        if self.countable is False:
            return None
        if self.number == 'pl':
            return self.bare
        words = self.bare.split()
        at = head_index(words)
        plural = _lexicon().get(words[at], {}).get('plural')
        if not (isinstance(plural, str) and plural.strip()):
            return None
        words[at] = plural
        return ' '.join(words)

    def item_count(self, count, argument=None):
        """[R20] 1: `item_een`; above 1: the count in the form the field names plus the plural phrase. 0: unknown.
        The form `kort` prints no count at all, so it is unknown at every count (filler and validator agree)."""
        if argument == 'kort':
            return None
        if count == 1:
            text = self.item_een()
        else:
            plural = self.item_plural() if count > 1 else None
            number_text = typed_value(number(count), argument) if plural and not (argument and '|' in argument) else None
            text = f'{number_text} {plural}' if number_text and plural else None
        return capitalize_first(text) if text and argument and argument[:1].isupper() else text

    def counted_digits(self, count):
        """The counted phrase in digits (*3 broden*), for texts of the engine itself (spec 03 system lines)."""
        return self.item_count(count, 'cijfer')

    def item_deze(self):
        if self.proper or self.bare is None or self.number is None or self.countable is False:
            return None                  # *deze lampolie*: a mass noun takes no `deze`
        return ('dit ' if self.article == 'het' and self.number == 'sg' else 'deze ') + self.bare


def person_title_words():
    """The lower-case title words of echo.json (`person_titles`), as a set."""
    return frozenset(str(title).casefold() for title in (_section('person_titles') or ()) if isinstance(title, str))


class Person:
    def __init__(self, record):
        record = record or {}
        npc = record.get('npc')
        self.npc = npc if isinstance(npc, str) and npc.strip() else None
        pronoun = record.get('npc_pronoun')
        self.pronouns = PERSON_PRONOUNS.get(pronoun)
        register = record.get('npc_register')
        self.register = register if register in ('je', 'u') else None
        manner = record.get('npc_manner')
        self.manner = manner if manner in MANNERS else DEFAULT_MANNER
        short = record.get('npc_short_name')
        self.short = short.strip() if isinstance(short, str) and short.strip() else None
        reactions = record.get('npc_reactions')
        self.reactions = reactions if isinstance(reactions, dict) else {}

    def person(self):
        """[R4] Never title + name as the raw `npc` value mid-sentence."""
        if self.npc is None:
            return None
        return person_names.lower_title(self.npc, person_title_words(), self.short)

    def Person(self):
        known = self.person()
        return capitalize_first(known) if known else self.npc


# --- filling a template ---------------------------------------------------------------------------------------

def parse_fields(template):
    """[(name, argument or None)] of every field in `template`."""
    return [(match.group(1), match.group(2)) for match in FIELD.finditer(template)]


def pair(argument):
    parts = argument.split('|') if argument is not None else []
    return parts if len(parts) == 2 and all(part.strip() for part in parts) else None


def ambiguous_agreement(names):
    """[R2] `{item_een}` together with `{item}`, `{Item}` or `{item_deze}` and an `{n:...}` field."""
    if 'item_count' in names and 'n' in names and bool({'item', 'Item', 'item_deze', 'item_een'} & set(names)):
        return True                      # [R20] `{item_count}` names the item itself
    return ('item_een' in names and 'n' in names and bool({'item', 'Item', 'item_deze'} & set(names)))


def typed_value(found, argument):
    """One extra field. A typed value (`money`, `purse`, `number` of src/taalreiziger/engine/money.py) reads the form from the
    field's argument, exactly as in the other texts (`{price:cijfer}`, `{left:kort}`, `{count:woord}`, `{left:blijft|blijven}`).
    Echo texts predate the formatter: there a bare `{price}` or `{left}` (money, purse) prints the `cijfer` form, as
    the old coin label did; a bare `{count}` prints the count. A form the value cannot print (an empty purse, `kort`
    on a count, an unknown form) makes the variant unavailable. A plain string takes no argument."""
    if not isinstance(found, _Value):
        return str(found) if argument is None else None
    try:
        if argument is None:
            return format(found, 'cijfer' if isinstance(found, (money, purse)) else '')
        return format(found, argument)
    except ValueError:
        return None


def fits_count(template, count):
    """A variant describes one item unless it names the count: at a count other than 1 (a hook that passed one) a
    variant without {count} or {item_count} is unavailable. No count, or a count of 1: every variant fits."""
    if count is None or count == 1:
        return True
    return bool({name for name, _ in parse_fields(template)} & COUNT_FIELDS)


def reaction_fits_count(template, count):
    """A reaction (an NPC's answer to a purchase) at a count other than 1: only a variant that speaks of a single item
    (an item field and no count field) is unavailable; a reaction with no item field fits every count."""
    if count is None or count == 1:
        return True
    names = {name for name, _ in parse_fields(template)}
    return bool(names & COUNT_FIELDS) or not names & ITEM_FIELDS


def count_of(extra):
    """The count a hook passed (`count=number(n)`, or a plain int) as an int, else None."""
    found = (extra or {}).get('count')
    if isinstance(found, number):
        return found.n
    return found if isinstance(found, int) and not isinstance(found, bool) and found >= 0 else None


def fill(template, item=None, person=None, extra=None):
    """The template filled from known data, or None when any field is unknown (never a half-filled text)."""
    fields = parse_fields(template)
    names = {name for name, _ in fields}
    if ambiguous_agreement(names):
        return None
    extra = extra or {}
    item = item if isinstance(item, Item) else (Item(item) if item else None)
    person = person if isinstance(person, Person) else (Person(person) if person else None)
    count = count_of(extra)
    number = None
    if item:
        number = item.number
        if names & {'item_een', 'item_count'} and item.indef_number:
            number = item.indef_number
    if count is not None and names & COUNT_FIELDS:
        if count != 1:
            number = 'pl'                # `{n}` follows the count; at 1 it keeps the item's number

    def value(name, argument):
        if name == 'item_count':
            return item.item_count(count, argument) if item and count is not None else None
        if name in ITEM_FIELDS:
            if item is None:
                return None
            if name == 'item':
                return item.item()
            if name == 'Item':
                return capitalize_first(item.item()) if item.item() else None
            if name == 'item_bare':
                return item.item_bare()
            if name == 'item_een':
                return item.item_een()
            if name == 'item_deze':
                return item.item_deze()
            if item.pronoun is None:
                return None
            if name == 'it':
                return item.pronoun
            subject = SUBJECT[item.pronoun]
            return capitalize_first(subject) if name == 'It' else subject
        if name in PERSON_FIELDS:
            if person is None:
                return None
            if name == 'person':
                return person.person()
            if name == 'Person':
                return person.Person()
            if person.pronouns is None:
                return None
            subj, obj, poss = person.pronouns
            return {'p_subj': subj, 'P_subj': capitalize_first(subj), 'p_obj': obj, 'p_poss': poss}[name]
        if name == 'n':
            forms = pair(argument)
            return forms[0 if number == 'sg' else 1] if forms and number in ('sg', 'pl') else None
        if name == 'p':
            forms = pair(argument)
            if not forms or person is None or person.register is None:
                return None
            return forms[0 if person.register == 'je' else 1]
        if name in extra and extra[name] is not None:
            return typed_value(extra[name], argument)
        return None

    def replace(match):
        found = value(match.group(1), match.group(2))
        if found is None:
            raise LookupError(match.group(0))
        return found

    try:
        text = FIELD.sub(replace, template)
    except LookupError:
        return None
    return None if '{' in text or '}' in text else text


# --- state, selection ---------------------------------------------------------------------------------------

RNG = random.Random()
if os.environ.get('TAALREIZIGER_ECHO_SEED', '').lstrip('-').isdigit():    # reproducible transcripts (tools/play.py)
    RNG.seed(int(os.environ['TAALREIZIGER_ECHO_SEED']))


def seed(value):
    RNG.seed(value)


def _state(game):
    state = getattr(game, 'echo_state', None)
    if state is None:
        state = {'recent': {}, 'last_reaction': {}, 'last_action': None, 'streak': 0, 'command': 0, 'last_command': 0,
                 'visit_room': None, 'visit_known': set(), 'talked': set()}      # [R32] the visit: session only
        try:
            game.echo_state = state
        except AttributeError:
            pass
    return state


def begin_command(game):
    """Called once for every command the player types: an echo only continues a streak (the repeat guard) when
    the previous command was the same echo, so any other command, refused or not, starts the count again."""
    state = _state(game)
    state['command'] += 1
    room = game.s.get('room') if isinstance(getattr(game, 's', None), dict) else None
    if room != state.get('visit_room'):        # [R32] a command starts in another room: a new visit
        state['visit_room'] = room
        state['talked'] = set()
        state['visit_known'] = _known_people(game)


def mode_of(save):
    settings = save.get('magicSettings') if isinstance(save, dict) else None
    value = settings.get('echo', DEFAULT_MODE) if isinstance(settings, dict) else DEFAULT_MODE
    return value if value in MODES else DEFAULT_MODE


def pick(game, key, templates, item, person, extra, *, avoid=None, counted=False):
    """Choose one filled variant of `templates`: unknown data drops a variant, the last RECENT_WINDOW choices
    for `key` are skipped (fewer when the key has fewer than 3 variants). Returns (index, template, text) or None.
    `counted=True` (an echo variant): at a count other than 1 only variants that name the
    count are available (`fits_count`), so a pool without one falls through to the next pool. `counted='reaction'`: only a variant about a single item
    (an item field, no count field) is unavailable."""
    count = count_of(extra) if counted else None
    fits = reaction_fits_count if counted == 'reaction' else fits_count
    filled = [(index, text) for index, template in enumerate(templates)
              if template and fits(template, count) and (text := fill(template, item, person, extra)) is not None]
    if not filled:
        return None
    recent = _state(game)['recent'].setdefault(key, [])
    window = RECENT_WINDOW if len(templates) >= 3 else max(len(templates) - 1, 0)
    pool = [entry for entry in filled if entry[0] not in recent[-window:]] if window else filled
    if avoid is not None:
        pool = [entry for entry in pool if entry[1] != avoid] or pool
    if not pool:
        pool = [entry for entry in filled if entry[0] != (recent[-1] if recent else None)] or filled
    index, text = RNG.choice(pool)
    recent.append(index)
    del recent[:-RECENT_WINDOW]
    return index, templates[index], text


def echo_pools(action, item_id):
    """[(memory key, variants)]: the item's own variants first, then the generic ones of the action."""
    pools = []
    specific = variants_of(_section('item', item_id, action)) if item_id else []
    if specific:
        pools.append((f'item.{item_id}.{action}', specific))
    if item_id and action in ACTIONS and item_id in ACTIONS[action].exclusive:
        return pools              # an exclusive item (the horse) never falls back to the generic or a group text
    groups = _section('item_group')
    for name, group in (groups.items() if isinstance(groups, dict) and item_id else ()):
        members = group.get('items') if isinstance(group, dict) else None
        shared = variants_of(group.get(action)) if isinstance(members, list) and item_id in members else []
        if shared:
            pools.append((f'item_group.{name}.{action}', shared))
    if not (action in ACTIONS and ACTIONS[action].items is not None):      # an item-only action has no generic list
        pools.append((f'echo.{action}', variants_of(_section('echo', action))))
    return pools


def reaction_pool(event, person, known):
    """Candidate pools in order of precedence below the quest's own: the NPC's, then the generic ones."""
    pools = []
    own = variants_of(person.reactions.get(event)) if person else []
    if own:
        pools.append(('npc.%s.%s' % (person.npc, event), own))
    manner = person.manner if person else DEFAULT_MANNER
    by_manner = _section('reaction', event)
    by_manner = by_manner if isinstance(by_manner, dict) else {}
    for name in dict.fromkeys((manner, DEFAULT_MANNER)):
        if event in KNOWN_ONLY_EVENTS and not known:
            continue
        if known:
            pools.append((f'reaction.{event}.{name}.bekend', variants_of(by_manner.get(name + '.bekend'))))
        if event not in KNOWN_ONLY_EVENTS:
            pools.append((f'reaction.{event}.{name}', variants_of(by_manner.get(name))))
    return [(key, templates) for key, templates in pools if templates]


def react(game, event, item, person, extra, *, quest_variants=None, known=False):
    """One reaction text: the quest's own, else the NPC's, else generic. Never the same twice in a row for one NPC."""
    state = _state(game)
    who = person.npc if person else ''
    previous = state['last_reaction'].get(who)
    pools = []
    if quest_variants:
        pools.append(('quest.' + event, variants_of(quest_variants)))
    pools.extend(reaction_pool(event, person, known))
    for key, templates in pools:
        chosen = pick(game, key, templates, item, person, extra, avoid=previous, counted='reaction')
        if chosen:
            state['last_reaction'][who] = chosen[2]
            return chosen[2]
    return None


# --- records the hooks hand to `act` ----------------------------------------------------------------------------

# The delivery parcel has no inventory entry. An item `delivery_parcel` in resources/data/items/ replaces this record.
HANDIN_PARCEL = {'id': 'delivery_parcel', 'nl': 'het pakket', 'number': 'sg', 'countable': True, 'pronoun': 'het'}


def item_record(save, key, *trade_records):
    """The record of a trade good, found item or inventory key (an id may stand for another through
    `inventory_refs`): the first of `trade_records` that has `key`, else the item catalogue."""
    from taalreiziger.records import objects

    reference = objects.inventory_reference(save, key)
    record = next((records[key] for records in trade_records if key in records), None)
    return {**(record or objects.catalogs()['items'].get(reference) or {}), 'id': reference}


def parcel_record():
    from taalreiziger.records import objects

    return {'id': 'delivery_parcel', **(objects.catalogs()['items'].get('delivery_parcel') or HANDIN_PARCEL)}


def parcel_listing():
    """(id, nl, description) of the delivery parcel, for the inventory list."""
    record = parcel_record()
    return record['id'], record.get('nl') or record.get('name') or '', record.get('description', '')


def known(game, record):
    """[R21] True when the player knows this person: any quest, lesson or contract id in the record's
    `npc_known_after` is done. A missing, empty or malformed field, or an id nothing knows, is False. Read it
    *before* the action that may complete the quest (the hand-in), so the person does not greet the player as
    known at the very hand-in that makes them known."""
    ids = record.get('npc_known_after') if isinstance(record, dict) else None
    if not isinstance(ids, list):
        return False
    from taalreiziger.quests import quest_system     # late: the quests import the engine

    for qid in ids:
        try:
            if isinstance(qid, str) and qid and quest_system.done(game.s, qid):
                return True
        except (KeyError, AttributeError, TypeError, ValueError):
            continue
    return False


def _known_people(game):
    """Names of the people present in the current room whom the player knows ([R32]: read once per visit)."""
    try:
        people = game.people(game.room)
    except Exception:      # CR1-5: this runs for every typed line; a failure here must never stop the command
        return set()
    return {record['npc'] for record in people if isinstance(record, dict) and record.get('npc') and known(game, record)}


def mark_talked(game, record):
    """[R31] The player has spoken to this person during the visit: no greeting after it."""
    name = record.get('npc') if isinstance(record, dict) else None
    if name:
        _state(game)['talked'].add(name)


def greet(game, person):
    """[R31] [R32] The greeting of a known person at the first plain `praat` of a visit, before their dialogue.
    Returns True when a line was printed. Always marks the person as talked to."""
    name = person.get('npc') if isinstance(person, dict) else None
    if not name:
        return False
    state = _state(game)
    fresh = name in state['visit_known'] and name not in state['talked']
    state['talked'].add(name)
    if not fresh or mode_of(game.s) != 'volledig':
        return False
    line = react(game, 'begroet', None, Person(person), {}, known=True)
    if not line:
        return False
    print(spoken_line(line) if '“' in line else line)
    return True


def fixture_record(fixture_id):
    """The echo item record of a fixture (a door): the fixture record under its own id."""
    from taalreiziger.records import objects

    return {**(objects.catalogs()['fixtures'].get(fixture_id) or {}), 'id': fixture_id}


def horse_record():
    """The item record `owned_horse` (resources/data/items/equipment.json); never placed in an inventory."""
    from taalreiziger.records import objects

    return {**(objects.catalogs()['items'].get('owned_horse') or {}), 'id': 'owned_horse'}


def seller(game):
    """The resident behind the counter, for the reaction after a purchase or a sale."""
    return game.room if game.room.get('npc') else None


# --- the entry point the commands call ----------------------------------------------------------------------------

def act(game, action, *, item=None, person=None, event=None, status=None, price=None, quest_reaction=None,
        known=False, report=None, need_left=None, **extra):
    """Print the echo of `action`, then its reaction and status line. Returns True when an echo was printed.

    Returns False, printing nothing, when the setting is `uit`, the content is missing or the data cannot fill
    any variant; the caller then prints its existing terse line. `item` and `person` are records (a dict with
    `nl` or `name`, a room or NPC record). `status` names a `status.<key>` template filled with `price`; it is
    printed after the echo unless the echo variant already contained `{price}`. `change_text`, the change line of a
    payment, is printed after the reaction and the price and before the balance (`status.over`). Call this only for an action that
    happened: refusals print no echo. `report`, when a dict, gets `reaction` = True when a reaction was printed.

    The money tail is driven by the action table: an action with a money column (`koop`: `betaald`, `verkoop`:
    `ontvangen`) prints `status.<column>` unless the echo used `{price}`, then the change line, then `status.over`
    or `status.leeg`. An action with a need column (`eet`: `honger`, `drink`: `dorst`) prints after the echo the
    status line of what is left, `need_left` (0: `status.verzadigd` / `status.gelest`, else `status.honger` /
    `status.dorst`; the first falls back to the second when the content lacks it); it is printed in `kort` too."""
    mode = mode_of(game.s)
    left_empty = bool(extra.pop('left_empty', False))      # the balance after koop/verkoop is 0: `status.leeg` when there is one
    change_text = extra.pop('change_text', '') or ''      # the change line (spec 4.3): after the price, before what is left
    if mode == 'uit' or action not in ACTIONS:
        return False
    row = ACTIONS[action]
    if not row.count:
        extra.pop('count', None)       # [R20] only a hook of an action with the count column has a count
    if row.items is not None and not (item and item.get('id') in row.items):
        return False                   # an item-only action echoes only for the items it lists
    if status is None:
        status = row.money
    elif status is False:
        status = None                  # the hook says nothing was paid (a feed voucher): no price line
    facts = Item(item) if item else None
    people = Person(person) if person and person.get('npc') else None
    if status is not None:
        status_template = _section('status', status)
        if not isinstance(status_template, str) or not status_template:
            return False
    if price is not None:
        extra['price'] = price      # a string, or a typed value (money): see `typed_value`
    chosen = None
    for key, templates in echo_pools(action, facts.id if facts else ''):
        chosen = pick(game, key, templates, facts, people, extra, counted=True)
        if chosen:
            break
    if not chosen:
        return False
    state = _state(game)
    signature = (action, facts.id if facts else '', game.s.get('room'))
    continues = state['last_action'] == signature and state['last_command'] in (state['command'] - 1, state['command'])
    state['streak'] = state['streak'] + 1 if continues else 1
    state['last_action'] = signature
    state['last_command'] = state['command']
    short = mode == 'kort' or state['streak'] >= REPEAT_GUARD
    print(chosen[2])
    if event and people and not short:
        reaction = react(game, event, facts, people, extra, quest_variants=quest_reaction, known=known)
        if reaction:
            if isinstance(report, dict):
                report['reaction'] = True
            print(spoken_line(reaction) if '“' in reaction else reaction)
    if status is not None and 'price' not in {name for name, _ in parse_fields(chosen[1])}:
        line = fill(status_template, facts, people, extra)
        if line:
            print(line)
    if need_left is not None and row.need:
        key = NEEDS[row.need] if need_left <= 0 else row.need
        line = _section('status', key) or _section('status', row.need)
        if isinstance(line, str) and line:
            print(line)
    if change_text:
        print(change_text)
    if extra.get('left') is not None:
        template = (_section('status', 'leeg') if left_empty else None) or _section('status', 'over')
        line = fill(template, facts, people, extra) if isinstance(template, str) and template else None
        if line:
            print(line)
    return True


def memory_key(kind, templates):
    """The no-repeat memory key of a quest's variant list: the list itself names it."""
    return f'{kind}.{templates[0]}'


def answer(game, variants, *, person=None, item=None, **extra):
    """[R22] The answer echo of a task (`werk antwoord`, `opdracht antwoord`): one variant of `variants` (the module's
    `echoes.echo_<name>` list, `CONTENT.variants`), filled from `extra` (typed values keep their form), printed.
    Returns True when it printed. Shown in every mode, also `uit` (D2, `ANSWER_ECHO_ALWAYS`), since it is part of the
    reading task. Returns False, printing nothing, when there is no list or no variant can be filled: the caller
    then prints the old line. An echo is never graded and a wrong answer never gets one: the caller only asks for
    it on a correct answer."""
    if mode_of(game.s) == 'uit' and not ANSWER_ECHO_ALWAYS:
        return False
    templates = variants_of(list(variants or ()))
    chosen = pick(game, memory_key('answer', templates), templates, Item(item) if item else None,
                  Person(person) if person and person.get('npc') else None, extra) if templates else None
    if not chosen:
        return False
    print(chosen[2])
    return True


def answer_reaction(game, variants, person, **extra):
    """The quest's own reaction of a person to an answer echo (`echoes.reaction_<name>`), through `spoken_line`.
    Only in `volledig` (never in `kort` or `uit`: a reaction is narration, the echo carries the task). Returns
    True when it printed. Never the same text twice in a row for one person."""
    if mode_of(game.s) != 'volledig' or not (person and person.get('npc')):
        return False
    templates = variants_of(list(variants or ()))
    people = Person(person)
    state = _state(game)
    chosen = pick(game, memory_key('reaction', templates), templates, None, people, extra,
                  avoid=state['last_reaction'].get(people.npc)) if templates else None
    if not chosen:
        return False
    state['last_reaction'][people.npc] = chosen[2]
    print(spoken_line(chosen[2]) if '“' in chosen[2] else chosen[2])
    return True


def offer_refused(game, *, item, person):
    """`geef` outside a hand-in: echo of the offer and a polite refusal; the item stays. True only when a refusal reaction was printed (never in `kort` or on a repeated offer); on False the caller
    prints the plain `give_refused` line after the offer echo."""
    report = {}
    act(game, 'bied_aan', item=item, person=person, event='weigert', report=report, known=known(game, person))
    return bool(report.get('reaction'))


def handle_setting(game, command):
    """`vertelling`, `vertelling volledig|kort|uit`. Returns True when `command` is this command."""
    word, _, argument = command.partition(' ')
    if word != SETTING_COMMAND:
        return False
    argument = argument.strip()
    if not isinstance(game.s.get('magicSettings'), dict):
        game.s['magicSettings'] = {}
    settings = game.s['magicSettings']
    if argument in MODES:
        settings['echo'] = argument
        game.save()
    keys = ('set', 'status') if argument in MODES else ('usage', 'status') if argument else ('status',)
    mode = mode_of(game.s)
    # A missing text falls back to the next key, and last to a line built from the command word and the mode
    # names only (never silent, no Dutch prose in code): `vertelling: kort`, or `vertelling: volledig | kort | uit [kort]`.
    text = next((found for found in (message(key, mode=mode) for key in keys) if found), None)
    if not text:
        text = f'{SETTING_COMMAND}: {mode}'
        if keys[0] == 'usage':
            text = f'{SETTING_COMMAND}: {" | ".join(MODES)} [{mode}]'
    print(text)
    return True
