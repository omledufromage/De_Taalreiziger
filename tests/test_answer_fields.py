"""Answer expansion from amounts (spec 03, 3.6): forms, refusals, dock_cart, adbar_tool_loan and the contract."""
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import answer_fields as af, foundation
from taalreiziger.engine.money import money, number
from taalreiziger.language.answer_quality import normalize
from taalreiziger.quests import adbar_tool_loan as loan
from taalreiziger.quests import dock_cart as cart
from taalreiziger.quests import linked_quest

# ---------------------------------------------------------------------------------------------- variants and expand
v = set(af.variants(money(12, 'koper')))
assert {'12', 'twaalf', '12 koperstukken', 'twaalf koperstukken', '12 ks', 'twaalf ks', '12ks'} <= v
assert '12 koperstuk' not in v and '1 koperstukken' not in set(af.variants(money(1, 'koper')))
one = set(af.variants(money(1, 'goud')))
assert {'1', 'een', 'één', '1 goudstuk', 'een goudstuk', 'één goudstuk', '1 gs'} <= one
assert {'tweeëntwintig', 'tweeentwintig', '22 zilverstukken', '22 zs'} <= set(af.variants(money(22, 'zilver')))
assert {'100', 'honderd', 'eenhonderd'} <= set(af.variants(money(100, 'koper')))
assert {'honderdeen', 'honderdeneen', '101'} <= set(af.variants(money(101, 'koper')))
assert {'duizend honderd', 'elfhonderd', '1100'} <= set(af.variants(money(1100, 'koper')))
assert 'duizend en een' in set(af.variants(money(1001, 'koper')))
assert {'12 000', '12000', 'twaalfduizend'} <= set(af.variants(money(12000, 'koper')))
assert not any('twintighonderd' in x for x in af.variants(money(2026, 'koper')))
assert set(af.variants(number(12))) == {'12', 'twaalf'}
assert 'twaalf' in af.variants((12, 'koper'))                      # the economy Money tuple works as well
assert af.expand(('afhalen 12 12.00', 'plain')) == ('afhalen 12 12.00', 'plain')   # no field: untouched
out = af.expand(('afhalen {p} 12',), p=money(12, 'koper'))
assert {'afhalen 12 12', 'afhalen twaalf 12', 'afhalen 12 koperstukken 12', 'afhalen twaalf ks 12'} <= set(out)
assert len(out) == len(set(out))
two = af.expand(('{a} van {b}',), a=money(1, 'koper'), b=money(2, 'zilver'))
assert 'een koperstuk van twee zilverstukken' in two and '1 van 2' in two
try:
    af.expand(('{nope}',), p=money(1, 'koper'))
    raise AssertionError('unknown field accepted')
except KeyError:
    pass

# ------------------------------------------------------------------------------------------------------ the slips
T = ('afhalen {p} 12',)
F = dict(p=money(12, 'koper'))
assert af.find_slip('afhalen 12 koperstukken 12', T, **F) is None
s = af.find_slip('afhalen 12 koperstuk 12', T, **F)
assert (s.kind, s.typed, s.noun) == ('noun_number', '12', 'koperstukken')
assert af.find_slip('Afhalen twaalf koperstuk 12', T, **F).kind == 'noun_number'
s = af.find_slip('afhalen 1 koperstukken 12', T, p=money(1, 'koper'))
assert (s.kind, s.noun, s.amount) == ('noun_number', 'koperstuk', '1 koperstuk')
assert af.find_slip('afhalen 1 goudstukken 12', T, p=money(1, 'goud')).kind == 'noun_number'
assert af.find_slip('afhalen 12 zilverstukken 12', T, **F).kind == 'coin'
s = af.find_slip('afhalen 30 koperstukken 12', T, p=money(3, 'zilver'))
assert (s.kind, s.noun, s.amount) == ('coin', 'zilverstukken', '3 zilverstukken')
assert af.find_slip('afhalen 3 koperstukken 12', T, p=money(3, 'zilver')).kind == 'coin'
assert af.find_slip('afhalen 13 koperstuk 12', T, **F) is None       # not the amount: an ordinary wrong answer
assert af.find_slip('afhalen 12 koperstuk 11', T, **F) is None       # the typed rest is wrong
assert af.find_slip('x', ('afhalen 12 12',), **F) is None            # no field in the entry
# refusal text: absent key -> None, never a crash; present key is filled
with patch.dict(af.money_format.CONTENT.record, {'feedback': {}}):   # the keys exist in the content now: take them out
    assert af.refusal_text(s) is None
