"""Narrated echo, phase 2 batch B4 (docs/design/02-narrated-echo.md, 10.1): doors (`open`, `ontgrendel`) and the stable
(`paard koop`, `paard verkoop`, `paard voer`), with the money tail of the action table and the exclusive horse.

The Dutch used here is test fixture text, not game content: the echo texts, the remainders and the item data of the two
doors and of `owned_horse` are the writer's. Every game test patches fixture content in; "no content" runs without it.
"""
from contextlib import contextmanager, redirect_stdout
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
from taalreiziger.engine import doors, echo, money as money_format, purse
from taalreiziger.quests import owned_mount as stable
from taalreiziger.records import objects
from tools import validate_content as vc

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
SAVES = Path(TEMP.name)
patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups').start()
echo.seed(4)

HORSE = {'nl': 'het paard', 'number': 'sg', 'countable': True, 'pronoun': 'het'}
DOOR = {'nl': 'de zijdeur', 'kind': 'door', 'number': 'sg', 'countable': True, 'pronoun': 'ze'}
INNER = {'nl': 'de binnendeur', 'kind': 'door', 'number': 'sg', 'countable': True, 'pronoun': 'ze'}
OPEN = ['Je doet {item} open.', 'Met een zucht open je {item}.', 'Je maakt {item} open.']
UNLOCK = ['Je draait de sleutel om in {item}.', 'Je doet {item} van het slot.', 'De sleutel past in {item}.']
KOOP = ['Je koopt {item} van {person}.', 'Voor {price} is {item} van jou.', 'Je schudt {person} de hand over {item}.']
VERKOOP = ['Je verkoopt {item} aan {person}.', 'Voor {price} geef je {item} af.', 'Je laat {item} achter in de stal.']
VOER = ['Je geeft {item} voer.', 'Je voert {item} voor {price}.', 'Je schept voer voor {item}.']
VOUCHER = ['Je geeft {item} voer.', 'Je schept voer voor {item}.', 'Je voert {item}.']
HORSE_STATUS = {'betaald': 'Je betaalt {price:cijfer}.', 'ontvangen': 'Je ontvangt {price:cijfer}.',
                'over': 'Je houdt {left:cijfer} over.', 'leeg': 'Je hebt niets meer.'}
REMAINDERS = {'doors': {'handle_print_3_echo': 'De deur is nog dicht. Typ {value}.'},
              'mount': {'handle_print_5_echo': 'Het paard staat in {value}.', 'handle_print_17_echo': 'De voerbon is gebruikt.'}}


def content(**changes):
    data = copy.deepcopy(BASE)
    data['echo'].update({'open': OPEN, 'ontgrendel': UNLOCK})
    data['item'] = {**data.get('item', {}), 'owned_horse': {'koop': KOOP, 'verkoop': VERKOOP, 'voer': VOER}}
    data['status'] = {**data['status'], **HORSE_STATUS}
    data.update(changes)
    return data


@contextmanager
def world(data=None, horse=True, doors_data=True, **settings):
    """Fixture echo content, item data for the horse and the doors, and the remainder texts."""
    echo.use_content(content() if data is None else data)
    items = {'owned_horse': HORSE} if horse else {}
    original = objects.catalogs()['fixtures']
    fixtures = {key: {**original[key], **value} for key, value in
                (('community_side_door', DOOR), ('community_interior_door', INNER))} if doors_data else {}
    with patch.dict(objects.catalogs()['items'], items), patch.dict(original, fixtures), \
            patch.dict(doors.CONTENT.record['texts'], REMAINDERS['doors']), \
            patch.dict(stable.CONTENT.record['texts'], REMAINDERS['mount']):
        if not horse:
            objects.catalogs()['items'].pop('owned_horse', None)      # the real item record is in the data now: restored on exit
        try:
            yield
        finally:
            echo.use_content(None)


def new_game(slot, room, **settings):
    save = terminal.fresh()
    save['room'] = room
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def state(game):
    return copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})


STABLE = 'fd_wd_hire_stable'
SIDE_ROOM, INNER_ROOM = 'r0_1_3', 'r0_1_0'


def door_game(slot, room=SIDE_ROOM, key=True, **settings):
    game = new_game(slot, room, **settings)
    if key:
        objects.grant_items(game.s, 'community_key:door')
    game.save()
    return game


