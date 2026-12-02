"""Walk both repair dispatches, checking evidence, outputs and persistence."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import repair_record as quest
from taalreiziger import terminal


def command(game, action, expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(action)
    result = output.getvalue()
    assert expected in result, (action, result)
    return result


status, dispatch = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for recipient, answer, consequence in (
        ('conciërge', 'conciërge oost', quest.PORTER),
        ('herstelploeg', 'herstelploeg oostkant', quest.TEAM),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_nw_residents_desk'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(recipient, save)
        game = terminal.Game(recipient)
        command(game, 'quest reeks neverwinter', quest.TITLE)
        command(game, 'quest route ' + quest.TITLE, status.TITLE)
        command(game, 'z', 'Het loket voor meldingen')
        command(game, 'o', 'De beheerderskamer')
        command(game, 'bekijk els', 'sleutelbos')
        command(game, 'onderzoek het wijkbord', 'Oud bericht')
        command(game, 'onderzoek de opdrachtbrief', 'nog niet vrijgegeven')
        command(game, 'quest neem', 'Op slot')
        command(game, 'w', 'Het loket voor meldingen')
        command(game, 'quest neem', status.TITLE)
        command(game, 'quest inleveren', 'Geef eerst')
        command(game, 'onderzoek dossierblad', 'melding 81 afgesloten')
        command(game, 'onderzoek dossierblad', 'melding 81 afgesloten')
        command(game, 'quest antwoord 76 los', 'Lees eerst')
        command(game, 'z', 'De rand van de binnenplaats')
        command(game, 'bekijk het controlebriefje', 'De plank beweegt nog')
        command(game, 'n', 'Het loket voor meldingen')
        command(game, 'quest antwoord 81 vast', status.feedback)
        assert not game.s['foundation']['learning_evidence']
        command(game, 'quest antwoord 76 beweegt nog', status.result)
        command(game, 'quest inleveren', status.result)
        command(game, 'onderzoek de statuskaart', status.result)
        command(game, 'o', 'De beheerderskamer')
        command(game, 'quest neem', dispatch.TITLE)
        command(game, 'praat els over de sleutel', 'rechtstreeks bij de conciërge')
        command(game, 'quest antwoord ' + answer, 'Lees eerst')
        command(game, 'z', 'De postnis')
        command(game, 'onderzoek het werkrooster', 'oostkant')
        game = terminal.Game(recipient)
        command(game, 'n', 'De beheerderskamer')
        command(game, 'quest antwoord conciërge west', dispatch.feedback)
        command(game, 'quest antwoord ' + answer, consequence)
        before = deepcopy(game.s)
        command(game, 'quest woorden', 'opvolgen')
        with patch('builtins.input', return_value='Mijn conceptbericht'):
            draft = command(game, 'quest schrijf', 'Zelfcheck')
            assert recipient in draft and 'Mijn conceptbericht' not in draft
        assert game.s == before
        command(game, 'onderzoek de opdrachtbrief', 'nog niet vrijgegeven')
        command(game, 'quest inleveren', consequence)
        game = terminal.Game(recipient)
        notice = command(game, 'onderzoek wijkbord', quest.PUBLIC_NOTICE)
        assert recipient not in notice and 'Oud bericht' not in notice
        command(game, 'onderzoek opdrachtbrief', consequence)
        command(game, 'quest inleveren', consequence)
        assert purse.purse_value(game.s['foundation']) == status.reward + dispatch.reward
        assert len(game.s['foundation']['learning_evidence']) == 2
        assert not game.s['foundation']['journeys']
        command(game, 'w', 'Het loket voor meldingen')
        command(game, 'n', 'Het bewonersloket bij de werf')
print('PASS: two Neverwinter repair dispatches, source gating, corrected notices, walking, reload and one-time rewards')