with patch.dict(af.money_format.CONTENT.record['feedback'], {'wrong_noun_number': 'na {n}: {noun}', 'wrong_coin': 'let op {amount}'}):
    assert af.refusal_text(af.find_slip('afhalen 12 koperstuk 12', T, **F)) == 'na 12: koperstukken'
    assert af.refusal_text(s) == 'let op 3 zilverstukken'


def said(function, *args):
    out = StringIO()
    with redirect_stdout(out):
        function(*args)
    return out.getvalue()


MESSAGES = {'wrong_noun_number': 'SLIP {n} {noun}', 'wrong_coin': 'COIN {amount}'}

# ----------------------------------------------------------------------------------------------------- dock_cart
assert cart.ANSWERS['afhalen 12 12'] == 'afhalen' and cart.READABLE['afhalen 12 12'] == 'afhalen'   # typed answers
templates = ('afhalen {price_afhalen} 12', 'afhalen {price_afhalen} 12.00', 'bezorgen {price_bezorgen} 11.30',
             'bezorger {price_bezorgen} 11.30', 'bezorgen {price_bezorgen} half twaalf')


def cart_game(read=True):
    save = terminal.fresh()
    save['room'] = cart.START
    game = SimpleNamespace(s=save, save=lambda: None, room={})
    if read:
        cart.state(save)['read'] = list(cart.TEXTS)
    return game


def with_templates(templates):
    answers = {}
    for t in templates:
        for a in af.expand((t,), **cart.ANSWER_FIELDS):
            answers[a] = cart.plan_of(normalize(t))
    return patch.multiple(cart, TEMPLATES=templates, ANSWERS=answers, READABLE={normalize(a): p for a, p in answers.items()})


with with_templates(templates), patch.dict(af.money_format.CONTENT.record['feedback'], MESSAGES):
    for reply, plan in (('afhalen 12 12', 'afhalen'), ('afhalen twaalf 12', 'afhalen'), ('afhalen 12 koperstukken 12.00', 'afhalen'),
                        ('afhalen twaalf ks 12', 'afhalen'), ('bezorgen 17 11.30', 'bezorgen'),
                        ('bezorgen zeventien koperstukken half twaalf', 'bezorgen'), ('bezorger 17 ks 11.30', 'bezorgen')):
        game = cart_game()
        said(cart.perform, game, 'voorstel ' + reply)
        assert cart.state(game.s).get('draft') == plan, reply
        assert cart.state(game.s)['attempts'] == 1
    game = cart_game()
    text = said(cart.perform, game, 'voorstel afhalen 12 koperstuk 12')
    assert text.strip() == 'SLIP 12 koperstukken' and cart.state(game.s).get('attempts', 0) == 0 and not cart.state(game.s).get('draft')
    text = said(cart.perform, game, 'voorstel afhalen 12 zilverstukken 12')
    assert 'COIN 12 koperstukken' in text and cart.state(game.s)['attempts'] == 1 and not cart.state(game.s).get('draft')
    text = said(cart.perform, game, 'voorstel afhalen 13 12')
    assert 'COIN' not in text and 'SLIP' not in text and cart.state(game.s)['attempts'] == 2
