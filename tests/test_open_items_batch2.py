"""Older open items, second batch (TODO 6 code side, 7, 9, and echo point 4 of the parcel hand-in).

- TODO 9: harbor_order never crashes on an edited `perform_match`; dock_cart keys its answers by plan, not by position;
  the validator reports both kinds of mismatch.
- TODO 6: words the code printed itself are content keys. While a key was missing, `optional_text`
  (src/taalreiziger/engine/pending_content.py) used the old word and the validator tied the call to a PENDING_KEYS entry; all keys
  have landed, the lists are empty and the mechanism stays tested below with a throwaway module.
- TODO 7: amounts in Dutch text are template fields filled from economy.json; PENDING_FIELDS lets the code pass a
  field the text does not use yet; the validator reports money literals.
- Echo point 4: the parcel hand-in passes the quest's own reaction and prints the short outcome line with the echo on.
Fixed seeds are not needed: nothing here is random except the echo variants, which the checks do not compare.
"""
from contextlib import redirect_stdout
import json
from io import StringIO
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, DATA_DIR, PROJECT_ROOT
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)
CODE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)
sys.path.insert(0, str(ROOT / 'tests'))
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # noqa: E402,E702  (default `uit`; the echo is switched on per check below)
from taalreiziger import terminal  # noqa: E402
from taalreiziger.records import economy  # noqa: E402
from taalreiziger.engine import class_actions, foundation, lighting, reward_perks  # noqa: E402
from taalreiziger.engine.pending_content import optional_text  # noqa: E402
from taalreiziger.quests import dock_cart, harbor_order  # noqa: E402
from taalreiziger.story import marches_authority  # noqa: E402
import tools.validate_content as vc  # noqa: E402


def out_of(function, *args):
    out = StringIO()
    with redirect_stdout(out):
        function(*args)
    return out.getvalue()


def texts(module, **changes):
    return patch.dict(module.CONTENT.record['texts'], changes)


# ---------------------------------------------------------------------------------------------------------------- optional_text
class Fake:
    def __init__(self, record):
        self.record = record


fake = Fake({'texts': {'a': 'tekst {x}', 'b': {'text': 'plain', 'register': 'informeel'}}})
assert optional_text(fake, 'a', 'terug', x=1) == 'tekst 1'          # the key wins over the fallback
assert optional_text(fake, 'b', 'terug') == 'plain'
assert optional_text(fake, 'c', 'terug {x}', x=2) == 'terug 2'      # missing key: the fallback, filled the same way
assert optional_text(fake, 'c') is None and optional_text(fake, 'c', None, x=1) is None

# ---------------------------------------------------------------------------------------------------------------- TODO 9: harbor_order
good = 'bestel balie twee katoenen doeken 12'
assert harbor_order.terms('balie') == ('katoenen doek', 2, 12)
assert harbor_order.read_order(good) == ('balie', 'katoenen doek', 2, 12)
assert harbor_order.read_order('bestel buitenkade een zeildoek 14.') == ('buitenkade', 'zeildoek', 1, 14)
assert harbor_order.read_order('bestel balie drie katoenen doeken 12') is None      # wrong input, as before
assert harbor_order.read_order('bestel') is None and harbor_order.read_order('') is None
BROKEN = {
    'does not compile': 'bestel (balie|buitenkade',
    'three groups': r'bestel (balie|buitenkade) (\d|een|één|twee) (katoenen doeken?|zeildoek)',
    'five groups': r'bestel (balie|buitenkade) (\d|een|één|twee) (katoenen doeken?|zeildoek) (\d+) (koperstukken)',
    'unknown count': r'bestel (balie|buitenkade) (drie|\d) (katoenen doeken?|zeildoek) (\d+)',
    'unknown choice': r'bestel (kade) (\d|een|één|twee) (katoenen doeken?|zeildoek) (\d+)',
    'optional groups': r'bestel (balie)? (\d|een|één|twee)? (katoenen doeken?|zeildoek)? (\d+)?',
    'total not a number': r'bestel (balie|buitenkade) (\d|een|één|twee) (katoenen doeken?|zeildoek) (\w+)',
}


class Fake_game:
    def __init__(self):
        self.s = terminal.fresh()
        self.s['room'] = harbor_order.START
        self.saved = 0

    def save(self):
        self.saved += 1


