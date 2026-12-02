"""Number words and number parsing for 0..999 999 (spec 03 section 3.4 and 3.6, taalcoach T1 rules R1-R11).

The Dutch word tables live in numbers_words.json (language data, like the lexicon).
Self-contained: the input normalisation (lower case, accents and trema removed, white space collapsed)
is done here so the helper has no dependency on the content loader.

API:
  number_word(n, standalone=True) -> str       produced standard form; n == 1 gives the accented one-word
                                               when standalone, the plain compound form otherwise
  capitalize_number_word(word) -> str          first letter up, with the capital rule for the accented one-word
  format_digits(n) -> str                      digits, dot from five digits (10.000)
  parse_number(text) -> int | None             digits or words; None when not an accepted number
  spellings(n) -> set[str]                     every spelling of n the parser reads (digits and words, with and without accents)
  diagnose_number(text) -> str                 'ok', 'hyphen', 'spacing', 'comma', 'range' or 'none'
"""
import json
import re
import string
import unicodedata
from pathlib import Path

MAX_NUMBER = 999_999

_W = json.loads((Path(__file__).with_name('numbers_words.json')).read_text(encoding='utf-8'))
_UNITS, _TENS = _W['units'], _W['tens']
_AND, _HUNDRED, _THOUSAND = _W['and'], _W['hundred'], _W['thousand']


def _plain(s):
    """Lower case, accents and trema removed, white space collapsed."""
    s = unicodedata.normalize('NFD', str(s))
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r'\s+', ' ', s).strip()


def _below_100(n):
    if n < 20:
        return _UNITS[n]
    tens, unit = divmod(n, 10)
    if not unit:
        return _TENS[tens]
    u = _UNITS[unit]
    joiner = _W['and_after_trema_units'] if u in _W['trema_units'] else _AND
    return u + joiner + _TENS[tens]


def _below_1000(n):
    hundreds, rest = divmod(n, 100)
    out = ''
    if hundreds:
        out = (_UNITS[hundreds] if hundreds > 1 else '') + _HUNDRED
    if rest or not hundreds:
        out += _below_100(rest)
    return out


def number_word(n, standalone=True):
    """The standard written form of n (0..999 999). Raises ValueError outside the range or for a non-integer.

    standalone only matters for n == 1: True gives the accented numeral (one_alone), False the plain
    compound form. Inside every larger number the plain form is used (R7)."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f'number_word needs an int, got {n!r}')
    if not 0 <= n <= MAX_NUMBER:
        raise ValueError(f'number out of range 0..{MAX_NUMBER}: {n}')
    if n == 1:
        return _W['one_alone'] if standalone else _UNITS[1]
    thousands, rest = divmod(n, 1000)
    if not thousands:
        return _below_1000(n)
    head = _THOUSAND if thousands == 1 else _below_1000(thousands) + _THOUSAND
    return head + (' ' + _below_1000(rest) if rest else '')


def capitalize_number_word(word):
    """Start of a sentence: no accent on a capital letter (R9)."""
    if word.startswith(_W['one_alone']):
        return _W['one_alone_capital'] + word[len(_W['one_alone']):]
    return word[:1].upper() + word[1:]


def format_digits(n):
    """Digits as printed: none up to 9999, a dot between groups of three from 10.000 (R: spec 3.4, TAAL-S1-4)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError(f'format_digits needs a non-negative int, got {n!r}')
    return f'{n:,}'.replace(',', '.') if n >= 10_000 else str(n)


# ---- parsing ---------------------------------------------------------------

_BELOW_100 = {_plain(number_word(i, standalone=False)): i for i in range(100)}
_NONZERO_BELOW_100 = {w: v for w, v in _BELOW_100.items() if v}
_DIGITS_PLAIN = re.compile(r'(0|[1-9][0-9]*)')
_DIGITS_DOT = re.compile(r'[1-9][0-9]{0,2}(\.[0-9]{3})+')
_DIGITS_SPACE = re.compile(r'[1-9][0-9]{0,2}( [0-9]{3})+')


def _rest(s):
    """A remainder 1..99 with an optional en directly after honderd (written together)."""
    if s in _NONZERO_BELOW_100:
        return _NONZERO_BELOW_100[s]
    if s.startswith(_AND) and s[len(_AND):] in _NONZERO_BELOW_100:
        return _NONZERO_BELOW_100[s[len(_AND):]]
    return None


def _hundreds(s, allow_hundreds_form):
    """One word, 1..999 (or up to 9999 in the hundreds form elfhonderd...). None if not valid."""
    if s in _NONZERO_BELOW_100:
        return _NONZERO_BELOW_100[s]
    i = s.find(_HUNDRED)
    if i < 0:
        return None
    prefix, tail = s[:i], s[i + len(_HUNDRED):]
    if prefix == '':
        mult = 1
    elif prefix in _NONZERO_BELOW_100 and 1 <= _NONZERO_BELOW_100[prefix] <= 9:
        mult = _NONZERO_BELOW_100[prefix]            # includes 'een' (eenhonderd)
    elif allow_hundreds_form and prefix in _NONZERO_BELOW_100 and _NONZERO_BELOW_100[prefix] >= 11 \
            and _NONZERO_BELOW_100[prefix] % 10:
        mult = _NONZERO_BELOW_100[prefix]            # elfhonderd .. negenennegentighonderd, hundreds digit not 0
    else:
        return None
    if tail == '':
        rest = 0
    else:
        rest = _rest(tail)
        if rest is None:
            return None
    return mult * 100 + rest


