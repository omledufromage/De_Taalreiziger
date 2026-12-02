"""Resume the correct next campaign action without revealing private results."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches as marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    for fragment in expected:
        assert fragment in text, (command, fragment, text)
    return text


def walk(game, destination):
    route = journey_planner.find_route(
        game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route is not None
    for step in route:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == destination


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    terminal.persist('journal', terminal.fresh())
    game = terminal.Game('journal')
    act(game, 'ga leerportaal waterdeep')
    first, second, third = marches.STAGES[:3]
    before = deepcopy(game.s)
    preview = act(game, 'quest spoor', 'Hoofdstuk 1/16', first.TITLE, 'quest spoor route')
    assert 'Mara' not in preview and 'Jelle' not in preview
    act(game, 'quest spoor route', 'Neverwinter')
    assert game.s == before

    walk(game, first.START)
    act(game, 'quest spoor', 'Je bent op de juiste plek', 'quest neem ' + first.TITLE)
    act(game, 'quest neem ' + first.TITLE)
    for source in first.sources:
        act(game, 'quest spoor', source.command)
        walk(game, source.room)
        act(game, source.command)
    act(game, 'quest spoor', 'Alle aanwijzingen', 'quest lees')
    walk(game, first.START)
    act(game, 'quest antwoord ' + first.answers[0])
    game = terminal.Game('journal')
    act(game, 'quest spoor', 'quest inleveren', 'Je bent op de juiste plek')
    act(game, 'quest inleveren', 'Verder met dit verhaal? Typ quest spoor.')
    act(game, 'quest spoor', 'Hoofdstuk 2/16', second.TITLE)
    walk(game, second.START)
    act(game, 'quest neem ' + second.TITLE)
    act(game, 'quest stop')
    act(game, 'quest spoor', 'quest volg ' + second.TITLE)
    act(game, 'quest volg ' + second.TITLE, second.TITLE)
    for source in second.sources:
        walk(game, source.room or second.START)
        act(game, source.command)
    walk(game, second.START)
    act(game, 'quest antwoord ' + second.alternatives[0][0][0])
    act(game, 'quest inleveren')
    preview = act(game, 'quest spoor', 'Hoofdstuk 3/16', third.TITLE)
    assert 'Jelle' not in preview and 'familiebrief' not in preview
    assert game.s['trackedQuest'] == second.KEY

print('PASS: next action, room routes, exact title, reload, follow-up and privacy')
