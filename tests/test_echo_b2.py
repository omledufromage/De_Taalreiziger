"""Narrated echo, phase 2 batch B2 (docs/design/02-narrated-echo.md, 10.1): `draag` / `trek ... aan`, `eet`, `drink`,
`vul` (item-only), the need status lines, and the money tail driven by the action table.

The Dutch used here is test fixture text, not game content: the real `resources/content/engine/echo.json` is the writer's.
Every game test runs with fixture content; the section "no content" runs without it.
"""
from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.content_loader import read_content
from taalreiziger.engine import appearance, echo, foundation, lighting, purse

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


def fixture(**changes):
    data = copy.deepcopy(BASE)
    data['echo'].update({
        'draag': ['Je trekt {item} aan.', 'Je doet {item} aan en trekt {it} recht.', 'Voorzichtig trek je {item_deze} aan.'],
        'eet': ['Je eet {item} op.'] * 5,
        'drink': ['Je drinkt {item} uit je fles.'] * 3,
    })
    data['item'] = {**data.get('item', {}),
                    'water': {'vul': ['Je vult je fles met {item}.', 'Het {item_bare} stroomt in je fles.', 'Je vult je fles bij.']},
                    'lampolie': {'vul': ['Je giet {item_een} in je lantaarn.', 'Je vult je lantaarn met {item}.',
                                         'De lantaarn krijgt {item_een}.']}}
    data['status'] = {**data['status'], 'honger': 'Je hebt minder honger.', 'verzadigd': 'Je hebt geen honger meer.',
                      'dorst': 'Je hebt minder dorst.', 'gelest': 'Je hebt geen dorst meer.'}
    data.update(changes)
    return data


def valid_fixture(**changes):
    """Fixture content that passes the validator (no two variants alike); the game tests use identical variants so the text is fixed."""
    data = fixture(**changes) if changes else fixture()
    data['echo']['eet'] = ['Je eet {item} op.', 'Je pakt {item} en eet {it} op.', 'Voorzichtig eet je {item} op.',
                           'Je eet {item} langzaam op.', 'Je neemt een hap van {item}.']
    data['echo']['drink'] = ['Je drinkt {item}.', 'Je drinkt {item} uit je fles.', 'Voorzichtig drink je {item}.']
    return data


TEMP = TemporaryDirectory()
SAVES = Path(TEMP.name)
patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups').start()
echo.use_content(fixture())
echo.seed(5)


def new_game(slot, **settings):
    save = terminal.fresh()
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


# --- the action table ---------------------------------------------------------------------------------------------
check(echo.ACTIONS['koop'].money == 'betaald' and echo.ACTIONS['verkoop'].money == 'ontvangen')
check(echo.ACTIONS['neem'].money is None and echo.ACTIONS['eet'].need == 'honger' and echo.ACTIONS['drink'].need == 'dorst')
check(echo.ACTIONS['vul'].items == ('water', 'lampolie') and echo.ACTIONS['eet'].items is None)
check({name for name, row in echo.ACTIONS.items() if row.count} == {'koop', 'verkoop'})     # D1, E1: only koop and verkoop take a quantity
check(not any(row.person for name, row in echo.ACTIONS.items() if name in ('draag', 'eet', 'drink', 'vul')))

# --- draag / trek ... aan -------------------------------------------------------------------------------------------
SJAAL = appearance.clothing()['sjaal']['nl']
game = new_game('b2-draag')
game.s['foundation']['goods']['sjaal'] = 1
text = say(game, 'draag sjaal')
check('wollen sjaal' in text and 'aan' in text and text.count('\n') == 1, text)
slot = appearance.wardrobe(game.s)['sjaal']['slot']
check(game.s['wear'][slot] == 'sjaal')
ALREADY = appearance.CONTENT.text('handle_already_worn', value=SJAAL) + '\n'
check(say(game, 'draag sjaal') == ALREADY)                                  # already worn: the refusal, no echo
check(say(game, 'trek sjaal aan') == ALREADY)
check(game.s['wear'][slot] == 'sjaal')
with patch.dict(appearance.CONTENT.record['texts'], {'handle_already_worn': 'Je draagt {value} al.'}):
    check(say(game, 'draag sjaal') == f'Je draagt {SJAAL} al.\n')
