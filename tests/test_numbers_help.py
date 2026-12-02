"""`getallen`, `help getallen` and `getal <n>` (spec 03 step E8): the generated number page.

Compares the page with number_word, the refusals with diagnose_number, and the coin section with economy.json
(read from a temporary copy with changed rates). No saves are touched.
"""
import json
import re
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import HELP_DIR
from taalreiziger import help_loader as game_help
from taalreiziger.records import economy
from taalreiziger.engine import numbers_help as nh
from taalreiziger.language.numbers import diagnose_number, number_word, parse_number, MAX_NUMBER

T = nh.CONTENT.text


def out(fn, *a):
    buf = StringIO()
    with redirect_stdout(buf):
        r = fn(*a)
    return r, buf.getvalue()


# ---- the table: 0..100, four columns, 26 lines, every row from number_word
lines = nh.table_lines()
assert len(lines) == 26
seen = {}
for line in lines:
    for n, word in re.findall(r'(\d+) (\S+)', line):
        seen[int(n)] = word
assert sorted(seen) == list(range(101)), 'table must hold 0..100 exactly once'
for n, word in seen.items():
    assert word == number_word(n), (n, word)
assert all(len(re.findall(r'\d+ \S+', l)) <= 4 for l in lines)
assert len(re.findall(r'\d+ \S+', lines[0])) == 4 and len(re.findall(r'\d+ \S+', lines[-1])) == 3

# ---- round hundreds and compounds come from number_word
hundreds = nh._round_values()
for n in range(100, 1001, 100):
    assert f'{n} {number_word(n)}' in hundreds
assert '1000 duizend' in hundreds
for n in nh.COMPOUNDS:
    assert f'{n} {number_word(n)}' in nh._compound_values()
assert '1250 duizend tweehonderdvijftig' in nh._compound_values()

# ---- commands route to the page
for cmd in ('getallen', 'help getallen', 'hulp getallen'):
    handled, text = out(nh.handle, cmd)
    assert handled and 'zevenenveertig' in text and 'honderd' in text, cmd
_, via_help = out(game_help.command, 'getallen')
assert 'zevenenveertig' in via_help
for cmd in ('getalletjes', 'help', 'geld', 'getallen 5', 'hulp'):
    handled, text = out(nh.handle, cmd)
    assert not handled and not text, cmd
index = json.loads((HELP_DIR / 'commands/_index.json').read_text(encoding='utf-8'))
assert any(e[0] == 'getallen' for c in index['categories'].values() for e in c['entries'])
# narrow and wide layouts both print every section
for width in (60, 80, 100, 120):
    buf = StringIO()
    with redirect_stdout(buf):
        nh.show_page(width)
    page = buf.getvalue().replace('\u00a0', ' ').replace('\u202f', ' ')
    assert 'tweeëntwintig' in page and '3 gs 2 zs 15 ks' in page and 'zesentwintig' in page
    # the table never wraps: every table line fits the width, and has all 101 numbers
    tl = nh.table_lines(width)
    assert all(len(l) <= width for l in tl), (width, max(map(len, tl)))
    assert sum(len(re.findall(r'(?:^|\s{3})\s*\d+ ', l)) for l in tl) == 101, width
