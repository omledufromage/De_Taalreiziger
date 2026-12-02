"""Complete both Waterdeep allocation outcomes using the terminal commands."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import market_allocation as quest
from taalreiziger import terminal


def run(game, action, expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(action), action
    result = output.getvalue()
    assert expected in result, (action, result)
    return result


receipt, plan = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, reply, allocation, model in (
        ('school', 'handelsschool 8', quest.SCHOOL, 'De school kan vandaag acht vellen ophalen.'),
        ('split', 'werktafel 3 boekbinder 5', quest.SPLIT, 'De boekbinder kan vijf vellen ophalen'),
    ):
        started = perf_counter()
        save = terminal.fresh()
        save['room'] = 'fd_wd_ext01'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest reeks waterdeep', quest.TITLE)
        run(game, 'quest route ' + quest.TITLE, receipt.TITLE)
        run(game, 'n', 'Het ontvangstloket voor papier')
        run(game, 'n', 'Het verdeelloket voor papier')
        run(game, 'quest neem', 'Op slot')
        run(game, 'o', 'De afhaalpoort')
        run(game, 'onderzoek het afhaalbord', 'nog geen afhaalplan')
        run(game, 'o', 'De binnenplaats van de rijhuizen')
        run(game, 'w', 'De afhaalpoort')
        run(game, 'w', 'Het verdeelloket voor papier')
        run(game, 'z', 'Het ontvangstloket voor papier')
        run(game, 'quest neem', receipt.TITLE)
        run(game, 'quest antwoord 8 4', 'Lees eerst beide bronnen')
        run(game, 'z', 'Het kantoor voor zeetransport')
        run(game, 'onderzoek ontvangstbon', 'Gelost: twaalf vellen.')
        run(game, 'n', 'Het ontvangstloket voor papier')
        run(game, 'o', 'De droogtafel bij de kade')
        run(game, 'bekijk de controlekaart', 'vier vellen hebben natte randen.')
        run(game, 'w', 'Het ontvangstloket voor papier')
        run(game, 'quest antwoord 12 0', receipt.feedback)
        run(game, 'quest inleveren', 'Geef eerst een antwoord')
        assert purse.purse_value(game.s['foundation']) == 0
        assert not game.s['foundation']['learning_evidence']
        run(game, 'quest antwoord 8 naar de markt 4 apart', receipt.result)
        run(game, 'quest inleveren', receipt.result)
        run(game, 'onderzoek partijnotitie', receipt.result)
        run(game, 'n', 'Het verdeelloket voor papier')
        run(game, 'bekijk roza', 'inkt op haar vingers')
        run(game, 'quest neem', plan.TITLE)
        run(game, 'praat roza over voorrang', 'twee kleinere aanvragen')
        run(game, 'quest antwoord ' + reply, 'Lees eerst beide bronnen')
        run(game, 'o', 'De afhaalpoort')
        run(game, 'onderzoek de afhaallijst', 'acht vellen tegelijk')
        game = terminal.Game(slot)
        run(game, 'w', 'Het verdeelloket voor papier')
        run(game, 'quest antwoord school 12', plan.feedback)
        run(game, 'quest antwoord boekbinder 3 werktafel 5', plan.feedback)
        run(game, 'quest antwoord ' + reply, allocation)
        before_draft = deepcopy(game.s)
        run(game, 'quest woorden', 'voorrang geven')
        with patch('builtins.input', return_value='Mijn tekst voor de klant'):
            run(game, 'quest schrijf', model)
        assert game.s == before_draft
        run(game, 'o', 'De afhaalpoort')
        run(game, 'onderzoek afhaalbord', 'nog geen afhaalplan')
        run(game, 'w', 'Het verdeelloket voor papier')
        run(game, 'quest inleveren', allocation)
        game = terminal.Game(slot)
        run(game, 'onderzoek verdeelkaart', allocation)
        run(game, 'quest inleveren', allocation)
        run(game, 'o', 'De afhaalpoort')
        announcement = run(game, 'bekijk het afhaalbord', allocation)
        run(game, 'o', 'De binnenplaats van de rijhuizen')
        run(game, 'onderzoek het marktbericht', allocation)
        assert (quest.SPLIT if allocation == quest.SCHOOL else quest.SCHOOL) not in announcement
        assert purse.purse_value(game.s['foundation']) == receipt.reward + plan.reward
        assert len(game.s['foundation']['learning_evidence']) == 2
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot} allocation, source gates, writing and persisted board ({perf_counter() - started:.2f} s scripted)')
