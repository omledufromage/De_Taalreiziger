"""Play both apprentice shifts, including the different reports and final references."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import sailmakers_trial as quest
from taalreiziger import terminal

assert all(room["district"] == "fd_bg_tweede_oever" for room in terminal.ROOMS.values()
           if room["id"].startswith("bg_trial_"))


def run(game, command, fragment):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    result = output.getvalue()
    assert fragment in result, (command, result)
    return result


entry, shift, limits, reference = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, reply, confirmed, own, other, result, model in (
        ('ochtend', 'ochtend voorraad tellen', quest.MORNING,
         quest.MORNING_REPLIES, quest.AFTERNOON_REPLIES, quest.COUNTED, 'twee verschillen'),
        ('middag', 'middag stroken meten', quest.AFTERNOON,
         quest.AFTERNOON_REPLIES, quest.MORNING_REPLIES, quest.MEASURED, 'op een kaart voor de ploegbaas'),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_bg_stall_square'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest reeks ' + quest.TITLE, entry.TITLE)
        run(game, 'quest route ' + quest.TITLE, entry.TITLE)
        run(game, 'w', 'De ontvangstbank')
        run(game, 'w', 'Het afsprakenloket')
        run(game, 'quest neem', 'Op slot')
        run(game, 'z', 'De roosternis')
        run(game, 'o', 'De wachtstrook')
        run(game, 'n', 'De boog')
        run(game, 'o', 'Het aanmeldloket')
        run(game, 'quest neem', '[A1]')
        run(game, 'bekijk elin', 'gele omslagdoek')
        run(game, 'praat elin over haar bezoek', 'Ik breng niets mee')
        run(game, 'quest antwoord noorddeur', 'Lees eerst')
        run(game, 'w', 'De boog')
        run(game, 'onderzoek het ingangsbord', 'Zuiddeur')
        run(game, 'o', 'Het aanmeldloket')
        run(game, 'quest antwoord zuiddeur', entry.feedback)
        run(game, 'quest antwoord de noorddeur', entry.result)
        run(game, 'quest inleveren', entry.result)
        run(game, 'w', 'De boog')
        run(game, 'n', 'De ontvangstbank')
        run(game, 'w', 'Het afsprakenloket')
        run(game, 'quest neem', '[A2]')
        run(game, 'bekijk adriaan', 'ringen')
        run(game, 'praat adriaan over de proefdag', 'negen tot elf')
        run(game, 'z', 'De roosternis')
        run(game, 'onderzoek het proefrooster', 'al is ingeschreven')
        game = terminal.Game(slot)
        run(game, 'n', 'Het afsprakenloket')
        run(game, 'quest antwoord ochtend meten', shift.feedback)
        run(game, 'quest antwoord ' + reply, confirmed)
        run(game, 'quest inleveren', confirmed)
        run(game, 'onderzoek afsprakenkaart', confirmed)
        run(game, 'w', 'De hoek van de ploegbaas')
        run(game, 'quest neem', '[B1]')
        run(game, 'bekijk mora', 'krijtlijn')
        run(game, 'praat mora over een extra vraag', 'nog maar een vraag')
        run(game, 'n', 'De zeilbank')
        run(game, 'onderzoek taakafspraak', 'vraagt een nieuwe afspraak')
        run(game, 'z', 'De hoek')
        run(game, 'quest antwoord alles afzeggen', limits.feedback)
        run(game, 'quest antwoord laden bevestigen', limits.feedback)
        run(game, 'quest antwoord proefdag behouden laden weigeren', limits.result)
        run(game, 'quest inleveren', limits.result)
        run(game, 'onderzoek ploegbericht', 'vaste ploeg')
        run(game, 'w', 'Het referentieloket')
        run(game, 'quest neem', '[B2]')
        report = run(game, 'onderzoek het proefverslag', reference.updates[confirmed][0])
        assert all(row[0] not in report for key, row in reference.updates.items() if key != confirmed)
        run(game, 'quest antwoord ' + own[0], 'Lees eerst')
        run(game, 'z', 'De kastenrij')
        run(game, 'onderzoek de richtlijn', 'welke taak Elin zelf')
        game = terminal.Game(slot)
        run(game, 'n', 'Het referentieloket')
        run(game, 'quest antwoord ' + other[1], reference.wrong_branch_feedback)
        run(game, 'quest antwoord snijwerk goedgekeurd', reference.feedback)
        run(game, 'quest antwoord ' + own[1], result)
        snapshot = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn privéconcept.'):
            run(game, 'quest schrijf', model)
        assert terminal.load(slot) == game.s == snapshot
        run(game, 'w', 'De verzendnis')
        run(game, 'onderzoek verzendregister', 'nog geen referentie')
        run(game, 'o', 'Het referentieloket')
        run(game, 'quest inleveren', result)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', result)
        run(game, 'w', 'De verzendnis')
        run(game, 'bekijk het verzendregister', result)
        run(game, 'n', 'De nis van de letterschilder')
        assert purse.purse_value(game.s['foundation']) == sum(step.reward for step in quest.STAGES)
        assert len(game.s['foundation']['learning_evidence']) == 4
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot} trial, work limits, branch-specific source and saved reference')