# `trek ... aan` is the same command
game.s['wear'].pop(slot)
text = say(game, 'trek sjaal aan')
check(game.s['wear'][slot] == 'sjaal' and text.count('\n') == 1 and 'sjaal' in text, text)
game.s['wear'].pop(slot)
check('sjaal' in say(game, 'trek de sjaal aan') and game.s['wear'][slot] == 'sjaal')
# swapping in a slot echoes only the new item
shoes = [k for k, v in appearance.clothing().items() if v.get('slot') == 'schoenen']
game.s['foundation']['goods']['wandelschoenen'] = 1
before = game.s['wear'].get('schoenen')
text = say(game, 'draag wandelschoenen')
SHOE = appearance.wardrobe(game.s)['wandelschoenen']
DRAAG = {echo.fill(template, SHOE) for template in fixture()['echo']['draag']}
check(game.s['wear']['schoenen'] == 'wandelschoenen' and text.rstrip('\n') in DRAAG and None not in DRAAG, text, DRAAG)   # CR1-2: exactly a fixture line
check(text.count('\n') == 1 and (not before or appearance.wardrobe(game.s)[before]['nl'] not in text), text, before)
# refusals print no echo: not owned, unknown clothing, other `trek` commands are left alone
game = new_game('b2-draag-refuse')
text = say(game, 'draag muts')
check(text == appearance.CONTENT.text('handle_print_5') + '\n' or text == appearance.CONTENT.text('handle_print_4', key='muts') + '\n', text)   # CR1-2: the old refusal, exactly
check(game.s['wear'].get('hoofd') != 'muts' and 'muts' not in game.s['wear'].values())
with redirect_stdout(StringIO()):
    check(appearance.handle(game, 'trek aan de bel') is False)
    check(appearance.handle(game, 'trek sjaal') is True)      # [R35] a garment without its particle: the usage line
# kort: still one sentence; uit: the old line
game = new_game('b2-draag-modes', echo='uit')
game.s['foundation']['goods']['sjaal'] = 1
check(say(game, 'draag sjaal') == appearance.CONTENT.text('handle_print_2', value=SJAAL) + '\n')
game = new_game('b2-draag-kort', echo='kort')
game.s['foundation']['goods']['sjaal'] = 1
check(say(game, 'draag sjaal').count('\n') == 1)
# reload: no echo state in the save
game = new_game('b2-draag-reload')
game.s['foundation']['goods']['sjaal'] = 1
say(game, 'draag sjaal')
check('echo_state' not in str(game.s) and 'recent' not in str(game.s))
# no content: the old line
echo.use_content({})
game = new_game('b2-draag-none')
game.s['foundation']['goods']['sjaal'] = 1
check(say(game, 'draag sjaal') == appearance.CONTENT.text('handle_print_2', value=SJAAL) + '\n')
echo.use_content(fixture())

# --- doe / trek <kleding> uit (D3) --------------------------------------------------------------------------------------------------
check(echo.ACTIONS['trek_uit'].minimum == 3 and not echo.ACTIONS['trek_uit'].count and not echo.ACTIONS['trek_uit'].person)
for verb in ('doe', 'trek'):
    echo.use_content({**fixture(), 'echo': {**fixture()['echo'], 'trek_uit': ['Je trekt {item} weer uit.', 'Je doet {item} uit en vouwt {it} op.', 'Even later is {item_deze} uit.']}})
    game = new_game(f'b2-uit-{verb}')
    game.s['foundation']['goods']['sjaal'] = 1
    say(game, 'draag sjaal')
    text = say(game, f'{verb} sjaal uit')
    check(slot not in game.s['wear'] and text.count('\n') == 1 and 'sjaal' in text and text != appearance.CONTENT.text('handle_print', value=SJAAL) + '\n', text)
    check(say(game, f'{verb} de sjaal uit').count('\n') == 1 and slot not in game.s['wear'])     # not worn: refusal, no echo
    check(not any(v in say(game, f'{verb} sjaal uit') for v in ('weer uit', 'vouwt', 'Even later')))
    check(say(game, f'{verb} muts uit') != '' and not any(v in say(game, f'{verb} muts uit') for v in ('weer uit', 'vouwt')))
    say(game, 'draag sjaal')
    game.save()
    say(game, f'{verb} sjaal uit')
    check(slot not in terminal.Game(f'b2-uit-{verb}').s['wear'])                                  # saved before the echo
    check('echo_state' not in str(game.s))