# --- the action table -------------------------------------------------------------------------------------------------------------
check(echo.ACTIONS['open'].minimum == 3 and echo.ACTIONS['ontgrendel'].minimum == 3 and not echo.ACTIONS['open'].person)
check(echo.ACTIONS['voer'].money == 'betaald' and echo.ACTIONS['voer'].items == ('owned_horse',))
check(echo.ACTIONS['koop'].exclusive == ('owned_horse',) and echo.ACTIONS['verkoop'].exclusive == ('owned_horse',))
check('hire' not in echo.ACTIONS and 'huur' not in echo.ACTIONS)                   # a hired horse is a `reis` journey: no echo
check(echo.SOMETIMES_FREE == {'voer'})

# --- doors: ontgrendel ------------------------------------------------------------------------------------------------------------
with world():
    game = door_game('b4-unlock')
    text = say(game, 'ontgrendel zijdeur')
    lines = text.splitlines()
    check(len(lines) == 2 and lines[0] in {t.replace('{item}', 'de zijdeur') for t in UNLOCK}, text)
    check(lines[1] == 'De deur is nog dicht. Typ ' + doors.named_entrance('open zijdeur') + '.', lines)
    check('zijdeur' in game.s['foundation']['unlocked_doors'] and 'zijdeur' not in game.s['foundation'].get('opened_doors', ()))
    check('Je doet de zijdeur van het slot' not in text)
    # reload: nothing new is printed, the door stays unlocked and closed
    game = terminal.Game('b4-unlock')
    check('zijdeur' in game.s['foundation']['unlocked_doors'])
    again = say(game, 'ontgrendel zijdeur')
    check('Fixture' not in again and not any(l in again for l in UNLOCK), again)
    # refusals: no echo
    for slot, kwargs, command in (('b4-nokey', {'key': False}, 'ontgrendel zijdeur'), ('b4-wrong', {}, 'ontgrendel ladder'),
                                  ('b4-inner', {'room': INNER_ROOM}, 'ontgrendel binnendeur')):
        game = door_game(slot, **kwargs)
        before = state(game)
        text = say(game, command)
        check(state(game) == before, command)
        check(not any(t.replace('{item}', 'de zijdeur') in text for t in UNLOCK), command, text)

# --- doors: open ------------------------------------------------------------------------------------------------------------------
with world():
    game = door_game('b4-open')
    say(game, 'ontgrendel zijdeur')
    text = say(game, 'open zijdeur')
    check(text.strip() in {t.replace('{item}', 'de zijdeur') for t in OPEN}, text)
    check('zijdeur' in game.s['foundation']['opened_doors'])
    # already open: the old line, no echo
    again = say(game, 'open zijdeur')
    check(again == doors.CONTENT.text('handle_print_2', name='zijdeur') + '\n', again)
    # locked and no key: the move hint, no echo; wrong target: no echo
    locked = door_game('b4-locked', key=False)
    before = state(locked)
    text = say(locked, 'open zijdeur')
    check(not any(t.replace('{item}', 'de zijdeur') in text for t in OPEN) and state(locked) == before, text)
    text = say(locked, 'open ladder')
    check(text == doors.CONTENT.text('handle_print', message=doors.CONTENT.text('handle_message')) + '\n', text)
    check(state(locked) == before)
    # the inner door has no key: `open` opens it, echoed with its own name
    inner = door_game('b4-inner-open', room=INNER_ROOM, key=False)
    text = say(inner, 'open binnendeur')
    check(text.strip() in {t.replace('{item}', 'de binnendeur') for t in OPEN}, text)
    check('binnendeur' in inner.s['foundation']['opened_doors'])
    # reload: no echo state in the save
    inner = terminal.Game('b4-inner-open')
    check('binnendeur' in inner.s['foundation']['opened_doors'] and 'echo' not in str(inner.s.keys()).lower().replace('magic', ''))

