"""Spec 03 fix round (reviews CR1-1..CR1-9, TAAL-T3-1/2): fail-closed validator, canonical numbers in refusals, een,
typed-amount detection with parse_number, change line at every payment site, huge amounts, money.json in the snapshot."""
from contextlib import redirect_stdout
import ast
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, PROJECT_ROOT
CODE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)
sys.path.insert(0, str(ROOT / 'tests'))

from taalreiziger import terminal  # noqa: E402
from taalreiziger.engine import answer_fields as af, purse  # noqa: E402
from taalreiziger.engine.money import money  # noqa: E402
from taalreiziger.language import numbers  # noqa: E402
from tools import validate_content as vc  # noqa: E402

CODE2 = "CONTENT = load_content(__name__)\nANSWER_FIELDS = dict(price=1)\n"
ECONOMY = {'other': {}, 'quests': {}}


def write_module(root, name, code, record):
    (root / CONTENT_REL / 'quests').mkdir(parents=True, exist_ok=True)
    (root / CODE_REL / 'quests').mkdir(parents=True, exist_ok=True)
    (root / CODE_REL / f'quests/{name}.py').write_text(code, encoding='utf-8')
    (root / CONTENT_REL / f'quests/{name}.json').write_text(json.dumps({'module': name, **record}), encoding='utf-8')
    return {f'quests/{name}': {}}


class tvm:
    @staticmethod
    def check(record, code, economy=ECONOMY):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            modules = write_module(root, 'sample', code, {'texts': {}, 'feedback': {}, 'answers': {}, **record})
            return vc.money_form_checks(root, modules, economy)


# --- CR1-1: a form spec on a field the validator cannot type is an error ---------------------------------------------------
CODE = '''
CONTENT = load_content(__name__)
LOAN = {'deposit': 12}
DEPOSIT = LOAN['deposit']
print(CONTENT.text('pay', DEPOSIT=DEPOSIT))
'''
for spec in ('cijfer', 'woord', 'kort', 'blijft|blijven'):
    errors, _ = tvm.check({'texts': {'pay': 'Je betaalt {DEPOSIT:%s} waarborg.' % spec}}, code=CODE)
    assert len(errors) == 1 and 'field not typed' in errors[0] and 'DEPOSIT' in errors[0], (spec, errors)
errors, _ = tvm.check({'texts': {'pay': 'Je betaalt {DEPOSIT} waarborg.'}}, code=CODE)
assert errors == [], errors                                  # no form spec: the field prints as it is
with patch.dict(vc.FIELD_KINDS, {'quests/sample': {'DEPOSIT': 'money'}}):
    errors, _ = tvm.check({'texts': {'pay': 'Je betaalt {DEPOSIT:cijfer} waarborg.'}}, code=CODE)
    assert errors == [], errors                              # declared in FIELD_KINDS
errors, _ = tvm.check({'texts': {'pay': 'Je betaalt {DEPOSIT:cijfer} waarborg.'}},
                      code=CODE.replace("DEPOSIT=DEPOSIT", "DEPOSIT=money_format.money(12, 'koper')"))
assert errors == [], errors                                  # typed in the call itself
# the real content passes (the three fields the validator cannot see are declared)
assert vc.FIELD_KINDS['engine/money'] and vc.FIELD_KINDS['engine/shop_display']

# --- TAAL-T3-1: the refusal prints the number in its canonical form ----------------------------------------------------------
A = ('x {p}',)


def refusal(reply, p):
    return af.refusal_text(af.find_slip(reply, A, p=p))


assert refusal('x tweeentwintig koperstuk', money(22, 'koper')) == 'Het bedrag klopt, maar na tweeëntwintig schrijf je “koperstukken”.'
assert refusal('x een goudstukken', money(1, 'goud')) == 'Het bedrag klopt, maar na één schrijf je “goudstuk”.'
assert refusal('x 1 goudstukken', money(1, 'goud')) == 'Het bedrag klopt, maar na 1 schrijf je “goudstuk”.'
assert refusal('x 12 koperstuk', money(12, 'koper')) == 'Het bedrag klopt, maar na 12 schrijf je “koperstukken”.'
assert refusal('x twaalf koperstuk', money(12, 'koper')) == 'Het bedrag klopt, maar na twaalf schrijf je “koperstukken”.'
assert refusal('x tweeentwintig koperstuk', money(22, 'koper')) is not None

# --- TAAL-T3-2: eén (accent on the second e, as 'Eén' lowercased) is accepted and a slip -------------------------------------
one = money(1, 'goud')
for reply in ('x eén goudstuk', 'x Eén goudstuk', 'x één goudstuk', 'x een goudstuk', 'x eén gs', 'x eén', 'x EEN goudstuk'):
    assert af.find_slip(reply, A, p=one) is None and af.normalize(reply) in af.expand(A, p=one), reply
slip = af.find_slip('x Eén goudstukken', A, p=one)
assert slip and slip.kind == 'noun_number' and 'na één schrijf' in af.refusal_text(slip)

# --- CR1-5: the spellings come from numbers.spellings ----------------------------------------------------------------------
assert {'1', 'een', 'één', 'eén'} == numbers.spellings(1)
assert {'22', 'tweeëntwintig', 'tweeentwintig'} == numbers.spellings(22)
assert {'honderd', 'eenhonderd', '100'} == numbers.spellings(100)
assert {'twaalfhonderd', '1200'} <= numbers.spellings(1200) and 'duizend en tweehonderd' in numbers.spellings(1200)
for n in (0, 1, 2, 12, 100, 101, 155, 1100, 2026, 10_000, 999_999):
    assert numbers.spellings(n) and all(numbers.parse_number(s) == n for s in numbers.spellings(n)), n