# modes and no content: the old line
echo.use_content({**fixture(), 'echo': {**fixture()['echo'], 'trek_uit': ['Je trekt {item} weer uit.'] * 3}})
game = new_game('b2-uit-uit', echo='uit')
game.s['foundation']['goods']['sjaal'] = 1
say(game, 'draag sjaal')
check(say(game, 'doe sjaal uit') == appearance.CONTENT.text('handle_print', value=SJAAL) + '\n')
echo.use_content({})
game = new_game('b2-uit-none')
game.s['foundation']['goods']['sjaal'] = 1
say(game, 'draag sjaal')
check(say(game, 'trek sjaal uit') == appearance.CONTENT.text('handle_print', value=SJAAL) + '\n')
with redirect_stdout(StringIO()):
    check(appearance.handle(game, 'trek aan de bel') is False and appearance.handle(game, 'trek sjaal') is True)
echo.use_content(fixture())

# --- eet ------------------------------------------------------------------------------------------------------------------------
game = new_game('b2-eet')
f, w = game.s['foundation'], game.s['wilderness']
f['goods']['brood'] = 1
w['hunger'] = 60
text = say(game, 'eet brood')
check(text == 'Je eet het brood op.\nJe hebt minder honger.\n', text)
check(f['goods']['brood'] == 0 and w['hunger'] == 25)
check(say(game, 'eet brood') != '' and 'Je eet het brood op' not in say(game, 'eet brood'))      # nothing to eat: no echo
f['goods']['brood'] = 1
w['hunger'] = 10
text = say(game, 'eet het brood')
check(text == 'Je eet het brood op.\nJe hebt geen honger meer.\n' and w['hunger'] == 0, text)       # at 0
f['goods']['appel'] = 1
w['hunger'] = 50
check(say(game, 'eet gekochte appel') == 'Je eet de appel op.\nJe hebt minder honger.\n')
f['goods']['appel'] = 1
check(say(game, 'eet appel uit tas').startswith('Je eet de appel op.') and w['hunger'] == 0)
# a kitchen dish
dish = next(iter(foundation.KITCHEN_MENU))
f['goods'][dish] = 1
w['hunger'] = 80
text = say(game, f'eet {dish}')
check(text.splitlines()[0].startswith('Je eet ') and text.splitlines()[-1] == 'Je hebt minder honger.', text)
check(say(game, f'eet {dish}').count('\n') == 1)                          # none left: the old refusal only
# the status falls back to `honger` when `verzadigd` is missing, and is printed in kort
data = fixture()
del data['status']['verzadigd']
echo.use_content(data)
f['goods']['brood'] = 1
w['hunger'] = 5
check(say(game, 'eet brood') == 'Je eet het brood op.\nJe hebt minder honger.\n')
echo.use_content(fixture())
game = new_game('b2-eet-kort', echo='kort')
game.s['foundation']['goods']['brood'] = 1
game.s['wilderness']['hunger'] = 60
check(say(game, 'eet brood') == 'Je eet het brood op.\nJe hebt minder honger.\n')
# uit: the old lines, no status line
game = new_game('b2-eet-uit', echo='uit')
game.s['foundation']['goods']['brood'] = 1
game.s['wilderness']['hunger'] = 60
text = say(game, 'eet brood')
check(text == foundation.CONTENT.text('run_print_10') + '\n', text)
# no status text: the echo only
data = fixture()
for key in ('honger', 'verzadigd'):
    del data['status'][key]