# --- doors: modes, fallback ----------------------------------------------------------------------------------------------------------
with world():
    game = door_game('b4-kort', echo='kort')
    check(say(game, 'ontgrendel zijdeur').splitlines()[0] in {t.replace('{item}', 'de zijdeur') for t in UNLOCK})
    game = door_game('b4-uit', echo='uit')
    check(say(game, 'ontgrendel zijdeur') == doors.CONTENT.text('handle_print_3', name='zijdeur', value=doors.named_entrance('open zijdeur')) + '\n')
    check(say(game, 'open zijdeur') == doors.CONTENT.text('handle_print_4', name='zijdeur') + '\n')
OLD_UNLOCK = doors.CONTENT.text('handle_print_3', name='zijdeur', value=doors.named_entrance('open zijdeur')) + '\n'
OLD_OPEN = doors.CONTENT.text('handle_print_4', name='zijdeur') + '\n'
# no door data: {item} still comes from the fixture's name, so the echo prints, with the remainder; no content: the old lines
with world(doors_data=False):
    game = door_game('b4-fallback-no-door-data')
    lines = say(game, 'ontgrendel zijdeur').splitlines()
    check(len(lines) == 2 and lines[0] in {t.replace('{item}', 'de zijdeur') for t in UNLOCK}, lines)
    check(lines[1] == REMAINDERS['doors']['handle_print_3_echo'].format(value=doors.named_entrance('open zijdeur')), lines)
    check('zijdeur' in game.s['foundation']['unlocked_doors'])
    check(say(game, 'open zijdeur').strip() in {t.replace('{item}', 'de zijdeur') for t in OPEN})
    check('zijdeur' in game.s['foundation']['opened_doors'])
with world(data={}):
    game = door_game('b4-fallback-no-content')
    check(say(game, 'ontgrendel zijdeur') == OLD_UNLOCK)
    check('zijdeur' in game.s['foundation']['unlocked_doors'])
    check(say(game, 'open zijdeur') == OLD_OPEN)
    check('zijdeur' in game.s['foundation']['opened_doors'])
# the echo is not part of the state: the same state with and without content
with world():
    game = door_game('b4-state-a')
    say(game, 'ontgrendel zijdeur'); say(game, 'open zijdeur')
    with_echo = state(game)
with world(data={}):
    game = door_game('b4-state-a')
    say(game, 'ontgrendel zijdeur'); say(game, 'open zijdeur')
    check(state(game) == with_echo)

# --- the stable: koop ----------------------------------------------------------------------------------------------------------------
BUY = format(stable.BUY_PRICE_MONEY, 'cijfer')
SELL = format(stable.SALE_PRICE_MONEY, 'cijfer')
FEED = format(stable.FEED_PRICE_MONEY, 'cijfer')


def stable_game(slot, coins=None, **settings):
    game = new_game(slot, STABLE, **settings)
    if coins is not None:
        game.s['foundation']['purse'] = purse.from_legacy(coins)
    game.save()
    return game


def stable_lines(text):
    return text.splitlines()


with world():
    game = stable_game('b4-buy', 300)
    text = say(game, 'paard koop')
    lines = stable_lines(text)
    liesbeth = {'Je koopt het paard van Liesbeth.', f'Voor {BUY} is het paard van jou.', 'Je schudt Liesbeth de hand over het paard.'}
    check(lines[0] in liesbeth, text)
    check(lines[-1].startswith('Het paard staat in ') and 'Je koopt een paard voor' not in text, text)      # the remainder, last
    price_lines = [l for l in lines if l == f'Je betaalt {BUY}.']
    check(len(price_lines) == (0 if 'Voor' in lines[0] else 1), text)
    check(any(l.startswith('Je houdt ') for l in lines), text)
    f = game.s['foundation']
    check(f['owned_horse']['stable'] == STABLE and purse.purse_value(f) == 300 - stable.BUY_PRICE)
    # reload: nothing printed again, the horse is there
    game = terminal.Game('b4-buy')
    check(game.s['foundation']['owned_horse']['stable'] == STABLE)
    # refusals: horse owned, no money: the old lines, no echo
    text = say(game, 'paard koop')
    check(text == stable.CONTENT.text('handle_print_14') + '\n', text)
    poor = stable_game('b4-poor', 10)
    before = state(poor)
    text = say(poor, 'paard koop')
    check(text == stable.CONTENT.text('handle_print_4', BUY_PRICE=stable.BUY_PRICE) + '\n' and state(poor) == before, text)
    # not in a stable: no echo
    away = new_game('b4-away', 'fd_wd_gate')
    text = say(away, 'paard koop')
    check(text == stable.CONTENT.text('handle_print_10') + '\n', text)

