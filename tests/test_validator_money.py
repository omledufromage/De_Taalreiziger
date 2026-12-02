"""Spec 03 E7: the money and number rules of the content validator (spec section 9.1), the answer-field check (E6) and
the typed samples of the echo checks (E4)."""
import ast
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, PROJECT_ROOT
CODE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)

from taalreiziger.engine import echo  # noqa: E402
from taalreiziger.engine.money import money, number, purse  # noqa: E402
from tools import echo_samples, validate_content as vc  # noqa: E402

ECONOMY = {
    'other': {'dock_cart.quote.afhalen': {'amount': 12}, 'loan.deposit': {'amount': 1}, 'free': {'amount': 0},
              'silver': {'amount': 3, 'coin': 'zilver'}, 'coins.zilverstuk': {'amount': 10}},
    'quests': {'q:one': {'reward': 5}},
}
M12, M1, M0, MZ = ('money', 12, 'koper'), ('money', 1, 'koper'), ('money', 0, 'koper'), ('money', 3, 'zilver')
PURSE, NUM = ('purse', None, None), ('number', None, None)


def errors_of(text, **kinds):
    return vc.text_problems(text, kinds)[0]


def passes(text, **kinds):
    assert errors_of(text, **kinds) == [], (text, errors_of(text, **kinds))


def fails(text, fragment, **kinds):
    found = errors_of(text, **kinds)
    assert any(fragment in problem for problem in found), (text, fragment, found)


# --- form specs: only the four forms (and Woord/Beide), agreement pairs -----------------------------------------------
for spec in ('cijfer', 'woord', 'beide', 'kort', 'Woord', 'Beide', 'blijft|blijven'):
    passes(f'Het kost {{x:{spec}}}.', x=M12)
fails('Het kost {x:cijfers}.', 'unknown form', x=M12)
fails('Het kost {x:Kort}.', 'unknown form', x=M12)
fails('Het kost {x:>5}.', 'unknown form', x=M12)
fails('Er {x:blijft|blijven|blijf}.', 'two forms', x=M12)
fails('Er {x:blijft|}.', 'two forms', x=M12)

# --- money forms only on money and purse fields, count forms only on number fields (rendering with sample values) -------
passes('Je hebt {x:kort}.', x=PURSE)
passes('Er zijn {x:woord} kisten.', x=NUM)
fails('Er zijn {x:kort} kisten.', 'cannot print', x=NUM)                 # kort is a money form
fails('Je hebt {x}.', 'cannot print', x=PURSE)                           # a purse has no bare form
fails('Je hebt {x:cijfer}.', 'cannot print', x=('int', 12, 'koper'))     # a plain int has no forms
passes('Je hebt {x:cijfer}.', x=MZ)
fails('Het is {y:cijfer}.', 'field not typed')                           # a field the validator cannot type fails closed (CR1-1)
passes('Het is {y}.')

# --- one form per text, except woord inside a quotation ----------------------------------------------------------------
passes('Het kost {a:cijfer}, samen {b:cijfer}.', a=M12, b=M12)
fails('Het kost {a:cijfer} en {b:woord}.', 'more than one form', a=M12, b=M12)
fails('Het kost {a:cijfer} en {b:beide}.', 'more than one form', a=M12, b=M12)
passes('Rik zegt: “Dat wordt {a:woord}.” Je betaalt {a:cijfer}.', a=M12)
fails('Rik zegt: “Dat wordt {a:cijfer}.” Je betaalt {a:beide}.', 'more than one form', a=M12)
fails('Je betaalt {a:woord} en {a:cijfer}.', 'more than one form', a=M12)
passes('Je telt {n:woord} kisten en betaalt {a:cijfer}.', n=NUM, a=M12)     # a count is not an amount
passes('{a:blijft|blijven} nog {a:cijfer} over.', a=M12)                    # an agreement pair is not a form

