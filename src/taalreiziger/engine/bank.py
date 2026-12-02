"""The exchange counter (spec docs/design/03-numbers-and-coins.md, section 4.6, step B1).

`wissel <n> <munt> in <munt>` works only in a room with the data flag `"bank": true` (a boolean on the room record in
resources/data/regions/). The structured polite requests ("Kunt u 1 goudstuk in zilverstukken wisselen?") are read by the same
parser. Rules: any two different coins; the player holds the coins given; the result is a whole number of target coins;
no fee, so the value of the purse never changes. Word lists and every printed line are content (resources/content/engine/bank.json).
"""
import re

from taalreiziger.content_loader import load_content
from taalreiziger.engine import money as money_format
from taalreiziger.engine import purse
from taalreiziger.engine.money import money, noun
from taalreiziger.language.numbers import parse_number

CONTENT = load_content(__name__)
FLAG = 'bank'
_PUNCT = re.compile(r'[?!;,]+')
_TRAILING_DOT = re.compile(r'\.+$')


def _commands():
    return frozenset(CONTENT.answers('commands'))


def _fillers():
    return frozenset(CONTENT.answers('fillers'))


def _infinitives():
    return frozenset(CONTENT.answers('infinitives'))


def _polite_tail():
    return frozenset(CONTENT.answers('polite_tail'))


def _prepositions():
    return frozenset(CONTENT.answers('prepositions'))


def _coin_words():
    """token -> (coin, is_plural), from the formatter's own nouns."""
    table = {}
    for coin in purse.KINDS:
        table[noun(coin, 1)] = (coin, False)
        table[noun(coin, 2)] = (coin, True)
        table[money_format.symbol(coin)] = (coin, None)  # a symbol carries no number
    return table


def tokens_of(text):
    """The words of an input line: lower case, punctuation off, single spaces."""
    t = _TRAILING_DOT.sub('', _PUNCT.sub(' ', str(text).lower()).strip())
    return t.split()


def _frame_start(tokens):
    """The frame start the tokens begin with (as a word list), or ()."""
    for start in CONTENT.answers('frame_starts'):
        words = start.split()
        if tokens[:len(words)] == words and len(tokens) > len(words):
            return words
    return ()


def is_request(tokens):
    """A line that asks for an exchange: it starts with a command word, or with a frame start and holds one."""
    if not tokens:
        return False
    commands = _commands()
    infinitives = _infinitives()
    if tokens[0] in commands:
        return True
    return bool(_frame_start(tokens)) and any(t in commands or t in infinitives for t in tokens)


def _aliases():
    """The words that stand for a goudstuk (content: answers.coin_aliases); the alias line is generic."""
    return frozenset(CONTENT.answers('coin_aliases'))


def _paired_fillers():
    raw = CONTENT.answers('paired_fillers')
    if raw and isinstance(raw[0], str):   # one pair, written flat: ["bij", "u"]
        raw = [raw]
    return [tuple(p) for p in raw]


def _clean(tokens, bare_wissel=False):
    """Drop the paired fillers ("bij u") as units, "voor mij/me" (voor is a preposition otherwise), and, after the
    bare command `wissel`, a separable particle ("om") before the preposition ("wissel 1 goudstuk om in zilverstukken")."""
    pairs = _paired_fillers()
    preps = _prepositions()
    pronouns = frozenset(CONTENT.answers('voor_pronouns'))
    particles = frozenset(CONTENT.answers('separable_particles'))
    out = []
    i = 0
    while i < len(tokens):
        if any(tuple(tokens[i:i + len(p)]) == p for p in pairs):
            i += max(len(p) for p in pairs if tuple(tokens[i:i + len(p)]) == p)
            continue
        t = tokens[i]
        if t in preps and tokens[i + 1:i + 2] and tokens[i + 1] in pronouns:
            i += 1
            continue
        if bare_wissel and t in particles and tokens[i + 1:i + 2] and tokens[i + 1] in preps:
            i += 1
            continue
        out.append(t)
        i += 1
    return out


def _frame_problem(start, rest):
    """For a polite frame: None when the verb is right (full infinitive; only the polite tail words and a
    preposition + coin phrase may follow it), else a reason."""
    modal, other = (tuple(CONTENT.answers('modal_verbs')) + (None, None))[:2]
    if start[-1] == modal and other in rest:
        return 'usage'
    tail = _polite_tail()
    while rest and rest[-1] in tail:
        rest = rest[:-1]
    infinitives = _infinitives()
    at = [i for i, t in enumerate(rest) if t in infinitives]
    if not at:
        return 'frame_infinitive'
    if len(at) > 1:
        return 'frame_order'
    after = rest[at[0] + 1:]
    if after and not (len(after) == 2 and after[0] in _prepositions()):
        return 'frame_order'
    return None


