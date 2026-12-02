"""Prove a continuous walking trip, both detours and the four-stage chain."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import foundation
from taalreiziger.engine import geography, lighting
from taalreiziger.quests import highroad_chain
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes

WATERDEEP = 'fd_wd_stop'
LEILON = 'fd_ll_stop'
NEVERWINTER = 'fd_nw_stop'


def command(game, text):
    with redirect_stdout(StringIO()) as output:
        assert game.run(text), text
    return output.getvalue()


def itinerary(origin, target, fastest=False):
    return journey_planner.find_route(
        origin, target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda _a, _b: False, fastest=fastest,
    )


def walk_to(game, target):
    route = itinerary(game.s['room'], target)
    start = clock_minutes(game.s['worldClock'])
    for step in route:
        assert step.walking and step.price == 0
        command(game, step.command)
        assert game.s['room'] == step.destination
    elapsed = clock_minutes(game.s['worldClock']) - start
    assert elapsed == sum(step.minutes for step in route)
    return elapsed


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = WATERDEEP
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('walk', save)
    game = terminal.Game('walk')
    assert 'ga hoge weg naar leilon' in command(game, 'reisplan Neverwinter')
    assert '124 uur' in command(game, 'reisplan Neverwinter')
    assert '24 uur' in command(game, 'reisplan Neverwinter')
    assert 'te voet' in command(game, 'kaart')
    assert not any(step.walking for step in itinerary(WATERDEEP, NEVERWINTER, fastest=True))
    assert walk_to(game, LEILON) == 60 * 60
    assert walk_to(game, NEVERWINTER) == 64 * 60
    game = terminal.Game('walk')
    assert walk_to(game, LEILON) == 64 * 60
    assert walk_to(game, WATERDEEP) == 60 * 60
    assert purse.purse_value(game.s['foundation']) == 0
    assert not game.s['foundation']['journeys']

    for start, extra, target, minutes_extra in (
        ('walk_hoge_reed', 'walk_hoge_rise', 'walk_hoge_shed', 60),
        ('walk_hoge_ll_bench', 'walk_hoge_longbank', 'walk_hoge_edge', 120),
    ):
        walk_to(game, start)
        before = clock_minutes(game.s['worldClock'])
        command(game, 'oost')
        assert game.s['room'] == extra
        command(game, 'noord')
        assert game.s['room'] == target
        assert clock_minutes(game.s['worldClock']) - before == (
            sum(step.minutes for step in itinerary(start, target)) + minutes_extra
        )

    pairs = (
        ('de zwarte streep', 'de witte ring'),
        ('de omweg', 'via de plank'),
        ('dicht niemand', 'open voetgangers op de brug'),
        ('dicht bevestigd', 'vrij nog onbevestigd'),
    )
    assert 'Een duidelijk bericht langs de Hoge Weg' in command(game, 'quest reeks')
    walk_to(game, highroad_chain.STAGES[1].START)
    assert 'Rond eerst' in command(game, 'quest neem')
    for stage, (wrong, right) in zip(highroad_chain.STAGES, pairs, strict=True):
        walk_to(game, stage.START)
        assert stage.TITLE in command(game, 'quest neem')
        assert 'Lees eerst' in command(game, 'quest antwoord ' + right)
        assert 'Geef eerst' in command(game, 'quest inleveren')
        before = purse.purse_value(game.s['foundation'])
        for source in stage.sources:
            walk_to(game, source.room or stage.START)
            while not lighting.visibility(game.s, game.room):
                command(game, 'wacht 1')
            assert source.text in command(game, source.command)
        game = terminal.Game('walk')
        walk_to(game, stage.START)
        assert stage.feedback in command(game, 'quest antwoord ' + wrong)
        assert purse.purse_value(game.s['foundation']) == before
        assert stage.result in command(game, 'quest antwoord ' + right)
        assert 'koperstukken' in command(game, 'quest inleveren')
        while not lighting.visibility(game.s, game.room):
            command(game, 'wacht 1')
        assert stage.result in command(game, 'onderzoek ' + stage.outcome_fixture)
        assert quest_system.done(game.s, stage.KEY)
        game = terminal.Game('walk')
        assert stage.result in command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == before + stage.reward
        print(stage.TITLE + ' [' + stage.LEVEL + ']')
        print(stage.result)
    assert len(game.s['foundation']['learning_evidence']) == 4
    assert all(entry['attempts'] == 2 for entry in game.s['foundation']['learning_evidence'])
    walk_to(game, NEVERWINTER)
    assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in highroad_chain.STAGES)

    game = terminal.Game('walk')
    routes = {}
    express = frozenset((WATERDEEP, NEVERWINTER))
    for origin, neighbors in foundation.ROAD_LINKS.items():
        for dest, service in neighbors.items():
            pair = frozenset((origin, dest))
            if pair != express:
                routes.setdefault(pair, (origin, dest, service['hours'] * 120))
    assert len(routes) == 16
    walking_rooms = set()
    for origin, dest, expected in routes.values():
        for first, second in ((origin, dest), (dest, origin)):
            walk_to(game, first)
            assert walk_to(game, second) == expected
            assert game.s['room'] == second
            route = itinerary(first, second)
            assert any(step.destination.startswith('walk_') for step in route)
            walking_rooms.update(step.destination for step in route if step.destination.startswith('walk_'))
    assert len(walking_rooms) == 66  # the two detours are tested above
    assert not game.s['foundation']['journeys']
    assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in highroad_chain.STAGES)


world = terminal.ROOMS
for room, data in world.items():
    for direction, minutes in data.get('walk_minutes', {}).items():
        neighbor = data['exits'][direction]
        assert minutes > 0
        assert any(exit_room == room and geography.walking_minutes(world[neighbor], key) == minutes
                   for key, exit_room in world[neighbor]['exits'].items())
print('PASS: 16 walkable road legs in both directions, matching clocks, detours and four linked hand-ins')