# --- a zero economy value in a printed form --------------------------------------------------------------------------
fails('Het kost {x:cijfer}.', 'is 0 in the economy', x=M0)
fails('Het kost {x}.', 'is 0 in the economy', x=M0)
passes('Het kost {x:cijfer}.', x=M1)

# --- legacy {x} koperstukken: report; error for 1 and for a non-copper coin ----------------------------------------------
errors, legacy = vc.text_problems('Het kost {x} koperstukken.', {'x': M12})
assert errors == [] and legacy == [('x', None)], (errors, legacy)
assert vc.text_problems('Het kost {x} koperstukken.', {}) == ([], [('x', None)])
assert vc.text_problems('Het kost {x} koperstukken.', {'x': M1})[1][0][1]                     # 1: wrong noun
assert vc.text_problems('Het kost {x} koperstukken.', {'x': ('int', 1, 'koper')})[1][0][1]
assert 'zilver' in vc.text_problems('Het kost {x} koperstukken.', {'x': MZ})[1][0][1]         # wrong coin
assert vc.text_problems('Het kost {x:cijfer}.', {'x': MZ}) == ([], [])

# --- typed amounts (digits or words, noun or symbol), the literal_numbers exemption ------------------------------------
assert vc.typed_amounts('Dat kost 12 koperstukken en twaalf zilverstukken, 3 ks, één koperstuk en vijf zs.', set()) == [
    '12 koperstukken', 'twaalf zilverstukken', 'één koperstuk', '3 ks', 'vijf zs']
assert vc.typed_amounts('Dat kost {x} koperstukken om 12 uur; 12 u.', set()) == []
assert vc.typed_amounts('Dat kost {x:woord} ({y:kort}).', set()) == []
assert vc.typed_amounts('Dat kost 12 koperstukken en 7 koperstukken.', {'12'}) == ['12 koperstukken', '7 koperstukken']   # never exempt before a coin word
assert vc.typed_amounts('In de ks-kolom en de zs-lijst staat niets.', set()) == []


def write_module(root, name, code, record, economy=ECONOMY):
    (root / CONTENT_REL / 'quests').mkdir(parents=True, exist_ok=True)
    (root / CODE_REL / 'quests').mkdir(parents=True, exist_ok=True)
    (root / CODE_REL / f'quests/{name}.py').write_text(code, encoding='utf-8')
    (root / CONTENT_REL / f'quests/{name}.json').write_text(json.dumps({'module': name, **record}), encoding='utf-8')
    return {f'quests/{name}': {}}


CODE = '''
from taalreiziger.records.economy import amount as economy_amount, money as economy_money
CONTENT = load_content(__name__)
PRICE = economy_money('other', 'dock_cart.quote.afhalen', 'amount')
DEPOSIT = economy_money('other', 'loan.deposit', 'amount')
ANSWER_FIELDS = dict(price=PRICE, DEPOSIT=DEPOSIT)
print(CONTENT.text('cost', price=PRICE, deposit=DEPOSIT, free=economy_money('other', 'free', 'amount'),
                   reward=economy_amount('quests', 'q:one', 'reward')))
print(CONTENT.text('plain', who='Rik'))
'''


def check(record, code=CODE, economy=ECONOMY):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        modules = write_module(root, 'sample', code, {'texts': {}, 'feedback': {}, 'answers': {}, **record})
        return vc.money_form_checks(root, modules, economy)


# field types are read from the module's own calls
tree = ast.parse(CODE)
kinds = vc.field_kinds(tree, 'quests/sample', ECONOMY)
assert kinds['texts']['cost'] == {'price': M12, 'deposit': M1, 'free': M0, 'reward': ('int', 5, 'koper')}, kinds
assert vc.field_kinds(ast.parse("x = CONTENT.text('k', a=money_format.money(3, 'zilver'), b=money_format.purse.of(d), "
                                "c=money_format.number(2), d=coin_label(3))"), 'm', ECONOMY)['texts']['k'] == {
    'a': ('money', 3, 'zilver'), 'b': PURSE, 'c': NUM}