def _words(s, strict):
    """s is plain (no accents). strict: the spaced form only; not strict: spaces ignored (for the form diagnosis)."""
    if not strict:
        s = s.replace(' ', '')
    i = s.find(_THOUSAND)
    if i < 0:
        if ' ' in s:
            return None
        return 0 if s == _UNITS[0] else _hundreds(s, True)
    prefix, tail = s[:i], s[i + len(_THOUSAND):]
    if prefix == '':
        thousands = 1
    else:
        thousands = _hundreds(prefix, False)
        if thousands is None or thousands > 999:
            return None
    if tail == '':
        return thousands * 1000
    if strict:
        if not tail.startswith(' ') or ' ' in tail[1:] and not tail.startswith(' ' + _AND + ' '):
            return None
        parts = tail[1:].split(' ')
        if parts[0] == _AND:
            parts = parts[1:]
        if len(parts) != 1:
            return None
        rest = _hundreds(parts[0], False)
    else:
        rest = _hundreds(tail[len(_AND):] if tail.startswith(_AND) and _hundreds(tail, False) is None else tail, False)
    if rest is None or rest > 999:
        return None
    return thousands * 1000 + rest


_MAX_DIGIT_CHARS = 40   # longer than any readable number with separators; never reaches int()


def _digits(t):
    if len(t) > _MAX_DIGIT_CHARS:
        return None
    if _DIGITS_PLAIN.fullmatch(t) or _DIGITS_DOT.fullmatch(t):
        return int(t.replace('.', ''))
    if _DIGITS_SPACE.fullmatch(t):
        return int(t.replace(' ', ''))
    return None


def _value(text):
    t = _plain(text)
    if not t:
        return None
    if t[0] in string.digits:
        v = _digits(t)
    else:
        v = _words(t, True)
    return v if v is not None and 0 <= v <= MAX_NUMBER else None


def parse_number(text):
    """The number a text reads as (digits or words), or None. Words: the produced forms, the hundreds form
    for 1100..9999 (hundreds digit not 0), optional en after honderd (together) and duizend (separate word),
    eenhonderd/eenduizend, with or without accents and trema. Never: 10,000, honderd-en-een, wrong spacing."""
    return _value(text)


def _is_big_words(t):
    """A well-formed number word of a million or more: [multiplier] miljoen|miljard [remainder], e.g. 'een miljoen',
    'twee miljoen', 'miljoen', 'een miljoen tweehonderd'. Correct Dutch, but outside the game's range."""
    parts = t.split(' ')
    for i, w in enumerate(parts):
        if w in (_W['million'], _W['billion']):
            head, tail = ' '.join(parts[:i]), ' '.join(parts[i + 1:])
            if head and (_value(head) is None or _value(head) < 1):
                return False
            return not tail or _words(tail, True) is not None or _words(tail, False) is not None
    return False


def diagnose_number(text):
    """Why a text is or is not a number, for a form message: 'ok', 'hyphen' (honderd-en-een), 'spacing'
    (duizendtweehonderd, honderd twaalf), 'comma' (10,000), 'range' (>= 1 000 000), or 'none'."""
    if _value(text) is not None:
        return 'ok'
    t = _plain(text)
    if not t:
        return 'none'
    if re.fullmatch(r'[0-9]{1,3}(,[0-9]{3})+|[0-9]+,[0-9]+', t):
        return 'comma'
    if _is_big_words(t):
        return 'range'
    if t[0] in string.digits:
        d = re.sub(r'[. ]', '', t)
        if len(t) > _MAX_DIGIT_CHARS:
            return 'range' if _DIGITS_PLAIN.fullmatch(d) and (_DIGITS_PLAIN.fullmatch(t) or _DIGITS_DOT.fullmatch(t) or _DIGITS_SPACE.fullmatch(t)) else 'none'
        return 'range' if _DIGITS_PLAIN.fullmatch(d) and int(d) > MAX_NUMBER and _digits(t) is not None else 'none'
    if '-' in t and _words(t.replace('-', ''), False) is not None:
        return 'hyphen'
    if _words(t, False) is not None:
        return 'spacing'
    return 'none'


def spellings(n):
    """Every spelling of n that parse_number reads back to n: digits, the produced word (accented and plain), the
    unaccented-capital slip of one, eenhonderd/eenduizend, honderden, 'duizend en ...' and the hundreds form
    (twaalfhonderd). The one list the answer expansion uses, so the spelling rules live here only."""
    forms = {str(n), format_digits(n)}
    if n > MAX_NUMBER:
        return forms                      # no word form above the range: the digits only
    words = {number_word(n), number_word(n, False)}
    if n == 1:
        words.update(_W['one_alone_slips'])
    more = set(words)
    one = _UNITS[1]
    for w in list(words):
        if w.startswith((_HUNDRED, _THOUSAND)):
            more.add(one + w)
        for old, new in ((_HUNDRED, _W['hundred_plural']), (_THOUSAND + ' ', _THOUSAND + ' ' + _AND + ' ')):
            if old in w and not w.endswith(old.strip()):
                more.add(w.replace(old, new, 1))
    if 1100 <= n <= 9999 and n // 100 % 10:
        rest = number_word(n % 100, False) if n % 100 else ''
        more.add(number_word(n // 100, False) + _HUNDRED + rest)
    for w in more:
        forms.add(w)
        forms.add(''.join(c for c in unicodedata.normalize('NFD', w) if not unicodedata.combining(c)))
    return {f for f in forms if parse_number(f) == n}
