"""Number helper (spec 03 step E1): number words, parsing, digit format; fixture from the taalcoach report T1."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.language.numbers import (number_word, parse_number, diagnose_number, format_digits,
                                   capitalize_number_word, MAX_NUMBER)

FIX = json.loads((ROOT / 'tests' / 'fixtures' / 'number_words.json').read_text(encoding='utf-8'))
assert len(FIX['rows']) >= 100

for row in FIX['rows']:
    n, word = row['n'], row['word']
    assert number_word(n) == word, (n, number_word(n), word)
    forms = [word, str(n), word.upper(), '  ' + word + ' '] + row['also']
    if n >= 10000:
        forms += [format_digits(n), f'{n:,}'.replace(',', ' ')]
    for form in forms:
        assert parse_number(form) == n, (form, parse_number(form), n)
    assert diagnose_number(word) == 'ok'

# accents and trema never matter on input
for text, n in [('éénentwintig', 21), ('tweeëntwintig', 22), ('tweeentwintig', 22), ('Eén', 1), ('een', 1),
                ('eén', 1), ('één', 1), ('honderdéén', 101), ('duizend één', 1001)]:
    assert parse_number(text) == n, text

# every number 0..999 999 round trips (the compound form of 1 also parses)
for n in range(MAX_NUMBER + 1):
    w = number_word(n)
    assert parse_number(w) == n, (n, w)
    assert parse_number(format_digits(n)) == n, n
    assert parse_number(str(n)) == n, n
assert number_word(1, standalone=False) == 'een'
assert number_word(1001) == 'duizend een' and number_word(101) == 'honderdeen'
assert number_word(21) == 'eenentwintig' and number_word(101000) == 'honderdeenduizend'
assert ' ' not in number_word(999) and number_word(1000) == 'duizend'

# the hundreds form: every 1100..9999 with hundreds digit not 0, never otherwise
for n in range(1100, 10000):
    if (n // 100) % 10 == 0:
        continue
    first = number_word(n // 100, standalone=False)
    rest = n % 100
    form = first + 'honderd' + (number_word(rest, standalone=False) if rest else '')
    assert parse_number(form) == n, (n, form)
for n in (1000, 2000, 2026, 3005, 9099):
    h = n // 100
    form = number_word(h) + 'honderd' + (number_word(n % 100, standalone=False) if n % 100 else '')
    assert parse_number(form) is None, (n, form)

# negative cases
for row in FIX['negative']:
    assert parse_number(row['text']) is None, row
    assert diagnose_number(row['text']) == row['diagnosis'], (row, diagnose_number(row['text']))
for text in ['', '   ', 'nul nul', 'honderd en', 'duizend en', 'honderdnul', 'tweehonderd twee', 'een duizend',
             'duizend duizend', '007', '1.25', '1,5', '1 2 3', '10.00', '1.0000', 'abc', 'twee honderd',
             'duizend  honderd en', 'honderdenen', 'elfduizend honderdduizend', '999999999']:
    assert parse_number(text) is None, text
assert parse_number('1.000.000') is None and diagnose_number('1.000.000') == 'range'
assert parse_number('999.999') == 999999 and parse_number('0') == 0 and parse_number('nul') == 0

# number_word refuses outside the range and non-integers
for bad in (-1, 1_000_000, 1.5, '5', None, True):
    try:
        number_word(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f'number_word accepted {bad!r}')

# digits: no separator up to 9999, a dot from five digits
for n, s in [(0, '0'), (999, '999'), (1250, '1250'), (9999, '9999'), (10000, '10.000'),
             (340000, '340.000'), (999999, '999.999'), (1000000, '1.000.000')]:
    assert format_digits(n) == s, (n, format_digits(n))
for bad in (-1, 1.5, '5'):
    try:
        format_digits(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)

# start of a sentence: Eén, not Één
assert capitalize_number_word('één') == 'Eén'
assert capitalize_number_word('één koperstuk') == 'Eén koperstuk'
assert capitalize_number_word('twee') == 'Twee' and capitalize_number_word('') == ''

# random sample with a fixed seed: words with spacing damage are diagnosed, not accepted
rng = random.Random(7)
for _ in range(500):
    n = rng.randint(1000, MAX_NUMBER)
    w = number_word(n)
    if ' ' in w:
        squashed = w.replace(' ', '')
        assert parse_number(squashed) is None and diagnose_number(squashed) == 'spacing', squashed
# only ASCII digits count as digits; no input string raises (CR-E-1)
for odd in ('²', '1²', '²1', '½', '٣', '١٢٣', '３', '３２', '1３', '1.٣٠٠', '1 ٣٠٠', '１.０００', '3²4', '١,٠٠٠', '1,٠٠٠', '³', '①'):
    assert parse_number(odd) is None, odd
    assert diagnose_number(odd) == 'none', (odd, diagnose_number(odd))
for ch in map(chr, range(0x20000)):
    if ch.isdigit() or ch.isnumeric():
        for text in (ch, '1' + ch, ch + '1', '1.' + ch * 3, '1 ' + ch * 3, '1,' + ch * 3):
            parse_number(text)
            if ch not in '0123456789':
                assert diagnose_number(text) in ('none', 'comma') or parse_number(text) is not None, repr(text)
assert parse_number('1.000.000') is None and diagnose_number('1.000.000') == 'range'
assert diagnose_number('10,000') == 'comma' and diagnose_number('') == 'none'

# huge digit strings (beyond Python's int() limit) never raise
for n in (4301, 10_000, 100_000):
    for t in ('9' * n, '1.' + '000.' * (n // 4) + '000', '1 ' + '000 ' * (n // 4) + '000'):
        assert parse_number(t) is None and diagnose_number(t) in ('range', 'none')
    assert diagnose_number('9' * n) == 'range'

print('test_numbers ok')

# ---- a million or more: correct Dutch, outside the range (TAAL-G1-1)
from taalreiziger.language.numbers import diagnose_number as _diag
for _t in ('een miljoen', 'Miljoen', 'twee miljoen', 'een miljard', '1.000.000', '1 000 000', '1000000', 'een miljoen tweehonderd'):
    assert _diag(_t) == 'range' and parse_number(_t) is None, _t
for _t in ('miljoenen abc', 'foo miljoen', 'een miljoen abc', 'nul miljoen'):
    assert _diag(_t) == 'none', _t