# change after a purchase: a purse with one gold coin, the change line once
with world():
    game = stable_game('b4-change')
    game.s['foundation']['purse'] = {'goud': 2, 'zilver': 0, 'koper': 0}
    game.save()
    check(purse.purse_value(game.s['foundation']) >= stable.BUY_PRICE)
    text = say(game, 'paard koop')
    f = game.s['foundation']
    check(text.count('terug') == 1, text)                               # the change line, once
    check(any(l.startswith('Je houdt ') or l == HORSE_STATUS['leeg'] for l in stable_lines(text)), text)
    check(purse.purse_value(f) == 2 * purse.rate('goud') - stable.BUY_PRICE, purse.purse_value(f))

# the old path (`uit`): the old line and the change line once
with world():
    game = stable_game('b4-change-uit', echo='uit')
    game.s['foundation']['purse'] = {'goud': 2, 'zilver': 0, 'koper': 0}
    game.save()
    text = say(game, 'paard koop')
    check(text.count('terug') == 1 and text.startswith('Je koopt een paard voor'), text)
    check('Je betaalt' not in text and 'Je houdt' not in text, text)
    check(game.s['foundation']['owned_horse']['stable'] == STABLE)

# kort: the echo and the money tail, no reaction
with world():
    game = stable_game('b4-kort', 300, echo='kort')
    text = say(game, 'paard koop')
    check(stable_lines(text)[0].replace(BUY, '{p}') in {l.replace(BUY, '{p}') for l in (
        'Je koopt het paard van Liesbeth.', f'Voor {BUY} is het paard van jou.', 'Je schudt Liesbeth de hand over het paard.')}, text)

# --- the horse is exclusive: generic koop lines never reach it --------------------------------------------------------------------------
GENERIC_KOOP = BASE['echo']['koop']
with world(horse=True):
    for seed in range(8):
        echo.seed(seed)
        game = stable_game(f'b4-excl-{seed}', 300)
        text = say(game, 'paard koop')
        check(text.splitlines()[0] in {'Je koopt het paard van Liesbeth.', f'Voor {BUY} is het paard van jou.', 'Je schudt Liesbeth de hand over het paard.'}, text)
with world(data=content(item={'owned_horse': {}})):       # no own list: the generic list is never used for the horse
    game = stable_game('b4-excl-none', 300)
    text = say(game, 'paard koop')
    check(text.startswith('Je koopt een paard voor') and 'meeneemt' not in text, text)
    check(echo.echo_pools('koop', 'owned_horse') == [])
    check([key for key, _ in echo.echo_pools('koop', 'brood')] == ['echo.koop'])             # other items are unchanged
with world(data=content(item={'owned_horse': {'koop': KOOP}}, item_group={'x': {'items': ['owned_horse'], 'koop': ['Groep {item}.']}})):
    check([key for key, _ in echo.echo_pools('koop', 'owned_horse')] == ['item.owned_horse.koop'])   # not even a group
# without data for the horse: no echo, the old line
with world(horse=False):
    game = stable_game('b4-nohorse', 300)
    text = say(game, 'paard koop')
    check(text.startswith('Je koopt een paard voor') and not any(l in text for l in ('Je betaalt', 'Je houdt')), text)

# --- verkoop ---------------------------------------------------------------------------------------------------------------------------
with world():
    game = stable_game('b4-sell', 300)
    say(game, 'paard koop')
    coins = purse.purse_value(game.s['foundation'])
    text = say(game, 'paard verkoop')
    lines = stable_lines(text)
    check(lines[0] in {'Je verkoopt het paard aan Liesbeth.', f'Voor {SELL} geef je het paard af.', 'Je laat het paard achter in de stal.'}, text)
    check('owned_horse' not in game.s['foundation'] and purse.purse_value(game.s['foundation']) == coins + stable.SALE_PRICE)
    check(any(l.startswith('Je houdt ') for l in lines) and 'De stalhouder koopt' not in text, text)
    check(sum(1 for l in lines if l == f'Je ontvangt {SELL}.') == (0 if 'Voor' in lines[0] else 1), text)
    # no horse: the route list as before, no echo
    text = say(game, 'paard verkoop')
    check(text == stable.CONTENT.text('show_routes_print_6') + '\n', text)