# without the content keys the slip is an ordinary wrong answer (counted), nothing crashes
with with_templates(templates), patch.dict(af.money_format.CONTENT.record, {'feedback': {}}):
    game = cart_game()
    text = said(cart.perform, game, 'voorstel afhalen 12 koperstuk 12')
    assert cart.state(game.s)['attempts'] == 1 and not cart.state(game.s).get('draft') and text.strip()

# ------------------------------------------------------------------------------------------------ adbar_tool_loan
stage = loan.STAGES[0]
assert 'inspectielamp 12' in stage.answers and 'inspectielamp twaalf' in stage.answers      # typed answers still pass
linked_quest.register_answer_fields(stage.KEY, ('inspectielamp {deposit}',), loan.ANSWER_FIELDS)
fielded = replace(stage, answers=af.expand(('inspectielamp {deposit}',), **loan.ANSWER_FIELDS))
assert {'inspectielamp 12', 'inspectielamp twaalf', 'inspectielamp 12 koperstukken',
        'inspectielamp twaalf koperstukken', 'inspectielamp 12 ks'} <= set(fielded.answers)


def stage_game():
    save = terminal.fresh()
    save['room'] = stage.START
    game = SimpleNamespace(s=save, save=lambda: None, room={})
    fielded.state(save)['sources'] = list(range(len(stage.sources)))
    return game


for reply in ('inspectielamp 12', 'inspectielamp twaalf', 'inspectielamp 12 koperstukken', 'inspectielamp twaalf ks'):
    game = stage_game()
    said(fielded.perform, game, 'antwoord ' + reply)
    assert fielded.state(game.s).get('checked'), reply
with patch.dict(af.money_format.CONTENT.record['feedback'], MESSAGES):
    game = stage_game()
    assert said(fielded.perform, game, 'antwoord inspectielamp 12 koperstuk').strip() == 'SLIP 12 koperstukken'
    assert fielded.state(game.s).get('attempts', 0) == 0 and not fielded.state(game.s).get('checked')
    text = said(fielded.perform, game, 'antwoord inspectielamp 12 zilverstukken')
    assert fielded.feedback in text and 'COIN 12 koperstukken' in text and fielded.state(game.s)['attempts'] == 1
    assert said(fielded.perform, stage_game(), 'antwoord inspectielamp 13').strip() == fielded.feedback

# ------------------------------------------------------------------------------------------------ contract answer
assert not hasattr(foundation, 'PRICE_WORDS')
fare = foundation.ROUTES['gewone']['price']


def contract(reply, messages=None):
    save = terminal.fresh()
    save['room'] = 'fd_wd_stop'
    save['foundation']['quest_state'] = 'active'
    game = SimpleNamespace(s=save, save=lambda: None, room={})
    with patch.dict(af.money_format.CONTENT.record, {'feedback': dict(messages or {})}):   # no messages: the keys are absent
        text = said(foundation.run, game, 'opdracht antwoord ' + reply)
    return save['foundation'], text


for reply in ('gewone 40 2', 'gewone veertig twee', 'gewone 40 koperstukken 2', 'de gewone karavaan veertig koperstukken 2 dagen',
              'gewone veertig ks twee', 'gewone 40 koper 2', 'gewone 40, 2'):
    state, text = contract(reply)
    assert state['quest_state'] == 'delivery', (reply, text)
for reply in ('gewone 41 2', 'gewone 40 3', 'snelle 40 2', 'gewone 40 zilverstukken 2', 'gewone 40 koperstuk 2'):
    state, text = contract(reply)
    assert state['quest_state'] == 'active' and state['quest_attempts'] == 1, reply
state, text = contract('gewone 40 koperstuk 2', MESSAGES)
assert text.strip() == 'SLIP 40 koperstukken' and state['quest_attempts'] == 0
state, text = contract('gewone 40 zilverstukken 2', MESSAGES)
assert 'COIN 40 koperstukken' in text and state['quest_attempts'] == 1 and state['quest_state'] == 'active'
print('ok')