assert vc.economy_counts(tree, ECONOMY) == {12, 1, 0}          # the quest reward (5) is no answer amount

errors, reports = check({'texts': {'cost': 'Het kost {price:cijfer}, de waarborg is {deposit:cijfer}.', 'plain': 'Dag {who}.'}})
assert errors == [] and reports == [], (errors, reports)
errors, reports = check({'texts': {'cost': 'Het kost {price:cijfer} en {deposit:woord}.', 'plain': 'Dag {who}.'}})
assert len(errors) == 1 and 'more than one form' in errors[0] and 'quests/sample: texts.cost' in errors[0], errors
errors, reports = check({'texts': {'cost': 'Het kost {free:cijfer}.', 'plain': 'x'}})
assert any('is 0 in the economy' in e for e in errors), errors
errors, reports = check({'texts': {'cost': 'Het kost {price} koperstukken, de waarborg {deposit} koperstukken.', 'plain': 'x'}})
assert len(errors) == 1 and 'is 1' in errors[0] and len(reports) == 1 and 'legacy {price}' in reports[0], (errors, reports)

# typed amounts: reports; exempt with a reason in literal_numbers
errors, reports = check({'texts': {'cost': 'Het kost 12 koperstukken.', 'plain': 'x'},
                         'answers': {'a': ['afhalen vijf koperstukken']}})
assert errors == [] and len(reports) == 2 and all('typed amount' in r for r in reports), reports
errors, reports = check({'texts': {'cost': 'Het kost 12 koperstukken.', 'plain': 'x'}, 'literal_numbers': {'12': 'the hour'}})
assert errors == [] and len(reports) == 1, reports           # the exemption never hides a number before a coin word (CR1-2)

# typed economy amounts in answers: reported; exempt in literal_numbers; reward amounts and field answers are fine
errors, reports = check({'answers': {'a': ['afhalen 12 12', 'afhalen {price} 12', 'beloning 5']}})
assert errors == [] and len(reports) == 2 and all('economy amount' in r for r in reports), reports
errors, reports = check({'answers': {'a': ['afhalen {price} 12']}, 'literal_numbers': {'12': 'inleveruur, not money'}})
assert errors == [] and reports == [], (errors, reports)
errors, reports = check({'answers': {'a': ['afhalen {price} 12']}})
assert errors == [] and len(reports) == 1 and '12' in reports[0], reports                 # the hour needs its reason

# E6: every {name} in an answers list is a field the module declares
errors, reports = check({'answers': {'a': ['inspectielamp {DEPOSIT}', 'afhalen {price} uur']}})
assert errors == [], errors
errors, reports = check({'answers': {'a': ['afhalen {prise}', 'inspectielamp {deposit}']}})
assert len(errors) == 2 and all('is not an answer field the module declares' in e for e in errors), errors
assert '{prise}' in errors[0] and '{deposit}' in errors[1]                                 # names are case-sensitive
no_fields = CODE.replace('ANSWER_FIELDS = dict(price=PRICE, DEPOSIT=DEPOSIT)\n', '')
errors, _ = check({'answers': {'a': ['afhalen {price}']}}, code=no_fields)
assert len(errors) == 1 and 'none' in errors[0], errors
registered = no_fields + "\nlinked_quest.register_answer_fields('k', TEMPLATES, dict(price=PRICE))\n"
assert check({'answers': {'a': ['afhalen {price}']}}, code=registered)[0] == []
assert vc.declared_answer_fields(ast.parse(registered)) == {'price'}
assert vc.declared_answer_fields(ast.parse('ANSWER_FIELDS = dict(a=1, b=2)')) == {'a', 'b'}
assert vc.declared_answer_fields(ast.parse("F = {'a': 1}\nANSWER_FIELDS = F")) == {'a'}
assert vc.declared_answer_fields(ast.parse('ANSWER_FIELDS = dict(**other())')) is None     # unreadable: not checked
assert vc.declared_answer_fields(ast.parse('x = 1')) == set()