with world():
    game = stable_game('b4-sell-uit', 300, echo='uit')
    say(game, 'paard koop')
    check(say(game, 'paard verkoop') == stable.CONTENT.text('handle_print_2', SALE_PRICE=stable.SALE_PRICE) + '\n')

# --- voer ------------------------------------------------------------------------------------------------------------------------------
with world():
    game = stable_game('b4-feed', 300)
    say(game, 'paard koop')
    coins = purse.purse_value(game.s['foundation'])
    text = say(game, 'paard voer')
    lines = stable_lines(text)
    check(lines[0] in {'Je geeft het paard voer.', f'Je voert het paard voor {FEED}.', 'Je schept voer voor het paard.'}, text)
    check(sum(1 for l in lines if l == f'Je betaalt {FEED}.') == (0 if 'voor' in lines[0] and FEED in lines[0] else 1), text)
    check(game.s['foundation']['owned_horse']['fed'] is True and purse.purse_value(game.s['foundation']) == coins - stable.FEED_PRICE)
    check('Je paard krijgt voer voor' not in text, text)
    # fed already: the old line, no echo
    before = state(game)
    check(say(game, 'paard voer') == stable.CONTENT.text('handle_print_15') + '\n' and state(game) == before)
    # reload keeps it
    check(terminal.Game('b4-feed').s['foundation']['owned_horse']['fed'] is True)
    # not enough money: the old line
    poor = stable_game('b4-feed-poor', 300)
    say(poor, 'paard koop')
    poor.s['foundation']['purse'] = purse.from_legacy(stable.FEED_PRICE - 1)
    poor.save()
    before = state(poor)
    text = say(poor, 'paard voer')
    check(text == stable.CONTENT.text('handle_print_7', FEED_PRICE=stable.FEED_PRICE_MONEY) + '\n' and state(poor) == before, text)
    # the horse stands elsewhere / there is no horse: the routes text, no echo
    nowhere = stable_game('b4-feed-none', 300)
    text = say(nowhere, 'paard voer')
    check(text == stable.CONTENT.text('show_routes_print_6') + '\n', text)

# change after feeding: a gold coin, the line once
with world():
    game = stable_game('b4-feed-change', 300)
    say(game, 'paard koop')
    game.s['foundation']['purse'] = {'goud': 1, 'zilver': 0, 'koper': 0}
    game.save()
    text = say(game, 'paard voer')
    check(text.count('terug') == 1, text)
with world():
    game = stable_game('b4-feed-uit', 300, echo='uit')
    say(game, 'paard koop')
    game.s['foundation']['purse'] = {'goud': 1, 'zilver': 0, 'koper': 0}
    game.save()
    text = say(game, 'paard voer')
    check(text.count('terug') == 1 and text.startswith('Je paard krijgt voer voor'), text)

# the voucher: echo (a variant without {price}) plus the remainder, no price line, no money moves
with world(data=content(item={'owned_horse': {'koop': KOOP, 'verkoop': VERKOOP, 'voer': VOUCHER}})):
    game = stable_game('b4-voucher', 300)
    say(game, 'paard koop')
    game.s['foundation'][stable.VOUCHER_QUEST] = {'complete': True}
    game.save()
    coins = purse.purse_value(game.s['foundation'])
    text = say(game, 'paard voer')
    lines = stable_lines(text)
    check(len(lines) == 2 and lines[0] in {'Je geeft het paard voer.', 'Je schept voer voor het paard.', 'Je voert het paard.'}, text)
    check(lines[1] == REMAINDERS['mount']['handle_print_17_echo'], text)
    check(purse.purse_value(game.s['foundation']) == coins and game.s['foundation'][stable.VOUCHER_QUEST]['feed_voucher_used'])
    check('Je betaalt' not in text and 'Je houdt' not in text and 'betaal' not in text, text)
