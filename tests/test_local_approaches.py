"""Walk the intended approaches, then verify that travel services still agree with the atlas."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner, lighting
from taalreiziger.quests import local_approaches as stories
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def act(game, command, expected=''):
    while command.split()[0] in {'kijk', 'bekijk', 'onderzoek'} and not lighting.visibility(game.s, game.room):
        act(game, 'wacht 1')
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    assert expected in message, (command, expected, message)
    return message


def walk(game, destination):
    route = journey_planner.find_route(
        game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route
    walked = []
    for step in route:
        assert step.walking
        act(game, step.command)
        walked.append(game.s['room'])
    assert game.s['room'] == destination
    return walked


def at(game, destination):
    if game.s['room'] != destination:
        walk(game, destination)


def play(game, stage, wrong, answer):
    at(game, stage.START)
    act(game, 'quest neem ' + stage.TITLE, stage.TITLE)
    for source in stage.sources:
        at(game, source.room or stage.START)
        act(game, source.command, source.text)
    at(game, stage.START)
    act(game, 'quest antwoord ' + wrong, stage.feedback)
    act(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
    act(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for wait_by_tree in (False, True):
        name = f'road{int(wait_by_tree)}'
        terminal.persist(name, terminal.fresh())
        game = terminal.Game(name)
        act(game, 'ga leerportaal waterdeep')
        route = walk(game, stories.AMPHAIL)
        assert 'walk_am_put' in route
        first, second = stories.MEET.STAGES
        play(game, first, 'witte steen zuiden', 'witte steen noorden')
        route = walk(game, stories.TRIBOAR)
        assert stories.CROSSING in route
        answer = second.alternatives[0][0][0] if wait_by_tree else second.answers[0]
        play(game, second, 'knotbomen lev voor de middag', answer)
        game = terminal.Game(name)
        at(game, stories.CROSSING if wait_by_tree else stories.TRIBOAR)
        act(game, 'kijk', stories.AT_TURN if wait_by_tree else stories.AT_MARKET)

        route = walk(game, stories.YARTAR)
        assert stories.WILLOWS in route
        stage = stories.WALK_WILLOWS.STAGES[0]
        play(game, stage, 'smal pad allebei doorlopen', stage.answers[0])
        walk(game, stories.WILLOWS)
        act(game, 'kijk', stories.WILLOW_PATH)

        route = walk(game, stories.LONGSADDLE)
        assert stories.OAK in route
        stage = stories.FIX_BENCH.STAGES[0]
        act(game, 'atlas', 'Longsaddle')
        play(game, stage, 'leuning brede plank', stage.answers[0])
        game = terminal.Game(name)
        walk(game, stories.OAK)
        act(game, 'onderzoek bank onder de dikke eik', 'brede plank ligt nu recht')
        assert not game.s['foundation']['journeys']
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)

        walk(game, 'fd_lo_stop')
        before = purse.purse_value(game.s['foundation'])
        act(game, 'reis triboar gewone')
        assert game.s['room'] == 'fd_tr_stop'
        assert purse.purse_value(game.s['foundation']) == before - 39

print('PASS: approach encounters, both sibling outcomes, northbound and southbound paths, and paid return')