assert not hasattr(af, '_plain') and "'honderd'" not in Path(af.__file__).read_text(encoding='utf-8')

# --- CR1-7: an amount beyond 999 999 is no slip and no crash -------------------------------------------------------------------
assert af.find_slip('x 10000 zilverstukken', A, p=money(10_000, 'goud')).kind == 'coin'           # 10 000 gs = 1 000 000 ks: no ks spelling, no crash
assert af.find_slip('x 3 zilverstukken', A, p=money(1_000_000, 'goud')) is None
assert af.find_slip('x 1000000 koperstuk', A, p=money(1_000_000, 'koper')) is None

# --- CR1-2 / CR1-3: typed amounts ---------------------------------------------------------------------------------------------
for text, found in (('Afhalen kost 12 koperstukken.', ['12 koperstukken']), ('Dat is tweehonderd koperstukken.', ['tweehonderd koperstukken']),
                    ('duizend koperstukken', ['duizend koperstukken']), ('nul koperstukken', ['nul koperstukken']),
                    ('driehonderd vijftig koperstukken', ['driehonderd vijftig koperstukken']),
                    ('tweeduizend driehonderd zs', ['tweeduizend driehonderd zs']), ('12ks', ['12ks']),
                    ('Om 12 uur en half twaalf.', []), ('Het kost {price} koperstukken.', [])):
    assert vc.typed_amounts(text, {'12'}) == found, (text, vc.typed_amounts(text, {'12'}))
assert vc.money_literals('Beloning: 110 koperstukken en 3 zs.') == ['110 koperstukken']
errors, reports = tvm.check({'texts': {'cost': 'Afhalen kost 12 koperstukken.', 'plain': 'x'}, 'literal_numbers': {'12': 'the hour'}}, CODE2)
assert errors == [] and len(reports) == 1 and 'typed amount' in reports[0], reports       # the hour does not hide an amount
errors, reports = tvm.check({'answers': {'a': ['afhalen 12 koperstukken 12']}, 'literal_numbers': {'12': 'the hour'}}, CODE2)
assert len(reports) == 1 and 'typed amount' in reports[0], reports
CODE3 = CODE2 + "from taalreiziger.records.economy import money as economy_money\nP = economy_money('other', 'q', 'amount')\nprint(CONTENT.text('t', p=P))\n"
errors, reports = tvm.check({'answers': {'a': ['bezorgen {price} half twaalf', 'bezorgen {price} 12 uur']}}, CODE3,
                            {'other': {'q': {'amount': 12}}, 'quests': {}})
assert not any('half twaalf' in r or '12 uur' in r for r in reports), reports              # times are not amounts
assert vc.amount_tokens('bezorgen 17 half twaalf') == ['bezorgen', '17', 'half']

# --- CR1-9: engine/money.json is in the snapshots ----------------------------------------------------------------------------
snapshot = json.loads((ROOT / 'tests/fixtures/content_snapshot.json').read_text(encoding='utf-8'))
assert 'change_line' in snapshot['taalreiziger.engine.money']['content']['texts']
assert 'FORMS' in json.loads((ROOT / 'tests/fixtures/exported_content_hashes.json').read_text(encoding='utf-8'))['taalreiziger.engine.money']

# --- CR1-4: the change line at every payment site (a purse of gold only; the value drops by exactly the price) ------------------
def run(game, command):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    return out.getvalue().replace('\xa0', ' ')


def gold(game, n=3):
    game.s['foundation']['purse'] = {'goud': n, 'zilver': 0, 'koper': 0}
    return purse.purse_value(game.s['foundation'])


def paid_with_change(game, command, price, *extra):
    before = gold(game)
    out = run(game, command)
    assert 'Je krijgt' in out and 'terug' in out, (command, out)
    assert before - purse.purse_value(game.s['foundation']) == price, (command, out)
    for fragment in extra:
        assert fragment in out, (command, fragment, out)
    return out


from taalreiziger.quests import adbar_tool_loan as loan, owned_mount as horse, river_ferry as ferry  # noqa: E402
from taalreiziger.engine import advancement  # noqa: E402


def start(temp, name, room, **profile):
    save = terminal.fresh()
    save['room'] = room
    save['profile'].update(profile)
    terminal.persist(name, save)
    return terminal.Game(name)


with TemporaryDirectory() as temp, patch.multiple(terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'):
    game = start(temp, 'mount', 'fd_wd_hire_stable')
    paid_with_change(game, 'paard koop', horse.BUY_PRICE)
    paid_with_change(game, 'paard voer', horse.FEED_PRICE)
    out = paid_with_change(game, 'paard reis leilon', horse.STABLE_FEE)
    assert out.index('Je krijgt') > out.index('Betaald:')                  # after the line that names the price

    game = start(temp, 'loan', loan.COUNTER)
    game.s['foundation'][loan.STAGES[0].KEY] = {'complete': True}
    paid_with_change(game, 'leen inspectielamp', int(loan.DEPOSIT))

    game = start(temp, 'spec', 'fd_bg_r00', specialisation_changed=True, specialisation='onderzoeker')
    paid_with_change(game, 'specialisatie wissel handelaar', advancement.SWITCH_FEE)

    game = start(temp, 'ferry', ferry.NORTH)
    paid_with_change(game, 'vaar zuidoever', ferry.FARE)
    assert game.s['room'] == ferry.SOUTH

print('PASS: spec 03 fix round')
