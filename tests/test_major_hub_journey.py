"""Compare, fund and execute a continuous route across all five major hubs."""
from collections import deque
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse as purse_state
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger import terminal

from fare_recovery import earn_fare
starting_port = 'fd_nw_ext01'
waterdeep = 'fd_wd_stop'
baldurs_gate = 'fd_bg_r00'
silverymoon = 'fd_sm_r00'
adbar = 'fd_ca_r00'
stops = [waterdeep, baldurs_gate, silverymoon, adbar, starting_port]


def command(game, action):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(action)
    return out.getvalue()


def minutes(game):
    clock = game.s['worldClock']
    return clock['day'] * 1440 + clock['minute']


def purse(game):
    return purse_state.purse_value(game.s['foundation'])


def local_route(origin, targets):
    area = terminal.ROOMS[origin]['area']
    pending = deque([(origin, ())])
    visited = {origin}
    while pending:
        current, path = pending.popleft()
        if current in targets:
            return current, path
        for direction, neighbor in terminal.ROOMS[current]['exits'].items():
            if direction in terminal.DIRS.values() and neighbor not in visited and terminal.ROOMS[neighbor]['area'] == area:
                visited.add(neighbor)
                pending.append((neighbor, (*path, direction)))
    raise AssertionError((origin, targets))


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    state = terminal.fresh()
    state['room'] = starting_port
    state['foundation']['purse'] = purse_state.from_legacy(0)
    terminal.persist('journey', state)
    game = terminal.Game('journey')

    before = deepcopy(game.s)
    text = command(game, 'reisplan Citadel Adbar')
    assert all(label in text for label in ('Goedkoopste', 'Snelste', 'ga hoge weg naar leilon', 'Waterdeep snelle', 'Silverymoon snelle'))
    cheap = journey_planner.find_route(starting_port, adbar, terminal.ROOMS,
                                        terminal.LEGACY_AREAS, lambda _a, _b: False)
    fast = journey_planner.find_route(starting_port, adbar, terminal.ROOMS,
                                        terminal.LEGACY_AREAS, lambda _a, _b: False, fastest=True)
    assert sum(s.price for s in cheap) < sum(s.price for s in fast)
    assert sum(s.minutes for s in fast) < sum(s.minutes for s in cheap)
    assert game.s == before
    assert 'plaatsnamen' in command(game, 'reisplan onbekend')
    assert 'niet genoeg geld' in command(game, 'reis waterdeep boot')
    assert game.s == before

    _, _, _, first_fare, _ = next(iter(foundation.travel_services(starting_port)))
    bread_and_bag = foundation.SHOP['rugzak']['price'] + foundation.SHOP['brood']['price']
    earn_fare(game, lambda action: command(game, action), bread_and_bag)
    market, walk = local_route(starting_port, foundation.MARKETS)
    for action in walk:
        command(game, action)
    assert game.s['room'] == market
    before_shop = purse(game)
    assert 'Gekocht' in command(game, 'koop rugzak')
    assert 'Gekocht' in command(game, 'koop brood')
    assert purse(game) == before_shop - bread_and_bag
    assert 'Je stopt' in command(game, 'leg brood in rugzak')
    game = terminal.Game('journey')
    assert 'het brood' in command(game, 'onderzoek rugzak')
    assert game.s['foundation']['goods']['brood'] == 0
    assert 'Je haalt' in command(game, 'haal brood uit rugzak')
    assert 'leeg' in command(game, 'onderzoek rugzak')
    assert game.s['foundation']['goods']['brood'] == 1
    _, walk = local_route(market, {starting_port})
    for action in walk:
        command(game, action)
    assert game.s['room'] == starting_port

    earn_fare(game, lambda action: command(game, action), first_fare)
    old_balance = purse(game)
    old_clock = minutes(game)
    assert 'Betaald: 38 koperstukken' in command(game, 'reis Waterdeep boot')
    assert purse(game) == old_balance - 38 and minutes(game) == old_clock + 2160

    for target in stops:
        if game.s['room'] == target:
            continue
        fastest = journey_planner.find_route(game.s['room'], target, terminal.ROOMS,
                                               terminal.LEGACY_AREAS, lambda _a, _b: False, fastest=True)
        assert fastest is not None and fastest[-1].destination == target
        # The fastest plan offers premium coaches. Execute their ordinary equivalents
        # when a premium fare exceeds the emergency fund.
        for step in fastest:
            if step.price > 90:
                target_name = foundation.destination_name(step.destination)
                _, _, _, price, hours = next(
                    service for service in foundation.travel_services(game.s['room'])
                    if service[0] == step.destination and service[1] == 'gewone'
                )
                step = step._replace(price=price, minutes=hours * 60,
                               command=f'reis {target_name} gewone')
            if purse(game) < step.price:
                earn_fare(game, lambda action: command(game, action), step.price)
            old_clock, old_balance, old_room = minutes(game), purse(game), game.s['room']
            output = command(game, step.command)
            assert game.s['room'] == step.destination, (step, output)
            assert purse(game) == old_balance - step.price
            assert minutes(game) == old_clock + step.minutes
            if not step.walking:
                assert f'Betaald: {step.price} koperstukken' in output
                game = terminal.Game('journey')
                assert game.s['room'] == step.destination and minutes(game) == old_clock + step.minutes
                assert purse(game) == old_balance - step.price
                log = game.s['foundation']['journeys'][-1]
                assert (log['from'], log['to'], log['price'], log['hours']) == (
                    old_room, step.destination, step.price, step.minutes // 60
                )
                print(next(line for line in output.splitlines() if line.startswith('Je reist ')))
        assert game.s['room'] == target

    route_log = game.s['foundation']['journeys']
    assert {entry['medium'] for entry in route_log} == {'road', 'coastal'}
    assert purse(game) >= 0
    assert game.s['foundation']['career']['recovery_count'] > 0

print('PASS: all five major hubs in one saved round trip from zero coins; compared plans, exact fares and time, work, purchase, backpack and return')
