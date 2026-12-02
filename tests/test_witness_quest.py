"""Play the full flagship twice with different communication choices."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.quests.witness_quest import PRESSURE_LINKS, STAGES, TITLE, pressure_link


def command(game, action, contains=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert contains in out.getvalue(), (action, out.getvalue())
    return out.getvalue()


def walk(game, dest):
    plan = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
        terminal.LEGACY_AREAS, lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert plan is not None
    for step in plan:
        assert step.walking
        command(game, step.command)
    assert game.s['room'] == dest


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for route in ('public', 'private'):
        save = terminal.fresh()
        save['room'] = 'fd_wd_gate'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(route, save)
        game = terminal.Game(route)
        command(game, 'quest reeks', TITLE)
        walk(game, 'fd_ca_r11')
        command(game, 'zuid', 'op slot')
        assert game.s['room'] == 'fd_ca_r11'
        walk(game, STAGES[1].START)
        command(game, 'quest neem', 'Rond eerst')
        command(game, STAGES[1].sources[0].command, 'Vraag eerst')
        expected_money = 0

        for stage in STAGES:
            walk(game, stage.START)
            command(game, 'quest neem', stage.TITLE)
            command(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
            if stage.KEY == 'witness:pressure':
                required_link = pressure_link(game.s)
                rejected_link = next(link for link in PRESSURE_LINKS.values() if link != required_link)
                command(game, 'quest lees', required_link.location)
                walk(game, rejected_link.room)
                command(game, rejected_link.command, 'Hier is geen stuk')
                assert not stage.state(game.s).get('handover_read')
                walk(game, required_link.room)
                command(game, required_link.command, required_link.text)
                game = terminal.Game(route)
                command(game, 'quest journaal', required_link.text)
                walk(game, stage.START)
            command(game, 'quest inleveren', 'Geef eerst')
            for i, source in enumerate(stage.sources):
                walk(game, source.room or stage.START)
                command(game, source.command, source.text)
                if i == 0:
                    game = terminal.Game(route)
                    output = command(game, 'quest journaal', source.text)
                    assert stage.sources[1].text not in output
            walk(game, stage.START)
            command(game, 'quest antwoord onjuist', stage.feedback)
            expected = stage.result
            answer = stage.answers[0]
            if route == 'private' and stage.KEY == 'witness:resolution':
                alternatives, expected = stage.alternatives[0]
                answer = alternatives[0]
            if route == 'public' and stage.KEY == 'witness:consent':
                alternatives, expected = stage.alternatives[0]
                answer = alternatives[0]
            verb = 'stuur' if stage.KEY == 'witness:consent' else 'antwoord'
            command(game, f'quest {verb} {answer}', expected)
            paid_out = command(game, 'quest inleveren', expected)
            if stage is STAGES[-1]:
                assert 'bijzondere beloning: het griffierszegel' in paid_out.lower() and '\nBijzondere beloning: ' in '\n' + paid_out
            expected_money += stage.reward
            assert purse.purse_value(game.s['foundation']) == expected_money
            game = terminal.Game(route)
            command(game, 'quest inleveren', expected)
            command(game, 'onderzoek ' + stage.outcome_fixture, expected)
            assert purse.purse_value(game.s['foundation']) == expected_money

        command(game, 'verzameling griffiersbewijs',
                'Het openbare bericht is anoniem' if route == 'public' else 'Het onjuiste bord is weggehaald')
        walk(game, 'witness_sm_desk')
        command(game, 'praat esra over het griffiersbewijs', 'verblijfplaats verwijs ik naar de griffier')
        walk(game, 'witness_ca_board')
        command(game, 'onderzoek het publicatieblad', expected)
        journal = command(game, 'quest journaal', expected)
        assert all(stage.TITLE in journal for stage in STAGES)
        with patch('builtins.input', return_value='Een oefenconcept dat niet in de save mag staan.'):
            outcome = command(game, 'quest schrijf', 'Zelfcheck')
        assert 'Voorbeeld:' in outcome
        assert 'niet opgeslagen' in outcome
        assert 'oefenconcept' not in repr(terminal.load(route))
        assert len(game.s['foundation']['learning_evidence']) == 6
        assert not game.s['foundation']['journeys']
        print(f'PASS: {route} disposition, saved case journal and six one-time hand-ins')
