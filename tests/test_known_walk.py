"""Repeat walking paths cannot reveal new rooms, use fares or skip restrictions."""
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
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes

EVERLUND = 'fd_ev_r00'
SILVERYMOON = 'fd_sm_r00'


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    for fragment in expected:
        assert fragment in text, (command, fragment, text)
    return text


def route(game, destination, known_only=False):
    return journey_planner.find_route(
        game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b),
        save=game.s, avoid_stairs=True, known_only=known_only,
    )


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    save = terminal.fresh()
    save['room'] = EVERLUND
    save['visited'].append(EVERLUND)
    terminal.persist('known', save)
    game = terminal.Game('known')
    before = deepcopy(game.s)
    act(game, 'loop bekend silverymoon', 'nog niet bezocht')
    assert before == game.s
    act(game, 'reis silverymoon gewone', '36 koperstukken')
    before = deepcopy(game.s)
    act(game, 'loop bekend everlund', 'nog geen volledig wandelpad')
    assert before == game.s

    discovery = route(game, EVERLUND)
    assert discovery and all(step.walking for step in discovery)
    assert all(step.destination != 'walk_rauvin_access_steps' for step in discovery)
    for step in discovery:
        act(game, step.command)
    assert game.s['room'] == EVERLUND

    path = route(game, SILVERYMOON, known_only=True)
    assert path and all(step.destination in game.s['visited'] for step in path)
    duration = sum(step.minutes for step in path)

    before = deepcopy(game.s)
    result = act(game, 'loop bekend silverymoon vermijd trappen', 'Je volgt bekende paden naar Silverymoon')
    assert '[Silverymoon]' in result and '[Onderweg]' not in result
    game = terminal.Game('known')
    assert game.s['room'] == SILVERYMOON
    assert game.s['visited'] == before['visited']
    assert game.s['foundation'] == before['foundation']
    assert clock_minutes(game.s['worldClock']) - clock_minutes(before['worldClock']) == duration
    act(game, 'loop bekend silverymoon', 'al bij die halte')

    edges = {'aa': {'exits': {'noord': 'ab'}, 'area': 34},
             'ab': {'exits': {'noord': 'ac'}, 'area': 34},
             'ac': {'exits': {}, 'area': 34}}
    state = terminal.fresh()
    state['visited'].extend(edges)
    assert journey_planner.find_route('aa', 'ac', edges, {}, lambda a, b: b == 'ab',
                                      save=state, known_only=True) is None

print('PASS: only previously visited reachable walking rooms, unchanged money, actual elapsed time and no shortcut past a lock')