# literal_numbers needs a reason for every number
with TemporaryDirectory() as folder:
    root = Path(folder)
    for bad in ({'12': ''}, {}, ['12']):
        record = {'texts': {}, 'feedback': {}, 'answers': {}, 'literal_numbers': bad}
        write_module(root, 'sample', 'CONTENT = load_content(__name__)\n', record)
        try:
            vc.validate_module(root / CONTENT_REL / 'quests/sample.json', root / CODE_REL / 'quests/sample.py', set(), ECONOMY, set())
        except ValueError as error:
            assert 'literal_numbers' in str(error), error
        else:
            raise AssertionError(f'literal_numbers {bad!r} accepted')
    write_module(root, 'sample', 'CONTENT = load_content(__name__)\n',
                 {'texts': {}, 'feedback': {}, 'answers': {}, 'literal_numbers': {'12': 'inleveruur, not money'}})
    vc.validate_module(root / CONTENT_REL / 'quests/sample.json', root / CODE_REL / 'quests/sample.py', set(), ECONOMY, set())

# the switch: one constant turns every report into an error
assert vc.money_form_verdict([], ['x: typed amount']) is None
assert 'more than one form' in vc.money_form_verdict(['x: more than one form'], [])
vc.TYPED_AMOUNTS_ARE_ERRORS = True
try:
    message = vc.money_form_verdict([], ['x: typed amount'])
    assert message and 'typed amounts are errors now' in message and 'x: typed amount' in message
    assert vc.money_form_verdict([], []) is None
finally:
    vc.TYPED_AMOUNTS_ARE_ERRORS = False

# --- E4: echo checks and the sample tool use typed samples ---------------------------------------------------------------
assert echo_samples.SAMPLE_PRICE == money(12, 'koper') and echo_samples.SAMPLE_LEFT == purse(0, 2, 15)
assert echo_samples.SAMPLE_COUNT == number(2)
assert echo_samples.render('Voor {price:woord}, over: {left:kort}, {count:woord} stuks.', {'nl': 'de folder'}, None) \
    == 'Voor twaalf koperstukken, over: 2\u00a0zs 15\u00a0ks, twee stuks.'
assert echo_samples.render('Over: {left}.', {'nl': 'de folder'}, None) == 'Over: 2 zilverstukken en 15 koperstukken.'
ALLOWED = echo.ITEM_FIELDS | echo.PERSON_FIELDS | {'price', 'left', 'count'}


def echo_errors(template):
    found = []
    vc.check_template('t', template, ALLOWED, found)
    return found


assert echo_errors('Je koopt {item} voor {price:woord}; over: {left:woord}; {count:cijfer} stuks.') == []
assert echo_errors('Je koopt {item} voor {price}.') == []
assert echo_errors('Er {left:blijft|blijven} {left:cijfer} over.') == []
assert any('unknown form' in e for e in echo_errors('Voor {price:duur}.'))
assert any('cannot print' in e for e in echo_errors('Er zijn {count:kort}.'))
assert any('more than one form' in e for e in echo_errors('Voor {price:woord} of {left:cijfer}.'))
assert echo_errors('Hij zegt: “Voor {price:woord}.” Je betaalt {price:cijfer}.') == []
assert any('takes no argument' in e for e in echo_errors('Je koopt {item:woord}.'))

# the sample check renders with the typed samples (a variant that prints the same text twice is still found)
found = []
vc.sample_check('w', ['Voor {price:woord} koop je {item}.', 'Voor {price:woord} koop je {item}.'], False, 120, found)
assert any('same text as #1' in e and 'twaalf koperstukken' in e for e in found), found

# --- the real content passes (copper amounts and today's texts are reports, not errors) ----------------------------------
assert vc.validate() > 100
assert isinstance(vc.validate.money_reports, list)
print('ok')
