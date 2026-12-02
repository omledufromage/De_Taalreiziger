"""Reach and finish all short quests through ordinary terminal commands."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests.everyday_quests import ASSIGNMENTS
from taalreiziger.engine import journey_planner
from taalreiziger import terminal


def command(game, action, contains=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert contains in out.getvalue(), (action, out.getvalue())
    return out.getvalue()


def walk(game, dest):
    route = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: False)
    for step in route:
        assert step.walking or step.curated
        command(game, step.command)
    assert game.s['room'] == dest


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_gate'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('short', save)
    game = terminal.Game('short')
    for stage in ASSIGNMENTS:
        walk(game, stage.START)
        command(game, 'quest neem ' + stage.TITLE, stage.TITLE)
        command(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
        before = purse.purse_value(game.s['foundation'])
        for source in stage.sources:
            walk(game, source.room or stage.START)
            command(game, source.command, source.text)
        game = terminal.Game('short')
        walk(game, stage.START)
        command(game, 'quest antwoord onjuist', stage.feedback)
        assert purse.purse_value(game.s['foundation']) == before
        command(game, 'quest antwoord ' + stage.answers[0], stage.self_check)
        expected = stage.result
        if stage.alternatives:
            answers, expected = stage.alternatives[0]
            command(game, 'quest antwoord ' + answers[0], expected)
            game = terminal.Game('short')
        command(game, 'quest inleveren', expected)
        command(game, 'onderzoek ' + stage.outcome_fixture, expected)
        game = terminal.Game('short')
        command(game, 'quest inleveren', expected)
        assert purse.purse_value(game.s['foundation']) == before + stage.reward
        assert game.s['foundation']['learning_evidence'][-1]['result'] == expected
    assert len(game.s['foundation']['learning_evidence']) == 7
    assert not game.s['foundation']['journeys']
print('PASS: seven short quests, alternate roadside outcome, walking and save/reload')