for width, columns in ((120, 4), (100, 4), (80, 3), (60, 2), (30, 1)):
    tl = nh.table_lines(width)
    assert len(tl) == -(-101 // columns), (width, len(tl))
    assert all(len(l) <= width for l in tl)
# stacked layout: Dutch intro, table, Dutch rest, then the English page
buf = StringIO()
with redirect_stdout(buf):
    nh.show_page(60)
page = buf.getvalue()
i_nl, i_table, i_en = page.index('Nederlands'), page.index('zesentwintig'), page.index('English')
assert i_nl < page.index(T('intro')[:20]) < i_table < page.index(T('getal_pointer')[:20]) < i_en
assert page.index(T('intro_en')[:20]) > i_en

# ---- coin section reads economy.json
rows = nh._coin_rows()
assert len(rows) == 3
assert 'koperstuk' in rows[0][0] and '(ks)' in rows[0][0]
assert '10 koperstukken' in rows[1][0] and '(zs)' in rows[1][0]
assert '10 zilverstukken' in rows[2][0] and '100 koperstukken' in rows[2][0] and '(gs)' in rows[2][0]
assert rows[0][0].startswith('het ')
example = nh._example_row()[0].replace('\u00a0', ' ')
assert example.startswith('3 gs 2 zs 15 ks = 3 goudstukken, 2 zilverstukken en 15 koperstukken = drie goudstukken')

# the rates are read through economy.rate: patch it and see the page follow
real = economy.rate
fake = {'zilver': 12, 'goud': 240}
with patch.object(economy, 'rate', lambda kind, **kw: 1 if kind == 'koper' else fake[kind]):
    rows = nh._coin_rows()
assert '12 koperstukken' in rows[1][0] and '20 zilverstukken' in rows[2][0] and '240 koperstukken' in rows[2][0], rows
assert real('zilver') == 10 and real('goud') == 100

# ---- getal: digits to word, word to digits
def convert(text):
    return nh.convert(text)

assert convert('47') == ['47 = zevenenveertig']
assert convert('0') == ['0 = nul']
assert convert('1') == ['1 = één']
assert convert('101') == ['101 = honderdeen']
assert convert('999999') == [f'999.999 = {number_word(999999)}']
assert convert('10000') == ['10.000 = tienduizend'] and convert('10 000') == ['10.000 = tienduizend']
assert convert('zevenenveertig') == ['zevenenveertig = 47']
assert convert('  Zevenenveertig ') == ['Zevenenveertig = 47']
assert convert('tweeentwintig') == ['tweeentwintig = 22', T('getal_slip', word='tweeëntwintig'), T('getal_slip_en', word='tweeëntwintig')]
assert convert('Tweeëntwintig')[1:] == []                       # a capital alone is no remark
assert convert('TWEEENTWINTIG')[1] == T('getal_slip', word='tweeëntwintig')
assert convert('honderdeen') == ['honderdeen = 101']
assert convert('duizend tweehonderdvijftig') == ['duizend tweehonderdvijftig = 1250']
assert convert('elfhonderd')[0] == 'elfhonderd = 1100' and len(convert('elfhonderd')) == 3
assert convert('elfhonderd')[1:] == [T('getal_variant', word=number_word(1100)), T('getal_variant_en', word=number_word(1100))]
for variant, n in (('honderdeneen', 101), ('duizend en een', 1001), ('eenhonderd', 100), ('eenduizend', 1000)):
    assert convert(variant)[1:] == [T('getal_variant', word=number_word(n)), T('getal_variant_en', word=number_word(n))], variant
assert convert('een')[0] == 'een = 1' and convert('een')[1:] == [T('getal_slip', word='één'), T('getal_slip_en', word='één')]
# a million or more is correct Dutch outside the range: the range message, never "not a number"
for big in ('een miljoen', 'miljoen', 'twee miljoen', 'een miljard', '1 000 000', '12.345.678'):
    assert convert(big)[0] == T('refuse_range'), big
    assert diagnose_number(big) == 'range' and parse_number(big) is None, big
assert diagnose_number('foo miljoen') == 'none' and diagnose_number('een miljoen abc') == 'none'

# the table stays under both headings in the narrow layout
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    nh.show_page(80)
page = buf.getvalue().split('\n')
for heading in (T('heading_table'), T('heading_table_en')):
    i = page.index(heading)
    assert page[i + 1].lstrip().startswith('0 nul'), (heading, page[i + 1])
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    nh.show_page(100)
page = [l for l in buf.getvalue().split('\n')]
i = next(k for k, l in enumerate(page) if l.startswith(T('heading_table')))
assert page[i + 1].lstrip().startswith('0 nul')
handled, text = out(nh.handle, 'getal 47')
assert handled and text == '47 = zevenenveertig\n'
handled, text = out(nh.handle, 'getal zevenenveertig')
assert handled and text == 'zevenenveertig = 47\n'
for n in (0, 1, 21, 100, 1100, 12345, MAX_NUMBER):
    word = number_word(n)
    assert parse_number(convert(word)[0].split(' = ')[-1].replace('.', '')) == n

# ---- getal: the refusal reasons are distinct and match diagnose_number
reasons = {
    'honderd-en-een': 'refuse_hyphen', 'duizend-en-een': 'refuse_hyphen',
    'duizendtweehonderd': 'refuse_spacing', 'honderd twaalf': 'refuse_spacing',
    '10,000': 'refuse_comma', '3,5': 'refuse_comma',
    '1000000': 'refuse_range', '1.000.000': 'refuse_range',
    'abc': 'refuse_none', 'zevenenveertigste': 'refuse_none', '-5': 'refuse_none', '12a': 'refuse_none',
}
texts = {}
for text, key in reasons.items():
    got = convert(text)
    assert len(got) == 2, (text, got)
    expected = T(key) if key != 'refuse_none' else T('refuse_none', text=text)
    assert got[0] == expected, (text, got[0])
    texts[key] = got[0]
assert len(set(T(k) for k in ('refuse_hyphen', 'refuse_spacing', 'refuse_comma', 'refuse_range'))) == 4
assert convert('') == [T('getal_usage'), T('getal_usage_en')]
handled, text = out(nh.handle, 'getal')
assert handled and T('getal_usage') in text
# out of range words get the range message (TAAL-G1-1)
assert convert('een miljoen')[0] == T('refuse_range')

# ---- huge, Unicode and control-character input never raises
from taalreiziger.language.numbers import diagnose_number
for n in (4301, 10_000, 100_000):
    for text in ('9' * n, '1' + '0' * (n - 1), '1.' + '000.' * (n // 4) + '000', '1 ' + '000 ' * (n // 4) + '000'):
        assert parse_number(text) is None, n
        assert diagnose_number(text) in ('range', 'none'), n
        assert convert(text), n
    assert diagnose_number('9' * n) == 'range'
assert diagnose_number('1' * 13) == 'range' and diagnose_number('1' * 300) == 'range'
assert parse_number('9' * 5000 + 'x') is None and diagnose_number('9' * 5000 + 'x') == 'none'
assert parse_number('1' * 4301 + ',5') is None
for text in ('١٢٣', '\u0663\u0664', 'ⅻ', '１２３', '\x00\x1b[31m', 'twaalf\x07', '\u202e12', '\U0001F600' * 500):
    parse_number(text), diagnose_number(text), convert(text)
long_echo = convert('x' * 5000)[0]
assert len(long_echo) < 400 and 'x' * 41 not in long_echo and '\u2026' in long_echo
ctl = convert('abc\x1b[31m\x07def')[0]
assert '\x1b' not in ctl and '\x07' not in ctl and 'abc' in ctl
assert 'blabla' in convert('blabla')[0] and '\u2026' not in convert('blabla')[0]

# ---- through Game.dispatch
import tempfile
from taalreiziger import terminal
with tempfile.TemporaryDirectory() as folder, patch.multiple(terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups'):
    terminal.persist('numtest', terminal.fresh())
    game = terminal.Game('numtest', autosave=False)
    for cmd in ('getal ' + '9' * 100_000, 'getal 1.' + '000.' * 2000 + '000', 'getal \x1b[31mabc', 'getal 1250'):
        handled, text = out(game.dispatch, cmd)
        assert handled and text.strip(), cmd[:20]
    assert 'duizend tweehonderdvijftig' in text
print('ok')