echo.use_content(data)
game = new_game('b2-eet-nostatus')
game.s['foundation']['goods']['brood'] = 1
game.s['wilderness']['hunger'] = 60
check(say(game, 'eet brood') == 'Je eet het brood op.\n')
# no usable variant: the old line
echo.use_content(fixture(echo={**fixture()['echo'], 'eet': ['Je eet {item_een} op.']}))
game = new_game('b2-eet-fallback')
game.s['foundation']['goods']['brood'] = 1
game.s['wilderness']['hunger'] = 60
check(say(game, 'eet brood') == 'Je eet een brood op.\nJe hebt minder honger.\n')    # brood is countable
echo.use_content(fixture())

# the picked apple (terminal.Game.action) and water
game = new_game('b2-wild')
game.s['room'] = 'wild_0_0'
w = game.s['wilderness']
w['apples'] = 1
w['hunger'] = 50
text = say(game, 'eet appel')
check(text == 'Je eet de appel op.\nJe hebt minder honger.\n' and w['apples'] == 0 and w['hunger'] == 25, text)
check(say(game, 'eet appel') == terminal.CONTENT.text('action_print_9') + '\n')            # nothing to eat: no echo
w['water'] = 1
w['thirst'] = 70
text = say(game, 'drink water')
check(text == 'Je drinkt het drinkwater uit je fles.\nJe hebt minder dorst.\n' and w['thirst'] == 30 and w['water'] == 0, text)
check(say(game, 'drink') == terminal.CONTENT.text('action_print_3') + '\n')                # no water: no echo
w['water'] = 1
w['thirst'] = 20
check(say(game, 'drink').splitlines()[-1] == 'Je hebt geen dorst meer.' and w['thirst'] == 0)
w['water'] = 1
w['thirst'] = 20
echo.use_content({})
check(say(game, 'drink') == terminal.CONTENT.text('action_print_4') + '\n')               # no content: old line, state still changes
check(w['thirst'] == 0 and w['water'] == 0)
w['apples'] = 1
check(say(game, 'eet appel') == terminal.CONTENT.text('action_print_10') + '\n')
echo.use_content(fixture())
game = new_game('b2-wild-uit', echo='uit')
game.s['room'] = 'wild_0_0'
game.s['wilderness'].update(water=1, thirst=50)
check(say(game, 'drink water') == terminal.CONTENT.text('action_print_4') + '\n')

# --- vul (item-only) -------------------------------------------------------------------------------------------------------------
game = new_game('b2-vul')
game.s['room'] = 'wild_3_1'                                                 # a bron
w = game.s['wilderness']
text = say(game, 'vul fles')
WATER = echo.item_record(game.s, 'water', foundation.SHOP)
VUL_WATER = {echo.fill(template, WATER) for template in fixture()['item']['water']['vul']}
check(None not in VUL_WATER and text.rstrip('\n') in VUL_WATER, text, VUL_WATER)              # CR1-2: exactly a fixture line
check(w['water'] == 1 and text.count('\n') == 1, text)
game.s['room'] = 'wild_0_0'                                                 # no source here: no echo
before = w['water']
check(say(game, 'vul fles') == terminal.CONTENT.text('action_print_12') + '\n' and w['water'] == before)
# an item that has no `vul` list prints the old line
data = fixture()
del data['item']['water']
echo.use_content(data)
game.s['room'] = 'wild_3_1'
check(say(game, 'vul fles') == terminal.CONTENT.text('action_print_11') + '\n')
# an item-only action has no generic list and never echoes another item
echo.use_content(fixture(echo={**fixture()['echo'], 'vul': ['Je vult {item}.'] * 3}))
with redirect_stdout(StringIO()) as out:
    check(echo.act(game, 'vul', item={'id': 'folder', 'nl': 'de folder'}) is False)