# the voucher with variants that all name a price: the echo cannot be filled, the old line is printed
with world():
    game = stable_game('b4-voucher-price', 300)
    say(game, 'paard koop')
    game.s['foundation'][stable.VOUCHER_QUEST] = {'complete': True}
    game.save()
    echo.use_content(content(item={'owned_horse': {'voer': ['Je voert het paard voor {price}.'] * 3}}))
    text = say(game, 'paard voer')
    check(text == stable.CONTENT.text('handle_print_17') + '\n' and game.s['foundation']['owned_horse']['fed'], text)
# --- no content at all: the three old lines, the same state ----------------------------------------------------------------------------
with world(data={}):
    game = stable_game('b4-none', 300)
    text = say(game, 'paard koop')
    check(text.startswith('Je koopt een paard voor'), text)
    check(say(game, 'paard voer').startswith('Je paard krijgt voer voor'))
    check(say(game, 'paard verkoop').startswith('De stalhouder koopt je paard'))
    check('owned_horse' not in game.s['foundation'])

# hire and journeys: no echo
with world():
    game = stable_game('b4-reis', 300)
    say(game, 'paard koop')
    text = say(game, 'paard reis leilon')
    check(not any(t in text for t in ('Je voert', 'Je geeft het paard', 'Je koopt het paard')) and 'voer nodig' in text, text)

# --- the person: the stable resident, `known=` from the record ----------------------------------------------------------------------------
with world():
    seen = []
    real = echo.act

    def spy(game, action, **kwargs):
        seen.append((action, kwargs.get('person', {}).get('npc'), kwargs.get('known'), kwargs.get('event'), kwargs.get('status')))
        return real(game, action, **kwargs)

    with patch.object(echo, 'act', spy):
        game = stable_game('b4-person', 300)
        say(game, 'paard koop'); say(game, 'paard voer'); say(game, 'paard verkoop')
    check(seen[0] == ('koop', 'Liesbeth', False, 'verkoopt', None), seen)
    check(seen[1][:2] == ('voer', 'Liesbeth') and seen[1][3] is None, seen)                   # no reaction at the feeding
    check(seen[2] == ('verkoop', 'Liesbeth', False, 'koopt_in', None), seen)

# --- the validator -------------------------------------------------------------------------------------------------------------------
CATALOG = {key: {} for key in ('water', 'lampolie', 'owned_horse', 'community_side_door', 'community_interior_door', 'brood')}


def validate(data):
    errors, reports = [], []
    vc.validate_echo_content(data, CATALOG, errors, reports)
    return errors, reports


def valid(**changes):
    data = content(**changes)
    data['echo']['koop'] = ['Je koopt {item}.', 'Voor {price} neem je {item} mee.', 'Je koopt {item_een} en stopt {it} weg.',
                            'Je krijgt {item_deze} mee.', 'Je rekent {item} af.']
    data['item'] = {'owned_horse': {'koop': KOOP, 'verkoop': VERKOOP, 'voer': VOER},
                    'water': {'vul': ['Je vult je fles met {item}.', 'Het {item_bare} stroomt in je fles.', 'Je vult je fles bij.']},
                    'lampolie': {'vul': ['Je giet {item_een} in je lantaarn.', 'Je vult je lantaarn met {item}.', 'De lantaarn krijgt {item_een}.']}}
    data['echo'].update({'draag': ['Je trekt {item} aan.', 'Je doet {item} aan.', 'Je zet {item} op.'],
                         'eet': ['Je eet {item} op.', 'Je eet {item} langzaam op.', 'Je neemt een hap van {item}.', 'Je pakt {item}.', 'Je kauwt op {item}.'],
                         'drink': ['Je drinkt {item}.', 'Je drinkt {item} uit je fles.', 'Voorzichtig drink je {item}.'],
                         'trek_uit': ['Je trekt {item} uit.', 'Je doet {item} uit.', 'Je zet {item} af.']})
    data['status'].update({'honger': 'Je hebt minder honger.', 'verzadigd': 'Je hebt geen honger meer.',
                           'dorst': 'Je hebt minder dorst.', 'gelest': 'Je hebt geen dorst meer.'})
    return data