REPORTED = {'does not compile', 'three groups', 'five groups', 'unknown choice', 'unknown count', 'optional groups'}   # what the validator can see
for label, pattern in BROKEN.items():
    with texts(harbor_order, perform_match=pattern):
        for command in ('bestel balie twee katoenen doeken 12', 'bestel buitenkade drie zeildoek 14',
                        'bestel kade 1 zeildoek 14', 'bestel balie  zeildoek ', 'bestel balie twee katoenen doeken x'):
            result = harbor_order.read_order(command)       # never raises (KeyError, ValueError, re.error)
            assert result is None or (result[0] in harbor_order.ORDERS and isinstance(result[3], int)), (label, command, result)
        game = Fake_game()
        task = harbor_order.state(game.s)
        task.update(prices=True, notice=True)
        text = out_of(harbor_order.perform, game, 'bestel buitenkade drie zeildoek 14')     # whatever the pattern says
        assert text.strip() and task['attempts'] == 1 and 'order' not in task, (label, text)
        problems = vc.quest_content_problems()
        assert bool(problems) == (label in REPORTED), (label, problems)
        assert all(line.startswith('harbor_order: perform_match') for line in problems), problems
assert vc.quest_content_problems() == []                       # the real content is fine
game = Fake_game()
task = harbor_order.state(game.s)
task.update(prices=True, notice=True)
assert out_of(harbor_order.perform, game, 'bestel balie twee katoenen doeken 99') == harbor_order.CONTENT.text('perform_print_7') + '\n'
assert out_of(harbor_order.perform, game, good) == harbor_order.CONTENT.text('perform_print_12') + '\n'
assert task['order'] == 'balie' and task['attempts'] == 2 and game.saved == 2

# ---------------------------------------------------------------------------------------------------------------- TODO 9: dock_cart
from taalreiziger.engine import answer_fields  # noqa: E402
from taalreiziger.language.answer_quality import normalize  # noqa: E402
answers = dock_cart.CONTENT.answers('main')          # templates with amount fields (spec 03, 3.6)
expanded = [a for template in answers for a in answer_fields.expand((template,), **dock_cart.ANSWER_FIELDS)]
assert set(dock_cart.ANSWERS.values()) == set(dock_cart.PLANS) == {'afhalen', 'bezorgen'}
assert tuple(dock_cart.ANSWERS) == tuple(dict.fromkeys(expanded)) and len(dock_cart.READABLE) <= len(dock_cart.ANSWERS)
for answer in expanded:
    assert dock_cart.ANSWERS[answer] == dock_cart.READABLE[normalize(answer)] == ('afhalen' if answer.startswith('afhalen') else 'bezorgen'), answer
# Reordering, or adding an answer, in the content file cannot pair an answer with the wrong plan.
assert dock_cart.plan_of('bezorger 17 11 30') == 'bezorgen' and dock_cart.plan_of('afhalen 12 12') == 'afhalen'
assert dock_cart.plan_of('haasten 21 11') is None and dock_cart.plan_of('') is None
shuffled = {'main': [*reversed(answers), 'ophalen 12 12']}
with patch.dict(dock_cart.CONTENT.record['answers'], shuffled):
    rebuilt = {normalize(a): dock_cart.plan_of(normalize(a)) for t in dock_cart.CONTENT.answers('main')
               for a in answer_fields.expand((t,), **dock_cart.ANSWER_FIELDS) if dock_cart.plan_of(normalize(a))}
    assert rebuilt == dock_cart.READABLE                       # same pairing in any order; the unknown answer is dropped
    problems = vc.quest_content_problems()
    assert problems == [f"dock_cart: answer 'ophalen 12 12' names no plan (it must start with one of ['afhal', 'bezorg'])"], problems
with patch.dict(dock_cart.CONTENT.record['answers'], {'main': [a for a in answers if a.startswith('afhalen')]}):
    assert vc.quest_content_problems() == ["dock_cart: no accepted answer for plan 'bezorgen'"]
with patch.dict(dock_cart.CONTENT.record['answers'], {'main': [a for a in answers if 'half' not in a and 'bezorg' not in a] + ['bezorgen 18 11.30']}):
    assert any('registry price 17' in p for p in vc.quest_content_problems())
assert [dock_cart.PLANS[plan][0] for plan in ('afhalen', 'bezorgen')] == [
    economy.amount('other', 'dock_cart.quote.afhalen', 'amount'), economy.amount('other', 'dock_cart.quote.bezorgen', 'amount')]
# The old latent mismatch: `afhalen 12 12.00` is read like the other spellings.
assert dock_cart.READABLE[normalize('afhalen 12 12.00')] == 'afhalen'

