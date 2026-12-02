"""Spec 03 E4: echo texts accept the money formatter's form specs ({price:cijfer}, {left:kort}, {count:woord} ...)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from taalreiziger.engine import echo
from taalreiziger.engine.money import money, number, purse

FOLDER = {'id': 'folder', 'nl': 'de folder', 'number': 'sg', 'countable': True, 'pronoun': 'hem'}
failures = []


def check(ok, note=''):
    if not ok:
        failures.append(note)
        print('FAIL', note)


def fill(template, **extra):
    return echo.fill(template, FOLDER, None, extra)


P12, P1 = money(12, 'koper'), money(1, 'koper')
LEFT = purse(1, 2, 15)
cases = [
    ('{price}', {'price': P12}, '12 koperstukken'),                 # bare: as the old coin label
    ('{price:cijfer}', {'price': P12}, '12 koperstukken'),
    ('{price:woord}', {'price': P12}, 'twaalf koperstukken'),
    ('{price:Woord}', {'price': P1}, 'Eén koperstuk'),
    ('{price:beide}', {'price': P12}, 'twaalf koperstukken (12 ks)'),
    ('{price:kort}', {'price': P12}, '12 ks'),
    ('{price:blijft|blijven}', {'price': P1}, 'blijft'),
    ('{price:blijft|blijven}', {'price': P12}, 'blijven'),
    ('{left}', {'left': LEFT}, '1 goudstuk, 2 zilverstukken en 15 koperstukken'),
    ('{left:kort}', {'left': LEFT}, '1 gs 2 zs 15 ks'),
    ('{left:woord}', {'left': purse(0, 0, 3)}, 'drie koperstukken'),
    ('{left:blijft|blijven}', {'left': purse(0, 1, 0)}, 'blijft'),
    ('{left:blijft|blijven}', {'left': LEFT}, 'blijven'),
    ('{count}', {'count': number(12)}, '12'),
    ('{count:woord}', {'count': number(12)}, 'twaalf'),
    ('{count:cijfer}', {'count': number(12)}, '12'),
    ('{count:beide}', {'count': number(1)}, 'één (1)'),
    ('{count:kist|kisten}', {'count': number(1)}, 'kist'),
    ('{count:kist|kisten}', {'count': number(12)}, 'kisten'),
    ('{price}', {'price': '8 koperstukken'}, '8 koperstukken'),     # legacy string
    ('Je betaalt {price:woord} voor {item} ({n:ligt|liggen}).', {'price': P12}, 'Je betaalt twaalf koperstukken voor de folder (ligt).'),
]
for template, extra, want in cases:
    got = fill(template, **extra)
    check(got is not None and got.replace(' ', ' ') == want, f'{template!r}: {got!r} != {want!r}')

# wrong input makes the variant unavailable, never a half-filled text or a crash
for template, extra in [('{price:foo}', {'price': P12}), ('{left}', {'left': purse(0, 0, 0)}),
                        ('{count:kort}', {'count': number(2)}), ('{price:cijfer}', {'price': '8 koperstukken'}),
                        ('{price:cijfer}', {})]:
    check(fill(template, **extra) is None, f'{template!r} should be unavailable')

# through act(): patched content, typed values, the status line and the left line
class Game:
    def __init__(self):
        self.s = {'room': 'x'}


out = []
echo.use_content({'echo': {'koop': ['Voor {price:woord} koop je {item}.'] * 5},
                  'status': {'betaald': 'Je betaalt {price:cijfer}.', 'over': 'Over: {left:kort}.'}})
import io
from contextlib import redirect_stdout
buffer = io.StringIO()
with redirect_stdout(buffer):
    done = echo.act(Game(), 'koop', item=FOLDER, status='betaald', price=P12, left=LEFT)
echo.use_content(None)
check(done and buffer.getvalue() == 'Voor twaalf koperstukken koop je de folder.\nOver: 1 gs 2 zs 15 ks.\n',
      repr(buffer.getvalue()))

if failures:
    sys.exit(1)
print('ok')