check(out.getvalue() == '')
echo.use_content(fixture())
# the lantern
game = new_game('b2-vul-lantaarn')
f = game.s['foundation']
check(say(game, 'vul lantaarn') == lighting.CONTENT.text('handle_print_11') + '\n')      # not carried: the refusal, exactly (CR1-2)
f['goods'].update({'lantaarn': 1})
check(say(game, 'vul lantaarn') == lighting.CONTENT.text('handle_print_15') + '\n')    # no oil
f['goods']['lampolie'] = 1
game.s['lighting']['oil_minutes'] = 10
check(say(game, 'vul lantaarn') == lighting.CONTENT.text('handle_print_14') + '\n')    # already full
game.s['lighting']['oil_minutes'] = 0
text = say(game, 'vul lantaarn')
check(text.count('\n') == 1 and 'lantaarn' in text and f['goods']['lampolie'] == 0 and game.s['lighting']['oil_minutes'] > 0, text)
f['goods']['lampolie'] = 1
game.s['lighting']['oil_minutes'] = 0
game.s['lighting']['source'] = 'lantaarn'
game.s['lighting']['until'] = lighting.clock_minutes(game.s['worldClock']) + 100
check(say(game, 'vul lantaarn') == lighting.CONTENT.text('handle_print_12') + '\n' and f['goods']['lampolie'] == 1)   # lit
# without a list: the old line
echo.use_content({})
game.s['lighting']['source'] = 'geen'
game.s['lighting']['until'] = 0
text = say(game, 'vul lantaarn')
check(text == lighting.CONTENT.text('handle_print_16') + '\n', text)
echo.use_content(fixture())

# --- review gaps CR1-1, CR1-3, CR1-4 -------------------------------------------------------------------------------------------------------------
# CR1-1: marches_council intercepts `vul` first at a station room: its own line, no B2 echo
from taalreiziger.story import marches_council   # noqa: E402
STATION = next(iter(marches_council.ALL_STATIONS))
game = new_game('b2-council')
game.s['room'] = STATION
game.s['wilderness']['water'] = 0
with patch.object(marches_council, 'stations', lambda save: marches_council.ALL_STATIONS):
    text = say(game, 'vul fles')
    check(text == marches_council.CONTENT.text('observe_print_3') + '\n' and game.s['wilderness']['water'] == 1, text)
    check(not any(line in text for line in fixture()['item']['water']['vul']), text)
    check(say(game, 'vul fles') == marches_council.CONTENT.text('observe_print_2') + '\n')           # full: its own refusal
with patch.object(marches_council, 'stations', lambda save: {}):
    game.s['wilderness']['water'] = 0
    check(say(game, 'vul fles') == marches_council.CONTENT.text('observe_print') + '\n' and game.s['wilderness']['water'] == 0)


# CR1-3: the echo comes after the state change and the save, in every B2 hook
def order(game, command, changed):
    """Run `command`; return the events and whether `changed(game)` already held when the echo was printed."""
    events, seen = [], {}
    real_save, real_act = game.save, echo.act

    def save(*args, **kwargs):
        events.append('save')
        return real_save(*args, **kwargs)

    def act(*args, **kwargs):
        events.append('act')
        seen['changed'] = changed(game)
        seen['saves'] = events.count('save')
        return real_act(*args, **kwargs)

    with patch.object(game, 'save', save), patch.object(echo, 'act', act):
        say(game, command)
    return events, seen


game = new_game('b2-order')
f, w = game.s['foundation'], game.s['wilderness']
game.s['room'] = 'wild_3_1'
f['goods'].update(brood=1, sjaal=1, lantaarn=1, lampolie=1)
w.update(hunger=60, thirst=70, water=1, apples=1)
cases = (('eet brood', lambda g: f['goods']['brood'] == 0 and w['hunger'] < 60),
         ('draag sjaal', lambda g: 'sjaal' in g.s['wear'].values()),
         ('drink water', lambda g: w['water'] == 0 and w['thirst'] < 70),
         ('eet appel', lambda g: w['apples'] == 0),
         ('vul fles', lambda g: w['water'] == 1),
         ('vul lantaarn', lambda g: f['goods']['lampolie'] == 0 and g.s['lighting']['oil_minutes'] > 0))
