"""Continue from a coastal save and verify local aid and a genuinely step-free walk."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_coast
from taalreiziger.story import marches_inland as inland
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


def route(game, room, step_free=False):
    return journey_planner.find_route(
        game.s['room'], room, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b),
        avoid_stairs=step_free, save=game.s,
    )


def walk(game, room, step_free=False):
    steps = route(game, room, step_free)
    assert steps is not None
    for step in steps:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == room


workshop, crossing, refuge = silver_marches.STAGES[4:7]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for place, outcome in (('kachel', inland.FAMILY_WARM), ('tafel', inland.FAMILY_TOGETHER)):
        save = terminal.fresh()
        save['room'] = marches_coast.LUSKAN
        save['foundation']['purse'] = purse.from_legacy(0)
        for old in silver_marches.STAGES[:4]:
            save['acceptedQuests'].append(old.KEY)
            save['foundation'][old.KEY] = {'complete': True, 'result': old.result}
        terminal.persist(place, save)
        game = terminal.Game(place)
        walk(game, workshop.START)
        act(game, 'quest neem ' + workshop.KEY, workshop.TITLE)
        act(game, workshop.sources[0].command, 'Ik dacht')
        act(game, 'oost', 'Het open herstelafdak')
        act(game, 'bekijk tarek', 'een ork')
        act(game, workshop.sources[1].command, 'vertel het haar het liefst zelf')
        act(game, 'west')
        act(game, 'quest antwoord ruzie doorvertellen', workshop.feedback)
        act(game, 'quest antwoord bestelling zelf vertellen', workshop.result)
        act(game, 'quest inleveren', 'Voer eerst de afgesproken handeling uit')
        act(game, 'oost', inland.ROLL_CART)
        act(game, inland.ROLL_CART, 'rolt de duwkar naast de werkbank')
        game = terminal.Game(place)
        act(game, 'west', 'De duwkar staat naast de werkbank')
        act(game, 'quest inleveren', '26 koperstukken')
        walk(game, crossing.START)
        act(game, 'quest neem ' + crossing.KEY, crossing.TITLE)
        act(game, crossing.sources[0].command, 'met de trap lukt het niet')
        walk(game, inland.FORK)
        steps = route(game, inland.REFUGE, step_free=True)
        assert any(step.destination == inland.BENCH for step in steps)
        assert all(step.destination != 'walk_rauvin_access_steps' for step in steps)
        walk(game, inland.BENCH, step_free=True)
        act(game, crossing.sources[1].command, 'geen treden')
        walk(game, inland.LODGE)
        act(game, 'quest antwoord trap bank samen', crossing.feedback)
        act(game, 'quest antwoord hellingpad bank samen', crossing.result)
        act(game, 'quest inleveren', '17 koperstukken')
        walk(game, inland.REFUGE, step_free=True)
        act(game, 'bekijk nemi', 'een halfling')
        act(game, 'quest neem ' + refuge.KEY, refuge.TITLE)
        for source in refuge.sources:
            act(game, source.command)
        act(game, f'quest antwoord {place} tas weg', refuge.feedback)
        act(game, f'quest antwoord {place} tas naast oma', outcome)
        act(game, 'quest inleveren', '21 koperstukken')
        game = terminal.Game(place)
        act(game, 'kijk', outcome)
        act(game, 'quest inleveren', outcome)
        walk(game, 'fd_ev_r00', step_free=True)
        walk(game, 'fd_sm_r00', step_free=True)
        assert purse.purse_value(game.s['foundation']) == 64
        assert len(game.s['foundation']['learning_evidence']) == 3

print('PASS: Mirabar reconciliation, a walkable accessible route, both refuge outcomes, and free returns')
