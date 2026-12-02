"""Play every intercity scene on the terminal command path in both directions."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import foundation
from taalreiziger.engine import geography
from taalreiziger import terminal
from taalreiziger.engine import transit
from taalreiziger.engine.world_clock import clock_minutes


def command(game, text):
    with redirect_stdout(StringIO()) as output:
        assert game.run(text), text
    return output.getvalue()


def new_game(slot, room, coins=300, contract=False):
    save = terminal.fresh()
    save['room'] = room
    save['foundation']['purse'] = purse.from_legacy(coins)
    if contract:
        save['foundation']['quest_state'] = 'delivery'
    terminal.persist(slot, save)
    return terminal.Game(slot)


services = {
    (medium, frozenset((origin, target)))
    for origin in set(foundation.STOPS) | set(foundation.PORTS) | set(foundation.RIDE_STABLES)
    for target, _, medium, _, _ in foundation.travel_services(origin)
}
new_direct_only = {
    ('road', frozenset(pair)) for pair in (
        ('fd_sm_r00', 'fd_av_stop'), ('fd_av_stop', 'fd_su_stop'), ('fd_su_stop', 'fd_fe_stop'),
    )
}
new_direct_only.add(('riding', frozenset(('fd_ll_hire_stable', 'fd_nw_high_stable'))))
new_direct_only.add(('coastal', frozenset(('fd_nw_ext01', 'fd_ls_coast_pier'))))
assert set(transit.BY_SERVICE).isdisjoint(new_direct_only)
assert set(transit.BY_SERVICE) | new_direct_only == services
assert len(transit.BY_SERVICE) == 16 and len(services) == 21
entries = {room for room, data in terminal.ROOMS.items() if 'transit_service' in data}
assert entries == {transit.entry_room(key) for key in transit.SCENES}
assert all(
    terminal.ROOMS[transit.entry_room(key)]['transit_service'] ==
    {'endpoints': scene['endpoints'], 'medium': scene['medium']}
    for key, scene in transit.SCENES.items()
)
for paid, expected in ((False, False), (True, True)):
    reachable = geography.reachable('r0_0_0', terminal.ROOMS, terminal.LEGACY_AREAS,
                                    foundation.travel_services, True, paid)
    assert bool(entries & reachable) is expected
    if paid:
        assert entries <= reachable

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    broke = new_game('broke', 'fd_wd_stop', coins=0)
    assert 'niet genoeg geld' in command(broke, 'reis Neverwinter gewone verken')
    assert broke.s['room'] == 'fd_wd_stop' and 'transit' not in broke.s['foundation']

    for key, scene in transit.SCENES.items():
        origin, destination = scene['endpoints']
        for reverse in (False, True):
            if reverse:
                origin, destination = destination, origin
            kind = {'coastal': 'boot', 'riding': 'paard', 'road': 'snelle' if reverse else 'gewone'}[scene['medium']]
            service = next(entry for entry in foundation.travel_services(origin)
                           if entry[:2] == (destination, kind))
            fare, hours = service[-2:]
            slot = f'{key}_{reverse}'
            contract = key == 'high' and not reverse
            game = new_game(slot, origin, contract=contract)
            clock = clock_minutes(game.s['worldClock'])
            name = foundation.destination_name(destination)
            depart = f'reis {name} {kind} verken'
            assert 'verken' in command(game, 'routes')
            departure = command(game, depart)
            assert name in departure and f'{fare} koperstukken' in departure
            assert game.s['room'] == transit.entry_room(key)
            assert purse.purse_value(game.s['foundation']) == 300 - fare
            assert not game.s['foundation']['journeys']
            assert clock_minutes(game.s['worldClock']) == clock + hours * 30
            assert f'verder → {name}' in command(game, 'kaart')
            assert 'twee bronnen' in command(game, 'onderweg antwoord 1')
            assert 'al een reis gepland' in command(game, 'wacht 1')
            assert 'al een reis gepland' in command(game, f'reisplan {name}')
            assert 'Dat zie je hier niet' in command(game, 'onderzoek onzin')
            assert not game.s['foundation']['transit']['read']
            first = game.room['item']
            assert first['description'] in command(game, 'onderzoek ' + first['nl'])
            assert 'twee bronnen' in command(game, 'onderweg')
            command(game, 'oost')
            assert game.s['room'] == f'transit_{key}_detail'
            game = terminal.Game(slot)
            assert game.s['foundation']['transit']['read'] == [transit.entry_room(key)]
            second = game.room['item']
            assert second['description'] in command(game, 'bekijk ' + second['nl'])
            assert scene['question'] in command(game, 'onderweg')
            assert 'Beantwoord eerst' in command(game, 'onderweg voorbeeld')
            wrong = 1 if scene['correct'] != 1 else 2
            assert scene['hint'] in command(game, f'onderweg antwoord {wrong}')
            assert not game.s['foundation']['learning_evidence']
            if not reverse:
                assert scene['outcome'] in command(game, f'onderweg antwoord {scene["correct"]}')
                assert scene['model'] in command(game, 'onderweg voorbeeld')
                game = terminal.Game(slot)
                assert game.s['foundation']['transit']['resolved']
                assert len(game.s['foundation']['learning_evidence']) == 1
                assert game.s['foundation']['learning_evidence'][0]['attempts'] == 2
                command(game, f'onderweg antwoord {scene["correct"]}')
                assert len(game.s['foundation']['learning_evidence']) == 1
            assert clock_minutes(game.s['worldClock']) == clock + hours * 30
            arrival = command(game, 'verder')
            assert f'{hours} uur' in arrival and name in arrival
            assert 'niet onderweg' in command(game, 'verder')
            assert game.s['room'] == destination and 'transit' not in game.s['foundation']
            assert purse.purse_value(game.s['foundation']) == 300 - fare
            assert clock_minutes(game.s['worldClock']) == clock + hours * 60
            journey, = game.s['foundation']['journeys']
            assert journey['from'] == origin and journey['to'] == destination
            assert journey['transit_resolved'] == (not reverse)
            assert journey['contract_delivery'] == contract
            if reverse:
                assert not game.s['foundation']['learning_evidence']
            if key in {'boat', 'pass', 'ride_high'} and not reverse:
                print(f'> {depart}\n{departure.strip()}')
                print(f'> onderweg antwoord {scene["correct"]}\n{scene["outcome"]}')
                print(f'> verder\n{arrival.splitlines()[0]}')

print('PASS: 16 services, 32 journeys, both directions, exact fares and clocks, persistence and optional practice')