PT1_PENDING = {'not_hungry', 'not_thirsty', 'eat_usage', 'sell_one_at_a_time', 'wear_usage', 'wear_not_clothing'}   # the writer's PT1 refusals
# ---------------------------------------------------------------------------------------------------------------- TODO 6: landed keys
# Every key listed as pending has landed and the code reads it with CONTENT.text; the PENDING mechanism stays (empty).
assert vc.PENDING_KEYS == set() and vc.PENDING_FIELDS == set()   # every key has landed
for key, label in (('status_compared', class_actions.COMPARED), ('status_performed', class_actions.PERFORMED),
                   ('status_prepared', class_actions.PREPARED)):
    assert key in class_actions.CONTENT.record['texts'], f'{key} is missing from the content file'     # landed: plain lookup
    assert class_actions.STATUS_LABELS[label] == class_actions.CONTENT.text(key) == label   # saves hold the old words (the IDs)
assert (class_actions.COMPARED, class_actions.PERFORMED, class_actions.PREPARED) == ('vergeleken', 'uitgevoerd', 'voorbereid')
assert lighting.item_tags({'kind': 'magic'}) == ' (Magisch)' and lighting.item_tags({}) == ''
with texts(lighting, item_tag_magic=' [magie]'):
    assert lighting.item_tags({'kind': 'magic'}) == ' [magie]' and lighting.item_tags({}) == ''
save = terminal.fresh()
assert foundation.container_contents(save, 'sleutelring').endswith('leeg')
with texts(foundation, container_empty='niets'):
    assert foundation.container_contents(save, 'sleutelring').endswith('niets')
game = terminal.Game.__new__(terminal.Game)
game.s = save
assert game.interaction_hint('kijk', 'ga') == ' (Typ ' + ' · '.join(terminal.italic(c) for c in ('kijk', 'ga')) + '.)'
with texts(terminal, interaction_hint=' <{commands}>'):
    assert game.interaction_hint('kijk') == ' <' + terminal.italic('kijk') + '>'
save['wilderness']['tips'] = False
assert game.interaction_hint('kijk') == ''
game.s['room'] = marches_authority.GARDEN
assert marches_authority.local_scene(game) == marches_authority.CONTENT.text('local_scene_return') + \
    f'{marches_authority.ROAD} of {marches_authority.TAERN}.'
with texts(marches_authority, local_scene_choice='{taern} / {road}'):
    assert marches_authority.local_scene(game).endswith(f'{marches_authority.TAERN} / {marches_authority.ROAD}')