def parse(text):
    """('ok', n, source_coin, target_coin) or (reason, detail...) for a line that is_request accepted.
    Reasons: usage, unknown_coin, coin_alias (alias), same_coin, zero, noun_number (n, noun), target_plural (noun),
    frame_order, frame_infinitive (polite frames: the full infinitive comes last)."""
    tokens = tokens_of(text)
    start = _frame_start(tokens)
    tokens = tokens[len(start):]
    tokens = _clean(tokens, bare_wissel=not start and tokens[:1] == [CONTENT.answers('commands')[0]])
    if start:
        problem = _frame_problem(start, tokens)
        if problem:
            return (problem,)
    skip = set(_commands() | _fillers() | set(_infinitives()) | _polite_tail())
    skip -= _prepositions()
    body = [t for t in tokens if t not in skip]
    preps = _prepositions()
    at = next((i for i, t in enumerate(body) if t in preps), None)
    if at is None:
        return ('usage',)
    left, right = body[:at], body[at + 1:]
    if len(left) < 2 or len(right) != 1:
        return ('usage',)
    n = parse_number(' '.join(left[:-1]))
    if n is None:
        return ('usage',)
    coins = _coin_words()
    aliases = _aliases()
    if left[-1] in aliases and left[-1] not in coins:
        return ('coin_alias', left[-1])
    if right[0] in aliases and right[0] not in coins:
        return ('coin_alias', right[0])
    if left[-1] not in coins or right[0] not in coins:
        return ('unknown_coin',)
    (source, source_plural), (target, target_plural) = coins[left[-1]], coins[right[0]]
    if source == target:
        return ('same_coin',)
    if n == 0:
        return ('zero',)
    if source_plural is not None and source_plural != (n != 1):
        return ('noun_number', n, noun(source, n))
    if target_plural is False:
        return ('target_plural', noun(target, 2))
    return ('ok', n, source, target)


def exchange(f, n, source, target):
    """Apply an exchange to a foundation dict. Returns ('ok', n, got), or a refusal, with nothing changed:
    ('not_whole', lower, upper) in source coins (lower 0: none), ('none_of_coin',), ('not_enough', have)."""
    value = n * purse.rate(source)
    unit = purse.rate(target)
    if value % unit:
        lower = (value // unit) * unit // purse.rate(source)
        return ('not_whole', lower, lower + unit // purse.rate(source))
    have = f['purse'][source]
    if have == 0:
        return ('none_of_coin',)
    if have < n:
        return ('not_enough', have)
    got = value // unit
    f['purse'][source] -= n
    f['purse'][target] += got
    return ('ok', n, got)


def refusal_text(result, source, target):
    reason = result[0]
    if reason == 'not_whole':
        _, lower, upper = result
        if lower == 0:
            return CONTENT.text('not_whole_small', noun=noun(target, 2), upper=money(upper, source))
        return CONTENT.text('not_whole', noun=noun(target, 2), lower=money(lower, source), upper=money(upper, source))
    if reason == 'none_of_coin':
        return CONTENT.text('none_of_coin', noun=noun(source, 2))
    return CONTENT.text('not_enough', have=money(result[1], source))


def names_coin_or_is_bare(tokens):
    """Outside a bank only these lines get the pointer: the bare command, or a line that names a coin
    (koperstuk, zilverstuk, goudstuk in any number, or ks/zs/gs). "wissel van beroep" is not ours."""
    if len(tokens) == 1 and tokens[0] in _commands():
        return True
    names = set(_coin_words()) | {money_format.symbol(coin) for coin in purse.KINDS}
    return any(t in names for t in tokens)


def handle(game, s, probe=False):
    """`wissel ...` and the polite frames (s is the normalised command). False: not ours.
    With `probe`, say whether the line is ours without printing or changing anything."""
    tokens = tokens_of(s)
    if not is_request(tokens):
        return False
    if not game.room.get(FLAG):
        if not names_coin_or_is_bare(tokens):
            return False
        if not probe:
            print(CONTENT.text('outside'))
        return True
    if probe:
        return True
    parsed = parse(s)
    reason = parsed[0]
    if reason == 'noun_number':
        print(money_format.wrong_noun_number(parsed[1], parsed[2]))
    elif reason == 'target_plural':
        print(CONTENT.text('target_plural', noun=parsed[1]))
    elif reason == 'coin_alias':
        print(CONTENT.text('coin_alias', alias=parsed[1]))
    elif reason == 'frame_order':
        print(CONTENT.text('frame_order'))
    elif reason == 'frame_infinitive':
        print(CONTENT.text('frame_infinitive'))
    elif reason == 'usage':
        print(CONTENT.text('usage'))
    elif reason == 'unknown_coin':
        print(CONTENT.text('unknown_coin'))
    elif reason == 'same_coin':
        print(CONTENT.text('same_coin'))
    elif reason == 'zero':
        print(CONTENT.text('zero'))
    else:
        _, n, source, target = parsed
        f = game.s['foundation']
        result = exchange(f, n, source, target)
        if result[0] != 'ok':
            print(refusal_text(result, source, target))
        else:
            game.save()
            print(CONTENT.text('echo', given=money(n, source), got=money(result[2], target)))
            print(CONTENT.text('reaction'))
            print(CONTENT.text('purse_after', purse=money_format.purse_of(f['purse'])))
    return True
