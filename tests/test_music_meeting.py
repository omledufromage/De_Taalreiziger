"""A booked room changes the actual message and the contents of each record."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import music_meeting as m
from taalreiziger import terminal


def command(game, action, fragment=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    result = out.getvalue()
    assert fragment in result, (action, result)
    return result


def walk(game, dest):
    plan = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
                                      terminal.LEGACY_AREAS, lambda a, b: False)
    for step in plan:
        assert step.walking
        command(game, step.command)
    assert game.s['room'] == dest


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for place, response, wrong, record in (
        ('zaal vroeger','zaal 17.15','binnenplaats 17.45',m.ROOM),
        ('binnenplaats bezorger','binnenplaats 17.45','zaal 17.15',m.COURT),
    ):
        slot = place.split()[0]
        save = terminal.fresh()
        save['room'] = 'fd_sm_music_rehearsal'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        for stage in m.STAGES:
            walk(game, stage.START)
            command(game, 'quest neem', stage.TITLE)
            command(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
            original = deepcopy(game.s)
            save_bytes = (Path(tmp) / (slot + '.json')).read_bytes()
            glossary = command(game, 'quest woorden', stage.writing.vocabulary[0][0])
            assert '17.' not in glossary
            with patch('builtins.input', side_effect=AssertionError('draft opened early')):
                command(game, 'quest schrijf', 'controleer je antwoord')
            assert game.s == original
            assert (Path(tmp) / (slot + '.json')).read_bytes() == save_bytes
            for source in stage.sources:
                walk(game, source.room or stage.START)
                result = command(game, source.command, source.text)
                if stage.KEY == 'rehearsal:update' and source.room == '':
                    assert m.UPDATES[record][0] in result
            game = terminal.Game(slot)
            walk(game, stage.START)
            answer, expected = stage.answers[0], stage.result
            if stage.KEY == 'rehearsal:venue':
                answer, expected = place, record
            if stage.KEY == 'rehearsal:update':
                command(game, 'quest antwoord ' + wrong, 'andere repetitieplek')
                command(game, 'quest inleveren', 'Geef eerst')
                answer, expected = response, m.UPDATES[record][2]
            feedback = command(game, 'quest antwoord ' + answer, expected)
            assert 'Voorbeeld' not in feedback and 'Typ schrijf' in feedback
            original = deepcopy(game.s)
            save_bytes = (Path(tmp) / (slot + '.json')).read_bytes()
            with patch('builtins.input', return_value=''):
                assert 'Voorbeeld' not in command(game, 'quest schrijf', stage.writing.prompt)
            with patch('builtins.input', side_effect=EOFError):
                assert 'Voorbeeld' not in command(game, 'quest schrijf')
            with patch('builtins.input', return_value='Mijn unieke oefentekst'):
                review = command(game, 'schrijf', 'Zelfcheck')
                assert review.index(stage.writing.prompt) < review.index('Voorbeeld')
                if stage.KEY in {'rehearsal:update', 'rehearsal:announce'}:
                    assert ('17.15' if record == m.ROOM else '17.45') in review
                    assert ('17.45' if record == m.ROOM else '17.15') not in review
                assert 'Mijn unieke oefentekst' not in review
            assert game.s == original
            assert (Path(tmp) / (slot + '.json')).read_bytes() == save_bytes
            command(game, 'quest inleveren', expected)
            game = terminal.Game(slot)
            command(game, 'onderzoek ' + stage.outcome_fixture, expected)
            command(game, 'quest inleveren', expected)
            command(game, 'quest lees', 'schrijf')
            with patch('builtins.input', return_value='Een tweede poging'):
                command(game, 'quest schrijf', 'Zelfcheck')
        public = command(game, 'onderzoek het publieksbord', '19 uur')
        assert '17.' not in public
        assert '19 uur' not in command(game, 'onderzoek de deelnemersbrief', m.UPDATES[record][2])
        assert not game.s['foundation']['journeys']
        assert len(game.s['foundation']['learning_evidence']) == 4
        assert purse.purse_value(game.s['foundation']) == sum(s.reward for s in m.STAGES)
print('PASS: both rehearsal choices, corresponding update, separated audience notices and reload')