# The validator ties optional_text to PENDING_KEYS, in both directions, and a landed key is reported.
with TemporaryDirectory() as folder:
    root = Path(folder)
    for name in (CODE_REL / 'engine/shop_display.py', CONTENT_REL / 'engine/shop_display.json', DATA_REL / 'economy.json',
                 CODE_REL / 'quests/museum_visit.py', CONTENT_REL / 'quests/museum_visit.json'):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, root / name)
    (root / 'tools').mkdir()
    exceptions = json.loads((ROOT / 'tools/content_exceptions.json').read_text(encoding='utf-8'))
    (root / 'tools/content_exceptions.json').write_text(
        json.dumps({'engine/shop_display': exceptions['engine/shop_display']}), encoding='utf-8')
    data = json.loads((root / DATA_REL / 'economy.json').read_text(encoding='utf-8'))
    (root / DATA_REL / 'economy.json').write_text(json.dumps({key: {} for key in data} | {
        'quests': {'quest.museum_visit': data['quests']['quest.museum_visit']}}), encoding='utf-8')
    module = root / CODE_REL / 'engine/shop_display.py'
    original = module.read_text(encoding='utf-8')
    base = vc.validate(root)

    def rejects(message, source, pending=(), fields=()):
        module.write_text(source, encoding='utf-8')
        with patch.object(vc, 'PENDING_KEYS', set(pending)), patch.object(vc, 'PENDING_FIELDS', set(fields)):
            try:
                vc.validate(root)
            except ValueError as error:
                assert message in str(error), error
            else:
                raise AssertionError(f'accepted: {message}')

    def accepts(source, pending=(), fields=()):
        module.write_text(source, encoding='utf-8')
        with patch.object(vc, 'PENDING_KEYS', set(pending)), patch.object(vc, 'PENDING_FIELDS', set(fields)):
            assert vc.validate(root) == base

    call = "\nfrom taalreiziger.engine.pending_content import optional_text\nTAIL = optional_text(CONTENT, 'nieuw', 'Nog niet door de schrijver.', a=1)\n"
    entry = ('shop_display', 'texts', 'nieuw')
    accepts(original + call, pending=[entry])                                 # key missing, entry present, fallback allowed
    rejects('only for a key in PENDING_KEYS', original + call)                 # no entry
    rejects("stale entry", original, pending=[entry])                         # entry, but no call
    rejects('outside the allow-list', original + call.replace('Nog niet door de schrijver.', 'x') + "X = 'Een Nederlandse zin.'\n",
            pending=[entry])                                                  # the fallback does not open the allow-list
    rejects('inconsistent template arguments', original + call + "Y = optional_text(CONTENT, 'nieuw', 'a', b=2)\n", pending=[entry])
    rejects('use optional_text(CONTENT', original + call.replace("'nieuw'", 'name'), pending=[entry])
    # CR1-1: a pending key is exempt only through optional_text; a plain lookup of the absent key is reported as missing.
    plain_call = "\nPLAIN = CONTENT.text('nieuw', a=1)\n"
    rejects('missing or unused keys', original + plain_call, pending=[entry])
    rejects('missing or unused keys', original + call + plain_call, pending=[entry])
    # CR-F1-1: the same holds for the other groups: optional_text reaches only `texts`, so a pending feedback key is reported.
    feedback_call = "\nPLAIN_FB = CONTENT.feedback('nieuw_fb')\n"
    rejects('missing or unused keys', original + feedback_call, pending=[('shop_display', 'feedback', 'nieuw_fb')])
    content_file = root / CONTENT_REL / 'engine/shop_display.json'
    record = json.loads(content_file.read_text(encoding='utf-8'))
    original_content = content_file.read_text(encoding='utf-8')
    record['texts']['nieuw'] = 'Er is {a}.'
    content_file.write_text(json.dumps(record), encoding='utf-8')
    rejects('now exist: remove from PENDING_KEYS', original + call, pending=[entry])  # the key landed
    rejects('only for a key in PENDING_KEYS', original + call)                 # entry removed: use CONTENT.text
    accepts(original + call.replace("optional_text(CONTENT, 'nieuw', 'Nog niet door de schrijver.', a=1)", "CONTENT.text('nieuw', a=1)"))
    # PENDING_FIELDS: a field the code passes and the text does not use yet.
    record['texts']['nieuw'] = 'Er is niets.'
    content_file.write_text(json.dumps(record), encoding='utf-8')
    plain = original + "\nTAIL = CONTENT.text('nieuw', a=1)\n"
    rejects('template field mismatch', plain)
    accepts(plain, fields=[entry])
    record['texts']['nieuw'] = 'Er is {a}.'
    content_file.write_text(json.dumps(record), encoding='utf-8')
    rejects('remove it from PENDING_FIELDS', plain, fields=[entry])
    record['texts']['nieuw'] = 'Er is {b}.'
    content_file.write_text(json.dumps(record), encoding='utf-8')
    rejects('template field mismatch', plain, fields=[entry])
    content_file.write_text(original_content, encoding='utf-8')

# The real tree: every pending entry is in use, the validator passes.
assert vc.validate() > 100

# ---------------------------------------------------------------------------------------------------------------- TODO 7: amounts as fields
FARE_GEWONE = economy.amount('transport', 'foundation.gewone.price', 'fare')
FARE_SNELLE = economy.amount('transport', 'foundation.snelle.price', 'fare')
REWARD = economy.amount('quests', 'foundation.contract.reward', 'reward')
assert foundation.ROUTES['gewone']['price'] == FARE_GEWONE and foundation.CONTRACT['reward'] == REWARD
with texts(foundation, offer_text_return_2='[{reward:cijfer}]'):
    assert foundation.offer_text().startswith('[11 zilverstukken]')
# Answer check: the fare forms come from the registry amount through the answer fields (spec 03, 3.6); PRICE_WORDS is gone.
assert not hasattr(foundation, 'PRICE_WORDS') and FARE_GEWONE == 40
assert {'gewone 40 2', 'gewone veertig twee'} <= set(foundation.answer_fields.expand(
    foundation.CONTRACT_ANSWER_TEMPLATES, price=foundation.contract_fare()))
assert vc.money_literals('Beloning: 110 koperstukken. En twaalf koperstukken, 1 goudstuk.') == [
    '110 koperstukken', 'twaalf koperstukken', '1 goudstuk']
assert vc.money_literals('Je krijgt {reward} koperstukken om 12 uur.') == []
reports = vc.money_literal_reports(CONTENT_DIR)
# the texts that now use a template field are no longer reported; literals that remain are (TODO 7, for the designer)
assert not any('foundation: texts.run_print_84' in line for line in reports), reports
assert not any('foundation: texts.run_print_77_message' in line for line in reports), reports   # now a template field
assert reward_perks.BREAD_PRICE == 8 and reward_perks.discounted_price(8, 3) == 6
assert reward_perks.shop_price({'foundation': {}}, {'price': 8, 'buyback': 3}) == 8
assert reward_perks.discounted_price(8, 7) == 8                   # a sale price never equals the card price


