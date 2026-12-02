"""Tour the survey annex and verify its two decisions through the terminal."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import listening_survey as quest
from taalreiziger import terminal

assert all(room["district"] == "fd_sm_tweede_oever" for room in terminal.ROOMS.values()
           if room["id"].startswith("sm_survey_"))


def run(game, command, expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    assert expected in text, (command, text)
    return text


count, compare, publish = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, answer, ending, model in (
        ('bulletin', 'cijfers onder voorbehoud', quest.BULLETIN, 'kan worden toegeschreven'),
        ('hold', 'uitstel dezelfde uitdeling', quest.HOLD, 'bij aankomst op beide dagen'),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_sm_public_reading'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest reeks silverymoon', quest.TITLE)
        run(game, 'quest route ' + quest.TITLE, count.TITLE)
        run(game, 'w', 'Het enquêteloket')
        run(game, 'n', 'De vergelijkingskamer')
        run(game, 'quest neem', 'Op slot')
        run(game, 'n', 'De redactie')
        run(game, 'quest neem', 'Op slot')
        run(game, 'n', 'De doorgang met het enquêtebord')
        run(game, 'onderzoek het enquêtebord', 'nog geen bericht')
        run(game, 'o', 'De bank bij het prikbord')
        run(game, 'w', 'De doorgang')
        run(game, 'z', 'De redactie')
        run(game, 'z', 'De vergelijkingskamer')
        run(game, 'z', 'Het enquêteloket')
        run(game, 'quest neem', count.TITLE)
        run(game, 'onderzoek de telfiche', 'Dat zie je hier niet')
        run(game, 'bekijk ile', 'blauwe mouwbeschermer')
        run(game, 'praat ile over de vragen', 'achttien')
        run(game, 'quest antwoord 7 van 12', 'Lees eerst beide bronnen')
        run(game, 'w', 'De sorteertafel')
        run(game, 'onderzoek het verdeellatje', 'twee stapels')
        run(game, 'o', 'Het enquêteloket')
        run(game, 'quest antwoord 7 van 12', 'Lees eerst')
        run(game, 'o', 'De zaal voor korte verhalen')
        run(game, 'onderzoek de telfiche', 'zeven formulieren')
        run(game, 'w', 'Het enquêteloket')
        run(game, 'quest antwoord 7 op 18', count.feedback)
        run(game, 'quest inleveren', 'Geef eerst een antwoord')
        assert purse.purse_value(game.s['foundation']) == 0
        assert not game.s['foundation']['learning_evidence']
        run(game, 'quest antwoord 7 op 12', count.result)
        run(game, 'quest inleveren', count.result)
        run(game, 'onderzoek telnotitie', count.result)
        run(game, 'n', 'De vergelijkingskamer')
        run(game, 'quest neem', compare.TITLE)
        run(game, 'onderzoek de tweede telling', 'tien formulieren')
        run(game, 'w', 'De gespreksbank')
        run(game, 'bekijk samira', 'krijtstreepje')
        run(game, 'praat samira over de vergelijking', 'tot het einde bleven')
        game = terminal.Game(slot)
        run(game, 'o', 'De vergelijkingskamer')
        run(game, 'quest antwoord scherm bewezen', compare.feedback)
        run(game, 'quest antwoord minder meldingen oorzaak onbekend', compare.result)
        run(game, 'quest inleveren', compare.result)
        run(game, 'onderzoek methodenotitie', compare.result)
        run(game, 'n', 'De redactie')
        run(game, 'quest neem', '[C1]')
        run(game, 'bekijk bente', 'vergrootglas')
        run(game, 'praat bente over bekendmaken', 'individuele citaten')
        run(game, 'quest antwoord ' + answer, 'Lees eerst beide bronnen')
        run(game, 'w', 'De archieftafel')
        run(game, 'onderzoek het meetvoorstel', 'in hetzelfde uur')
        run(game, 'o', 'De redactie')
        run(game, 'quest antwoord cijfers met citaten', publish.feedback)
        run(game, 'quest antwoord ' + answer, ending)
        game = terminal.Game(slot)
        snapshot = deepcopy(game.s)
        run(game, 'quest woorden', 'onder voorbehoud')
        with patch('builtins.input', return_value='Mijn privéversie voor de bezoekers.'):
            run(game, 'quest schrijf', model)
        assert game.s == snapshot == terminal.load(slot)
        run(game, 'quest inleveren', ending)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', ending)
        run(game, 'n', 'De doorgang met het enquêtebord')
        publication = run(game, 'bekijk enquêtebord', ending)
        assert (quest.HOLD if ending == quest.BULLETIN else quest.BULLETIN) not in publication
        assert len(game.s['foundation']['learning_evidence']) == 3
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in quest.STAGES)
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot}, survey denominator, causal inference, matching report and persistent public notice')