errors, reports = validate(valid())
check(not errors, errors)
# the doors need >= 3 variants, one sentence with a period, known fields
errors, _ = validate({**valid(), 'echo': {**valid()['echo'], 'open': ['Je doet {item} open.'] * 2}})
check(any('echo.open' in e and 'at least 3' in e for e in errors), errors)
errors, _ = validate({**valid(), 'echo': {**valid()['echo'], 'ontgrendel': ['Je doet {item} van het slot', 'Je doet {item} open. Klaar.', 'Je opent {onbekend}.']}})
check(sum('echo.ontgrendel' in e for e in errors) >= 3, errors)
# the horse: >= 3 variants and a safe variant for each action, also when a generic list exists
for action in ('koop', 'verkoop', 'voer'):
    data = valid()
    data['item']['owned_horse'][action] = ['Je neemt {item_een} mee.', 'Je geeft {item_een} af.']
    errors, _ = validate(data)
    check(any(f'item.owned_horse.{action}' in e and 'at least' in e for e in errors), action, errors)
    check(any(f'item.owned_horse.{action}' in e and 'no safe variant' in e for e in errors), action, errors)
errors, _ = validate({**valid(), 'item': {**valid()['item'], 'owned_horse': {**valid()['item']['owned_horse'], 'koop': KOOP * 1}}})
check(not errors, errors)
# a non-exclusive item's own list keeps its free minimum
data = valid()
data['item']['brood'] = {'koop': ['Je koopt {item}.']}
errors, _ = validate(data)
check(not errors, errors)
# voer is item-only: no generic list; every variant naming {price} fails the voucher rule
data = valid()
data['echo']['voer'] = ['Je voert {item}.'] * 3
errors, _ = validate(data)
check(any('echo.voer' in e and 'item-only' in e for e in errors), errors)
data = valid()
data['item']['owned_horse']['voer'] = ['Je voert {item} voor {price}.', 'Voor {price} voer je {item}.', 'Je betaalt {price} voor het voer van {item}.']
errors, _ = validate(data)
check(any('no variant without {price}' in e for e in errors), errors)
check(not any('no variant without {price}' in e for e in validate(valid())[0]))
# the item list for another action is refused for voer (only the horse)
data = valid()
data['item']['brood'] = {'voer': ['Je voert {item}.'] * 3}
errors, _ = validate(data)
check(any('item.brood.voer' in e and 'item-only' in e for e in errors), errors)
# the status line is required once the horse's own koop list exists and status.betaald is missing
data = valid()
del data['status']['betaald']
errors, _ = validate(data)
check(any('status.betaald' in e and 'missing' in e for e in errors), errors)
data = valid()
del data['status']['betaald']
data['item'] = {key: value for key, value in data['item'].items() if key != 'owned_horse'}
data['echo'].pop('koop')
errors, _ = validate(data)
check(not any('status.betaald' in e for e in errors), errors)
# missing lists of the horse are reported, not errors (the old lines are the fallback)
data = valid()
del data['item']['owned_horse']
errors, reports = validate(data)
check(not errors and all(any(f'item.owned_horse.{a}: missing' in r for r in reports) for a in ('koop', 'verkoop', 'voer')), errors, reports)
# the door fixtures and owned_horse are in the item catalogue the checks read
files = dict(vc.echo_item_files(ROOT / 'resources/data'))
check('interactive.json' in files and set(files['interactive.json']) == {'community_interior_door', 'community_side_door'})
check('equipment.json' in files)
with TemporaryDirectory() as tmp:
    data = Path(tmp) / vc.DATA_REL
    (data / 'items').mkdir(parents=True)
    (data / 'fixtures').mkdir()
    (data / 'fixtures/interactive.json').write_text('{"d": {"nl": "zijdeur", "kind": "door"}, "s": {"nl": "wegwijzer", "kind": "sign"}}')
    (data / 'items/equipment.json').write_text('{}')
    check(set(dict(vc.echo_item_files(data))['interactive.json']) == {'d'})        # only doors; a sign is no echo item
    errors, reports = [], []
    vc.validate_echo_data(Path(tmp), set(), errors, reports, True)
    check(any('interactive.json:d' in e and 'article' in e for e in errors), errors)     # a door name needs its lower-case article
    check(any('interactive.json' in r and 'open/ontgrendel' in r for r in reports), reports)
# the real data and content validate
errors, reports = vc.validate_echo(ROOT)
check(not errors, errors)
check(any('owned_horse' in r for r in reports) or 'owned_horse' in objects.catalogs()['items'])

print(f'test_echo_b4: {CHECKS} checks passed')
