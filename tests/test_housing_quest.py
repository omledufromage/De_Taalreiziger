"""The two booked windows produce different mails and surviving decisions."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import housing_quest as q
from taalreiziger import terminal


def command(game, action, fragment=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert fragment in out.getvalue(), (action, out.getvalue())
    return out.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for booking, correction, wrong, mail in (
        ('dinsdag 9-11', 'woensdag 9-11', 'donderdag 15-17', q.UPDATES[q.MORNING][0]),
        ('dinsdag 15-17', 'donderdag 15-17', 'woensdag 9-11', q.UPDATES[q.AFTERNOON][0]),
    ):
        slot = correction.split()[0]
        save = terminal.fresh()
        save['room'] = 'fd_wd_modern_studio'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        command(game, 'quest reeks', q.TITLE)
        for stage in q.STAGES:
            command(game, 'west')
            assert game.s['room'] == stage.START
            command(game, 'quest neem', stage.TITLE)
            command(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
            first, second = stage.sources
            source_text = command(game, first.command, first.text)
            command(game, 'noord')
            command(game, second.command, second.text)
            game = terminal.Game(slot)
            command(game, 'zuid')
            answer = stage.answers[0]
            expected = stage.result
            if stage.KEY == 'housing:book':
                answer = booking
                expected = q.MORNING if '9-11' in booking else q.AFTERNOON
            elif stage.KEY == 'housing:update':
                assert mail in source_text
                assert all(text not in source_text for text, _ in q.UPDATES.values() if text != mail)
                command(game, 'quest antwoord ' + wrong, 'voor de andere afspraak')
                command(game, 'quest inleveren', 'Geef eerst')
                answer = correction
                if correction.startswith('donderdag'):
                    expected = stage.alternatives[0][1]
            command(game, 'quest antwoord ' + answer, expected)
            paid_out = command(game, 'quest inleveren', expected)
            if stage is q.STAGES[-1]:
                assert 'bijzondere beloning: de reizigersrugzak' in paid_out.lower() and '\nBijzondere beloning: ' in '\n' + paid_out
            game = terminal.Game(slot)
            command(game, 'onderzoek ' + stage.outcome_fixture, expected)
            command(game, 'quest inleveren', expected)
        booking_outcome = 'woensdag van 09.00 tot 11.00 uur' if '9-11' in booking else 'donderdag van 15.00 tot 17.00 uur'
        command(game, 'verzameling onderhoudsmap', booking_outcome)
        command(game, 'onderzoek het opvolgkaartje', 'Opvolgkaartje')
        assert len(game.s['foundation']['learning_evidence']) == 5
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in q.STAGES)
        assert not game.s['foundation']['journeys']
print('PASS: contemporary housing practice, two timelines, invalid opposite branch and saved outcomes')