for command, changed in cases:
    if command == 'vul fles':
        w['water'] = 0
    events, seen = order(game, command, changed)
    check(events and events[-1] == 'act' and events.index('act') > events.index('save') and seen['changed'] and seen['saves'] >= 1,
          command, events, seen)
# an echo that raises must not lose the change: the state is already saved
f['goods']['brood'] = 1
w['hunger'] = 60
with patch.object(echo, 'act', side_effect=RuntimeError('echo failed')):
    try:
        say(game, 'eet brood')
    except RuntimeError:
        pass
check(f['goods']['brood'] == 0 and w['hunger'] < 60)

# CR1-4: an item-specific `eet` list wins over the generic list, for a kitchen dish
dish = next(iter(foundation.KITCHEN_MENU))
data = fixture()
data['item'][dish] = {'eet': ['Je lepelt {item} leeg.'] * 5}
echo.use_content(data)
game = new_game('b2-eet-dish')
game.s['foundation']['goods'][dish] = 1
game.s['wilderness']['hunger'] = 80
text = say(game, f'eet {dish}')
check(text.splitlines()[0] == echo.fill('Je lepelt {item} leeg.', echo.item_record(game.s, dish, foundation.SHOP)) and 'Je eet' not in text, text)
check(text.splitlines()[-1] == 'Je hebt minder honger.', text)
game.s['foundation']['goods']['brood'] = 1
check(say(game, 'eet brood').startswith('Je eet het brood op.'))           # another item keeps the generic list
echo.use_content(fixture())

# --- the money tail, driven by the table ---------------------------------------------------------------------------------------
game = new_game('b2-money')
say(game, 'oost'); say(game, 'oost')
NO_PRICE = ['Je koopt {item}.'] * 5
echo.use_content(fixture(echo={**fixture()['echo'], 'koop': NO_PRICE}, status={**fixture()['status'], 'over': 'Je hebt nog {left:cijfer}.'}, reaction={}))
text = say(game, 'koop brood')
lines = text.strip().splitlines()
check(lines[0] == 'Je koopt het brood.' and lines[1] == 'De prijs is 8 koperstukken.' and text.count('8 koperstukken') == 1 and 'terug' in lines[2]
      and lines[3].startswith('Je hebt nog') and len(lines) == 4, text)                   # price, change, then what is left
echo.use_content(fixture(echo={**fixture()['echo'], 'verkoop': ['Je verkoopt {item}.'] * 3}, status={**fixture()['status'], 'over': 'Je hebt nog {left:cijfer}.'}, reaction={}))
check(say(game, 'verkoop brood').splitlines()[:2] == ['Je verkoopt het brood.', 'Je ontvangt 3 koperstukken.'])
game.s['foundation']['purse'] = purse.from_legacy(100)
# an echo that names the price drops the price line; a status key follows the table, not the hook
echo.use_content(fixture(echo={**fixture()['echo'], 'koop': ['Je betaalt {price} voor {item}.'] }, reaction={}))
text = say(game, 'koop brood')
check(text.startswith('Je betaalt 8 koperstukken voor het brood.') and text.count('8 koperstukken') == 1, text)
with patch.dict(echo.ACTIONS, {'koop': echo.Action(5, money='ontvangen')}):       # the table, not the hook, picks the line
    echo.use_content(fixture(echo={**fixture()['echo'], 'koop': NO_PRICE}, reaction={}))
    check('Je ontvangt 8 koperstukken.' in say(game, 'koop brood'))
echo.use_content(fixture())

# --- the validator ----------------------------------------------------------------------------------------------------------------
from tools.validate_content import validate_echo_content   # noqa: E402


def validate(data):
    errors, reports = [], []
    catalog = {key: {} for key in ('water', 'lampolie', 'groentesoep', 'gerstpap', 'lantaarn')}
    validate_echo_content(data, catalog, errors, reports)
    return errors, reports


