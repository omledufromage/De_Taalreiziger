"""Follow-up batch (taalcoach TAAL1-1..3, code review CR1-2): the coin word in the singular for 1, `status.leeg` for a
balance of 0, the receiver named in `give_parcel_delivered`, the `did_you_mean` question for the end of a compound,
and bare `onderzoek`. Texts are read through the content, so the test does not depend on the writer's Dutch."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # noqa: E402,E702
from taalreiziger import terminal  # noqa: E402
from taalreiziger.engine import foundation, natural_commands as natural  # noqa: E402

PLURAL = foundation.coin_label(5)
ONE = foundation.coin_label(1)


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(command), command
    return out.getvalue()


def new_game(slot, room, **settings):
    save = terminal.fresh()
    save['room'] = room
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


# TAAL1-1: the singular for 1, the plural for everything else (0 and 2 included).
assert ONE.startswith('1 ') and ONE != foundation.coin_label(1).replace('stuk', 'stukken') and ONE.endswith('stuk'), ONE
assert foundation.coin_label(0) == '0 koperstukken'
assert foundation.coin_label(2) == '2 koperstukken' and foundation.coin_label(2).endswith('stukken')
assert foundation.coin_label(101).startswith('101 ') and foundation.coin_label(101).endswith('stukken')

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    MARKET = 'fd_wd_market'
    price = foundation.SHOP['brood']['price']
    # a purchase that leaves 1 coin, 0 coins; a sale of an item with a buyback of 1
    for coins, expected in ((price + 1, foundation.coin_label(1)), (price + 2, foundation.coin_label(2))):
        game = new_game('koop', MARKET, echo='volledig')
        game.s['foundation']['purse'] = purse.from_legacy(coins)
        echo.seed(1)
        text = run(game, 'koop brood').strip().splitlines()
        assert text[-1] == f'Je hebt nog {expected}.', text
        assert ' 1 koperstukken' not in ' '.join(text)
    buyback = foundation.SHOP['appel']['buyback']
    assert buyback == 1
    game = new_game('verkoop', MARKET, echo='volledig')
    game.s['foundation']['goods']['appel'] = 1
    game.s['foundation']['purse'] = purse.from_legacy(0)
    echo.seed(1)
    text = run(game, 'verkoop appel')
    assert ONE in text and ONE + 'ken' not in text and text.strip().endswith(f'Je hebt nog {ONE}.'), text
    # the terse line (vertelling uit) as well
    game = new_game('verkoop2', MARKET, echo='uit')
    game.s['foundation']['goods']['appel'] = 1
    assert ONE in run(game, 'verkoop appel')

    # TAAL1-3: a balance of 0 uses status.leeg when the writer has it, status.over otherwise.
    LEEG = 'Je hebt geen koperstukken meer.'
    game = new_game('leeg', MARKET, echo='volledig')
    game.s['foundation']['purse'] = purse.from_legacy(price)
    echo.seed(1)
    zero = run(game, 'koop brood').strip().splitlines()
    assert echo.content()['status']['leeg'] == 'Je hebt geen geld meer.'     # the writer's key is in the content
    assert zero[-1] == 'Je hebt geen geld meer.', zero
    sections = echo.content()
    status = {**sections['status'], 'leeg': LEEG}
    echo.use_content({**sections, 'status': status})                          # the key still wins when changed
    try:
        game = new_game('leeg2', MARKET, echo='volledig')
        game.s['foundation']['purse'] = purse.from_legacy(price)
        echo.seed(1)
        assert run(game, 'koop brood').strip().splitlines()[-1] == LEEG
        game = new_game('leeg3', MARKET, echo='volledig')
        game.s['foundation']['purse'] = purse.from_legacy(price + 1)       # not empty: still `over`
        echo.seed(1)
        assert run(game, 'koop brood').strip().splitlines()[-1] == f'Je hebt nog {ONE}.'
    finally:
        echo.use_content(None)

    # TAAL2-6: personage and inventaris print the balance through coin_label (singular for 1).
    for coins in (1, 2):
        game = new_game(f'bal{coins}', MARKET)
        game.s['foundation']['purse'] = purse.from_legacy(coins)
        for command in ('personage', 'inventaris'):
            text = run(game, command)
            line = next(l for l in text.splitlines() if l.startswith('Geld:'))   # spec 03 E5: the kort form
            assert line.replace('\xa0', ' ').startswith(f'Geld: {coins} ks'), (command, line)

    # TAAL1-2: the delivered-parcel line names the receiver, whoever is addressed.
    game = new_game('parcel', 'fd_nw_guild')
    game.s['foundation']['parcel_handed_in'] = True
    with patch.object(foundation, 'parcel_held', return_value=False), patch.object(foundation, 'parcel_handed_in', return_value=True):
        with patch.dict(natural.CONTENT.record['texts'], {'give_parcel_delivered': 'R={receiver} I={item}'}):
            text = run(game, 'geef pakket aan fien').strip()
            assert text.startswith('R=bibliothecaris Fien I=') and 'pakket' in text, text
            people = [p for p in natural.find_people(game, 'fien')]
            assert people
        game2 = new_game('parcel2', 'fd_wd_guild')
        with patch.dict(natural.CONTENT.record['texts'], {'give_parcel_delivered': 'R={receiver}'}):
            text = run(game2, 'geef pakket aan bas').strip()
            assert text == 'R=bibliothecaris Fien', text

    # Item 4: the end of a compound asks a question, with exactly one candidate; no automatic action.
    asked = lambda obj: natural.CONTENT.text('did_you_mean', object=obj)
    game = new_game('mean', 'fd_wd_dock_lost_property')
    for command in ('lees boek', 'onderzoek boek', 'bekijk boek'):
        assert run(game, command).strip() == asked('het ontvangstboek'), command
    assert run(game, 'lees ontvangstboek').strip() != asked('het ontvangstboek')       # the full name still works
    game = new_game('mean2', 'r0_0_0')
    card = {'id': 'x_card', 'nl': 'de afspraakkaart voor de kraam', 'slot': 'voorwerp', 'collectible': False}
    with patch.dict(terminal.ROOMS, {'r0_0_0': dict(terminal.ROOMS['r0_0_0'], items=[card])}):
        assert run(game, 'onderzoek raam').strip() == asked('de afspraakkaart voor de kraam')
        assert run(game, 'lees afspraakkaart').strip() and 'Onbekend commando' not in run(game, 'lees afspraakkaart')
    # two candidates: the old behaviour (no question)
    with patch.dict(terminal.ROOMS, {'r0_0_0': dict(terminal.ROOMS['r0_0_0'], items=[
            {'id': 'x_a', 'nl': 'het ontvangstboek', 'slot': 'voorwerp', 'collectible': False},
            {'id': 'x_b', 'nl': 'het aankomstboek', 'slot': 'voorwerp', 'collectible': False}])}):
        text = run(game, 'onderzoek boek')
        assert text.strip() != asked('het ontvangstboek') and 'Dat zie je hier niet' in text, text
    # CR-F1-3: a carried object, the person guard, a typed word shorter than ENDING_MIN.
    game = new_game('mean4', 'r0_0_0')
    carried = [type('Carried', (), {'label': 'het ontvangstboek', 'key': 'x_book'})()]
    with patch.object(natural, 'carried_entries', return_value=carried):
        assert natural.ending_candidates(game, 'boek') == ['het ontvangstboek']
        assert natural.ending_candidates(game, 'bo') == []                              # shorter than ENDING_MIN
        assert natural.ending_candidates(game, 'ontvangstboek') == []                   # the whole word is not an ending
    game = new_game('mean5', 'fd_wd_dock_lost_property')
    assert natural.ending_candidates(game, 'boek') == ['het ontvangstboek']
    assert natural.ending_candidates(game, 'oek') == ['het ontvangstboek']              # exactly ENDING_MIN letters
    assert run(game, 'onderzoek bo').strip() != asked('het ontvangstboek')              # too short: no question
    guild = new_game('mean7', 'fd_nw_guild')
    assert natural.find_people(guild, 'fien')
    with patch.object(natural, 'ending_candidates', return_value=['het ontvangstboek']):
        assert run(guild, 'lees fien').strip() != asked('het ontvangstboek')          # a person is never replaced by a question
    # no match at all: the old answer
    game = new_game('mean3', 'fd_wd_dock_lost_property')
    text = run(game, 'onderzoek zwaard')
    assert 'Dat zie je hier niet' in text, text

    # CR1-2: bare `onderzoek` gives the read hint, bare `bekijk` stays the inventory shortcut.
    assert run(game, 'onderzoek').strip() == natural.CONTENT.text('read_what')
    assert run(game, 'bekijk').strip() != natural.CONTENT.text('read_what')

print('PASS: coin singular, status.leeg, receiver in give_parcel_delivered, did_you_mean, bare onderzoek')