# ---------------------------------------------------------------------------------------------------------------- echo point 4
def delivery(slot, mode):
    save = terminal.fresh()
    save['room'] = 'fd_nw_guild'
    found = save['foundation']
    found['quest_state'] = 'delivery'
    found['journeys'] = [{'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True}]
    save['magicSettings']['echo'] = mode
    terminal.persist(slot, save)
    return terminal.Game(slot)


def hand_in(slot, mode):
    game = delivery(slot, mode)
    out = StringIO()
    with redirect_stdout(out):
        assert game.run('geef pakket aan fien')
    assert game.s['foundation']['quest_state'] == 'complete'
    assert terminal.Game(slot).s['foundation']['quest_state'] == 'complete'    # saved
    return out.getvalue()


REACTION = 'Fien kijkt op het etiket: “Mijn eigen dank, voor dit pakket.”'
with TemporaryDirectory() as folder, patch.multiple(terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups'):
    full = foundation.CONTENT.text('run_print_84', reward=foundation.CONTRACT['reward_money'])
    # The writer's keys are in the content: `uit` keeps the full line; `kort` and `volledig` print the short line
    # (run_print_84_echo) and `volledig` also Fien's reaction (reaction_parcel_handin), never the full line.
    short = foundation.CONTENT.text('run_print_84_echo', reward=foundation.CONTRACT['reward_money'])
    assert full in hand_in('plain-uit', 'uit')
    for mode in ('kort', 'volledig'):
        text = hand_in(f'plain-{mode}', mode)
        assert short in text and full not in text, (mode, text)
    assert foundation.CONTENT.text('reaction_parcel_handin').split('{Person}')[1] in hand_in('plain-react', 'volledig')
    assert foundation.CONTENT.text('reaction_parcel_handin').split('{Person}')[1] not in hand_in('plain-react-kort', 'kort')
    # Both keys present: `uit` keeps the full line and no reaction; `volledig` has the echo, Fien's own reaction and
    # the short line with the reward through coin_label; `kort` has no reaction (never in `kort`) but the short line.
    with texts(foundation, run_print_84_echo='Juiste route. Beloning: {reward:cijfer}.', reaction_parcel_handin=REACTION,
               run_print_84='VOLLEDIG {reward:cijfer}'):
        text = hand_in('keys-uit', 'uit')
        assert 'VOLLEDIG 11 zilverstukken' in text and 'Juiste route' not in text and REACTION not in text
        text = hand_in('keys-volledig', 'volledig')
        assert REACTION in text.replace('\x1b[3m', '').replace('\x1b[0m', '') or 'Mijn eigen dank' in text, text
        assert f'Juiste route. Beloning: {format(foundation.CONTRACT['reward_money'], 'cijfer')}.' in text and 'VOLLEDIG' not in text, text
        assert text.index('Mijn eigen dank') < text.index('Juiste route')               # echo, reaction, then the status
        text = hand_in('keys-kort', 'kort')
        assert 'Mijn eigen dank' not in text and 'Juiste route. Beloning:' in text and 'VOLLEDIG' not in text
    # Only the short line reworded.
    with texts(foundation, run_print_84_echo='Kort. {reward:cijfer}'):
        assert 'Kort. ' + format(foundation.CONTRACT['reward_money'], 'cijfer') in hand_in('short-only', 'volledig')
    # Only the reaction reworded: the short line stays, the full line does not return.
    with texts(foundation, reaction_parcel_handin=REACTION):
        text = hand_in('react-only', 'volledig')
        assert 'Mijn eigen dank' in text and short in text and full not in text
    # run_print_16: the answer line fills the fare and the reward.
    save = terminal.fresh()
    save['room'] = 'fd_wd_stop'
    save['foundation']['quest_state'] = 'active'
    save['magicSettings']['echo'] = 'uit'
    terminal.persist('answer', save)
    game = terminal.Game('answer')
    with texts(foundation, run_print_16='{price}/{reward}'), patch.object(foundation.echo, 'ANSWER_ECHO_ALWAYS', False):
        out = StringIO()
        with redirect_stdout(out):
            game.run('opdracht antwoord gewone 40 2')
        assert out.getvalue().strip() == f'{FARE_GEWONE}/{foundation.CONTRACT["reward_money"].amount}', out.getvalue()
        assert game.s['foundation']['quest_state'] == 'delivery'
print('ok')
