"""A real local crossing, a free walk, both evidence stages and one voucher."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.quests import river_ferry as ferry
from taalreiziger.quests import silverymoon_ferry as storyline
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes


def run(game, command, *prints):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    message = out.getvalue()
    for item in prints:
        assert item in message, (command, item, message)
    return message


def route(game, destination, fastest=False):
    return journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b),
                                     fastest=fastest, save=game.s)


def walk(game, destination):
    path = route(game, destination)
    for step in path:
        assert step.walking
        run(game, step.command)


def complete(game, stage, invalid):
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    run(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst beide bronnen')
    for src in stage.sources:
        walk(game, src.room or stage.START)
        run(game, src.command, src.text)
    walk(game, stage.START)
    run(game, 'quest antwoord ' + invalid, stage.feedback)
    run(game, 'quest antwoord ' + stage.answers[-1], 'Gebruik quest inleveren')
    run(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_sm_r01'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('crossing', save)
    game = terminal.Game('crossing')
    run(game, 'vaar zuidoever', 'Ga naar een veersteiger')
    run(game, 'noord', 'veerkaart')
    run(game, 'bekijk elias', 'smalle plank')
    run(game, 'routes', '4 koperstukken', '15 minuten', 'De brug is gratis')
    run(game, 'vaar neverwinter', 'alleen naar de Zuidoever')
    run(game, 'vaar zuidoever', 'niet genoeg geld')
    assert game.s['room'] == ferry.NORTH
    walk_time = sum(step.minutes for step in route(game, ferry.SOUTH))
    paid, = route(game, ferry.SOUTH, fastest=True)
    assert (paid.command, paid.price, paid.minutes) == ('vaar Zuidoever', 4, 15)
    assert paid.minutes < walk_time
    walk(game, ferry.SOUTH)
    walk(game, ferry.NORTH)
    first, second = storyline.STAGES
    complete(game, first, 'brug 0')
    starting = clock_minutes(game.s['worldClock'])
    run(game, 'vaar de zuidoever', 'Betaald: 4 koperstukken')
    assert clock_minutes(game.s['worldClock']) == starting + ferry.MINUTES
    assert purse.purse_value(game.s['foundation']) == first.reward - ferry.FARE
    game = terminal.Game('crossing')
    assert game.s['room'] == ferry.SOUTH
    complete(game, second, 'kar boot 4 koper')
    run(game, 'onderzoek het bericht voor boot en brug', 'gratis brugroute')
    starting = clock_minutes(game.s['worldClock'])
    before = purse.purse_value(game.s['foundation'])
    run(game, 'routes', '0 koperstukken')
    run(game, 'vaar noordoever', 'neemt je veerbon aan', 'Betaald: 0 koperstukken')
    assert purse.purse_value(game.s['foundation']) == before
    assert clock_minutes(game.s['worldClock']) == starting + ferry.MINUTES
    game = terminal.Game('crossing')
    assert game.s['room'] == ferry.NORTH
    run(game, 'routes', '4 koperstukken')
    run(game, 'atlas', 'Silverymoon Noordoever ↔ Zuidoever', '15 min')

print('PASS: two landings, local planner, free bridge, no fare recovery trap, timed purchase and one-use voucher')
