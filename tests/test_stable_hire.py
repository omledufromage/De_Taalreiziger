"""Verify supervised High Road hire, free fallback and both Dutch assignments."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger.quests import stable_hire as quest
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes


def run(game, command, expected=''):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    assert expected in text, (command, text)
    return text


def itinerary(origin, destination, *, fast=False):
    return journey_planner.find_route(origin, destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                      lambda _a, _b: False, fastest=fast)


def walk(game, destination):
    for step in itinerary(game.s['room'], destination):
        assert step.walking and step.price == 0
        run(game, step.command)
    assert game.s['room'] == destination


assert {quest.WATERDEEP, quest.LEILON} <= set(foundation.RIDE_STABLES)
assert foundation.RIDE_LINKS[quest.WATERDEEP] == {quest.LEILON: (foundation.RIDE_FARE, foundation.RIDE_HOURS)}
for origin in terminal.ROOMS:
    for target, kind, medium, amount, hours in foundation.travel_services(origin):
        if kind == 'paard' or medium == 'riding':
            assert kind == 'paard' and medium == 'riding'
            assert (amount, hours) == foundation.RIDE_LINKS[origin][target] == foundation.RIDE_LINKS[target][origin]

ride, = itinerary(quest.WATERDEEP, quest.LEILON, fast=True)
assert 'reis Leilon paard' == ride.command
assert ride.minutes == foundation.RIDE_HOURS * 60
assert sum(step.minutes for step in itinerary(quest.WATERDEEP, quest.LEILON)) > 13 * 60

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    offer, terms = quest.STAGES
    for slot, funds in (('walk', 0), ('ride', foundation.RIDE_FARE)):
        save = terminal.fresh()
        save['room'] = 'fd_wd_stop'
        save['foundation']['purse'] = purse.from_legacy(funds)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'atlas', 'Waterdeep')
        assert 'begeleid huurpaard' in run(game, 'atlas')
        original = deepcopy(game.s)
        run(game, 'reis leilon paard', 'niet rechtstreeks bereikbaar')
        assert game.s == original
        run(game, 'w', 'De verhuurstal aan de Hoge Weg')
        run(game, 'bekijk liesbeth', 'rood wollen polsbandje')
        run(game, 'routes', f'paard — {foundation.RIDE_FARE} koper')
        run(game, 'reisplan leilon', 'reis Leilon paard')
        original = deepcopy(game.s)
        run(game, 'reis leilon boot', 'niet rechtstreeks bereikbaar')
        run(game, 'reis silverymoon paard', 'niet rechtstreeks bereikbaar')
        assert original == game.s == terminal.load(slot)
        if not funds:
            run(game, 'reis leilon paard', 'niet genoeg geld')
            assert original == game.s
        run(game, 'quest neem', offer.TITLE)
        run(game, 'praat liesbeth over de reis', 'binnen dertien uur')
        run(game, 'quest antwoord ' + offer.answers[0], 'Lees eerst beide')
        run(game, 'z', 'De prijzenhoek')
        run(game, 'onderzoek de ritprijzen', f'{foundation.RIDE_HOURS} uur')
        run(game, 'n', 'De verhuurstal')
        run(game, 'quest antwoord snelle karavaan 55 15', offer.feedback)
        run(game, 'quest antwoord ' + offer.answers[1], offer.result)
        run(game, 'quest inleveren', offer.result)
        run(game, 'n', 'Het rek van de begeleiders')
        run(game, 'onderzoek zadelrek', 'eigendom van de stal')
        run(game, 'z', 'De verhuurstal aan de Hoge Weg')
        if funds:
            before = clock_minutes(game.s['worldClock'])
            run(game, 'reis leilon paard', 'neemt het huurpaard over')
            game = terminal.Game(slot)
            assert clock_minutes(game.s['worldClock']) - before == foundation.RIDE_HOURS * 60
            assert game.s['room'] == quest.LEILON
            trip, = game.s['foundation']['journeys']
            assert trip['medium'] == 'riding' and not trip['contract_delivery']
            run(game, 'reis waterdeep paard', 'niet genoeg geld')
        else:
            walk(game, quest.LEILON)
        run(game, 'quest neem', terms.TITLE)
        run(game, 'bekijk bram', 'zandkleurige jas')
        run(game, 'praat bram over de aankomst', 'een nieuwe rit')
        run(game, 'n', 'De ontvangstbank')
        run(game, 'bekijk lot', 'wollen deken')
        run(game, 'onderzoek huurvoorwaarden', 'geen terugrit inbegrepen')
        game = terminal.Game(slot)
        run(game, 'z', 'De verhuurstal bij de halte')
        run(game, 'quest antwoord ruiter terugrit inbegrepen', terms.feedback)
        run(game, 'quest antwoord stalhouder terugrit apart', terms.result)
        snapshot = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn bevestiging'):
            run(game, 'quest schrijf', 'Boek dan een nieuwe rit')
        assert snapshot == game.s == terminal.load(slot)
        run(game, 'quest inleveren', terms.result)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', terms.result)
        walk(game, quest.WATERDEEP)
        assert purse.purse_value(game.s['foundation']) == offer.reward + terms.reward
        assert len(game.s['foundation']['learning_evidence']) == 2
        print(f'PASS: {slot} outward, free return, factual comparison and hire terms')
