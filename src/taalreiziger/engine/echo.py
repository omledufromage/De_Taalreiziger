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
    status.<key>            status line printed after the echo ({price}); `over` ({left}) tells the money left
    messages.<key>          texts of the `vertelling` command
Template fields: see FIELDS. The variant memory lives on the Game object (per session), never in the save.
"""
from functools import cache
import json
import os
from pathlib import Path
import random
import re

from taalreiziger.paths import DATA_DIR
from taalreiziger.paths import CONTENT_DIR
from taalreiziger.engine.money import _Value, money, purse
from taalreiziger.language import person_names
from taalreiziger.terminal_colors import spoken_line

CONTENT_FILE = CONTENT_DIR / 'engine' / 'echo.json'

MODES = ('volledig', 'kort', 'uit')
DEFAULT_MODE = 'volledig'
SETTING_COMMAND = 'vertelling'
MANNERS = ('vriendelijk', 'formeel', 'druk', 'nors')
DEFAULT_MANNER = 'vriendelijk'
EVENTS = ('bedankt', 'verkoopt', 'koopt_in', 'weigert')
# action -> (minimum variants, whether a person is part of the echo)
ACTIONS = {
    'neem': (5, False), 'koop': (5, False), 'verkoop': (3, False),
    'in_rugzak': (5, False), 'uit_rugzak': (3, False),
    'geef': (5, True), 'bied_aan': (3, True),
}
REACTION_MIN = 3
REPEAT_GUARD = 3          # the third identical action in a row and later show the `kort` form
RECENT_WINDOW = 2
MAX_ECHO_CHARS = 120
MAX_REACTION_CHARS = 160

ITEM_FIELDS = frozenset({'item', 'Item', 'item_bare', 'item_een', 'item_deze', 'it', 'It', 'it_subj'})
PERSON_FIELDS = frozenset({'person', 'Person', 'p_subj', 'P_subj', 'p_obj', 'p_poss'})
AGREEMENT_FIELDS = frozenset({'n', 'p'})        # {n:ligt|liggen}, {p:je|u}
EXTRA_FIELDS = frozenset({'price', 'count', 'left'})
FIELDS = ITEM_FIELDS | PERSON_FIELDS | AGREEMENT_FIELDS | EXTRA_FIELDS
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


def head_noun(bare):
    """The head noun of a bare name: the word before the first preposition, else the last word."""
    words = bare.split()
    for at, word in enumerate(words):
        if at and word in PREPOSITIONS:
            return words[at - 1]
    return words[-1] if words else ''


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


def fill(template, item=None, person=None, extra=None):
    """The template filled from known data, or None when any field is unknown (never a half-filled text)."""
    fields = parse_fields(template)
    names = {name for name, _ in fields}
    if ambiguous_agreement(names):
        return None
    extra = extra or {}
    item = item if isinstance(item, Item) else (Item(item) if item else None)
    person = person if isinstance(person, Person) else (Person(person) if person else None)
    number = None
    if item:
        number = item.number
        if 'item_een' in names and item.indef_number:
            number = item.indef_number

    def value(name, argument):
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
        state = {'recent': {}, 'last_reaction': {}, 'last_action': None, 'streak': 0, 'command': 0, 'last_command': 0}
        try:
            game.echo_state = state
        except AttributeError:
            pass
    return state


def begin_command(game):
    """Called once for every command the player types: an echo only continues a streak (the repeat guard) when
    the previous command was the same echo, so any other command, refused or not, starts the count again."""
    _state(game)['command'] += 1


def mode_of(save):
    settings = save.get('magicSettings') if isinstance(save, dict) else None
    value = settings.get('echo', DEFAULT_MODE) if isinstance(settings, dict) else DEFAULT_MODE
    return value if value in MODES else DEFAULT_MODE


def pick(game, key, templates, item, person, extra, *, avoid=None):
    """Choose one filled variant of `templates`: unknown data drops a variant, the last RECENT_WINDOW choices
    for `key` are skipped (fewer when the key has fewer than 3 variants). Returns (index, template, text) or None."""
    filled = [(index, text) for index, template in enumerate(templates)
              if template and (text := fill(template, item, person, extra)) is not None]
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
    groups = _section('item_group')
    for name, group in (groups.items() if isinstance(groups, dict) and item_id else ()):
        members = group.get('items') if isinstance(group, dict) else None
        shared = variants_of(group.get(action)) if isinstance(members, list) and item_id in members else []
        if shared:
            pools.append((f'item_group.{name}.{action}', shared))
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
        if known:
            pools.append((f'reaction.{event}.{name}.bekend', variants_of(by_manner.get(name + '.bekend'))))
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
        chosen = pick(game, key, templates, item, person, extra, avoid=previous)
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


def seller(game):
    """The resident behind the counter, for the reaction after a purchase or a sale."""
    return game.room if game.room.get('npc') else None


# --- the entry point the commands call ----------------------------------------------------------------------------

def act(game, action, *, item=None, person=None, event=None, status=None, price=None, quest_reaction=None,
        known=False, report=None, **extra):
    """Print the echo of `action`, then its reaction and status line. Returns True when an echo was printed.

    Returns False, printing nothing, when the setting is `uit`, the content is missing or the data cannot fill
    any variant; the caller then prints its existing terse line. `item` and `person` are records (a dict with
    `nl` or `name`, a room or NPC record). `status` names a `status.<key>` template filled with `price`; it is
    printed after the echo unless the echo variant already contained `{price}`. `change_text`, the change line of a
    payment, is printed after the reaction and the price and before the balance (`status.over`). Call this only for an action that
    happened: refusals print no echo. `report`, when a dict, gets `reaction` = True when a reaction was printed."""
    mode = mode_of(game.s)
    left_empty = bool(extra.pop('left_empty', False))
    change_text = extra.pop('change_text', '') or ''      # the change line (spec 4.3): after the price, before what is left      # the balance after koop/verkoop is 0: `status.leeg` when there is one
    if mode == 'uit' or action not in ACTIONS:
        return False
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
        chosen = pick(game, key, templates, facts, people, extra)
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
    if change_text:
        print(change_text)
    if extra.get('left') is not None:
        template = (_section('status', 'leeg') if left_empty else None) or _section('status', 'over')
        line = fill(template, facts, people, extra) if isinstance(template, str) and template else None
        if line:
            print(line)
    return True


def offer_refused(game, *, item, person):
    """`geef` outside a hand-in: echo of the offer and a polite refusal; the item stays. True only when a refusal reaction was printed (never in `kort` or on a repeated offer); on False the caller
    prints the plain `give_refused` line after the offer echo."""
    report = {}
    act(game, 'bied_aan', item=item, person=person, event='weigert', report=report)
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