errors, reports = validate(valid_fixture())
check(not errors, errors)
errors, _ = validate(valid_fixture(echo={**valid_fixture()['echo'], 'vul': ['Je vult {item}.'] * 3}))
check(any('echo.vul' in e and 'item-only' in e for e in errors), errors)
data = valid_fixture()
data['item']['folder'] = {'vul': ['Je vult {item}.'] * 3}
errors, _ = validate(data)
check(any('item.folder' in e or 'no such item' in e for e in errors), errors)
data = valid_fixture()
data['item']['groentesoep'] = {'vul': ['Je vult {item}.'] * 3}
errors, _ = validate(data)
check(any('item.groentesoep.vul' in e and 'item-only' in e for e in errors), errors)
data = valid_fixture()
data['item']['water']['vul'] = ['Je vult je fles met {item}.'] * 2        # below the minimum of 3
errors, _ = validate(data)
check(any('item.water.vul' in e and 'at least 3' in e for e in errors), errors)
data = valid_fixture()
data['item']['water']['vul'] = ['Je vult {item_een}.', 'Je vult {item_een} bij.', 'Je vult {item_deze}.']    # no safe variant
errors, _ = validate(data)
check(any('item.water.vul' in e and 'no safe variant' in e for e in errors), errors)
data = valid_fixture()
del data['item']['water']
_, reports = validate(data)
check(any('item.water.vul: missing' in r for r in reports), reports)
data = valid_fixture()
data['echo']['eet'] = ['Je eet {item} op.'] * 4                           # eet needs 5
errors, _ = validate(data)
check(any('echo.eet' in e and 'at least 5' in e for e in errors), errors)
data = valid_fixture()
data['echo']['draag'] = ['Je trekt {item} aan.'] * 2
errors, _ = validate(data)
check(any('echo.draag' in e and 'at least 3' in e for e in errors), errors)
data = valid_fixture()
data['echo']['trek_uit'] = ['Je trekt {item} uit.'] * 2
errors, _ = validate(data)
check(any('echo.trek_uit' in e and 'at least 3' in e for e in errors), errors)
data = valid_fixture()
data['echo']['trek_uit'] = ['Je trekt {item} uit.', 'Je doet {item} uit.', 'Je trekt {item_count} uit.']
errors, _ = validate(data)
check(any('echo.trek_uit' in e and 'item_count' in e for e in errors), errors)
data = valid_fixture()
data['echo']['drink'] = ['Je drinkt {item}.', 'Je drinkt {item} {price}.', 'Je drinkt {item_een}.']      # {price}: no money column
errors, _ = validate(data)
check(any('echo.drink' in e and 'price' in e for e in errors), errors)
data = valid_fixture()
data['status']['honger'] = 'Je hebt {price} honger.'
errors, _ = validate(data)
check(any('status.honger' in e for e in errors), errors)
data = valid_fixture()
data['status']['rubbish'] = 'x.'
errors, _ = validate(data)
check(any('status.rubbish' in e and 'unknown status key' in e for e in errors), errors)
data = valid_fixture()
data['status']['gelest'] = 'Je hebt geen dorst meer'
errors, _ = validate(data)
check(any('status.gelest' in e and 'period' in e for e in errors), errors)
# explicit forms in the money statuses: an error (STATUS_FORMS_ARE_ERRORS), reported only while the flag is off
import tools.validate_content as vc   # noqa: E402
check(vc.STATUS_FORMS_ARE_ERRORS is True)
errors, _ = validate(valid_fixture())
check(not any('explicit form' in e for e in errors), errors)
data = valid_fixture()
data['status'].update(betaald='De prijs is {price}.', ontvangen='Je ontvangt {price}.')
errors, reports = validate(data)
check(any('status.betaald' in e and 'explicit form' in e for e in errors), errors)
with patch.object(vc, 'STATUS_FORMS_ARE_ERRORS', False):
    errors, reports = validate(data)
    check(any('status.betaald' in r and 'explicit form' in r for r in reports) and not any('explicit form' in e for e in errors), reports)
# the status keys come from the table
check(set(vc.STATUS_KEYS) == {'betaald', 'ontvangen'} and set(vc.NEED_STATUS) == {'honger', 'verzadigd', 'dorst', 'gelest'})
echo.use_content(fixture())

print(f'test_echo_b2: {CHECKS} checks passed')
