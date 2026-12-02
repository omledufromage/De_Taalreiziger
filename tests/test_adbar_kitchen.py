"""Exercise both group meal plans and the independent paid counter."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger.quests import adbar_kitchen as quest
from taalreiziger.engine import foundation
from taalreiziger import terminal


def run(game, action, expected):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    text = out.getvalue()
    assert expected in text, (action, text)
    return text


request, plan, handover = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, choice, booking, answer, other, result, model, order in (
        ('loket', 'late loket zelf afhalen', quest.WINDOW, quest.WINDOW_REPLIES, quest.TABLE_REPLIES,
         quest.WINDOW_MESSAGE, 'Toon de reserveringskaart.', 'groentesoep'),
        ('tafel', 'zijtafel bezorgen', quest.TABLE, quest.TABLE_REPLIES, quest.WINDOW_REPLIES,
         quest.TABLE_MESSAGE, 'Eén ploeglid tekent bij ontvangst voor iedereen.', 'gerstpap'),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_ca_shared_landing'
        save['foundation']['purse'] = purse.from_legacy(0)
        save['wilderness']['hunger'] = 58
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest reeks citadel adbar', quest.TITLE)
        run(game, 'quest route ' + quest.TITLE, request.TITLE)
        run(game, 'o', 'Het maaltijdenloket')
        run(game, 'n', 'De werktafel')
        run(game, 'quest neem', 'Op slot')
        run(game, 'o', 'Het loket voor losse porties')
        menu = ' '.join(run(game, 'prijzen', 'PRIJSLIJST').split())
        assert 'de groentesoep 5 ks' in menu
        assert 'de gerstpap 7 ks' in menu and 'het brood' not in menu
        run(game, 'koop ' + order, 'niet genoeg geld')
        run(game, 'n', 'De uitgifte')
        run(game, 'o', 'Het late afhaalloket')
        run(game, 'w', 'De uitgifte')
        run(game, 'w', 'De boodschappentafel')
        run(game, 'n', 'De gang met het ploegbord')
        run(game, 'onderzoek ploegbord', 'nog geen nieuw bericht')
        run(game, 'n', 'De bank bij de kleine deur')
        run(game, 'o', 'Het bordes voor de eetzaal')
        run(game, 'o', 'Het maaltijdenloket')
        run(game, 'quest neem', request.TITLE)
        run(game, 'bekijk drika', 'grijze sjaal')
        run(game, 'praat drika over het avondeten', 'gereserveerd')
        run(game, 'quest antwoord 6 late ploeg', 'Lees eerst beide bronnen')
        run(game, 'o', 'De etikettenplank')
        run(game, 'onderzoek etiketvoorbeeld', 'Bevestigd')
        run(game, 'w', 'Het maaltijdenloket')
        run(game, 'quest antwoord 6 late ploeg', 'Lees eerst beide bronnen')
        run(game, 'w', 'Het bordes voor de eetzaal')
        run(game, 'n', 'De gemeenschappelijke eetzaal')
        run(game, 'onderzoek reserveringslabels', 'vier kommen')
        run(game, 'z', 'Het bordes voor de eetzaal')
        run(game, 'o', 'Het maaltijdenloket')
        run(game, 'quest antwoord 4 bezoekers', request.feedback)
        run(game, 'quest inleveren', 'Geef eerst een antwoord')
        assert purse.purse_value(game.s['foundation']) == 0
        run(game, 'quest antwoord 6 voor de late ploeg', request.result)
        run(game, 'quest inleveren', request.result)
        run(game, 'n', 'De werktafel')
        run(game, 'quest neem', plan.TITLE)
        run(game, 'bekijk joris', 'rode draad')
        run(game, 'praat joris over het late loket', 'zijtafel')
        run(game, 'w', 'Het kaartenrek')
        run(game, 'onderzoek de bereikbaarheidskaart', 'Daar haalt de ploeg zelf af')
        run(game, 'o', 'De werktafel')
        run(game, 'quest antwoord zijtafel zelf afhalen', plan.feedback)
        run(game, 'quest antwoord ' + choice, booking)
        run(game, 'quest inleveren', booking)
        game = terminal.Game(slot)
        run(game, 'n', 'De boodschappentafel')
        run(game, 'quest neem', handover.TITLE)
        reply = run(game, 'onderzoek het keukenbericht', handover.updates[booking][0])
        assert all(source[0] not in reply for key, source in handover.updates.items() if key != booking)
        run(game, 'w', 'De wachtbank')
        run(game, 'onderzoek de overdrachtskaart', 'Een tijdvak met een einduur')
        run(game, 'o', 'De boodschappentafel')
        run(game, 'quest antwoord ' + other[0], handover.wrong_branch_feedback)
        run(game, 'quest antwoord ' + answer[1], result)
        before = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn eigen bericht.'):
            run(game, 'quest schrijf', model)
        assert game.s == terminal.load(slot) == before
        run(game, 'quest inleveren', result)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', result)
        run(game, 'n', 'De gang met het ploegbord')
        run(game, 'bekijk het ploegbord', result)
        run(game, 'z', 'De boodschappentafel')
        run(game, 'o', 'De uitgifte')
        run(game, 'z', 'Het loket voor losse porties')
        run(game, 'bekijk rina', 'koperen armbandje')
        run(game, 'koop brood', 'staat niet op de prijslijst')
        run(game, 'eet ' + order, 'Je hebt geen ' + order)
        item = foundation.KITCHEN_MENU[order]
        coins = sum(stage.reward for stage in quest.STAGES)
        run(game, 'koop de ' + order, f'voor {item["price"]} koperstukken')
        run(game, 'verkoop ' + order, 'worden niet teruggekocht')
        game = terminal.Game(slot)
        assert game.s['foundation']['goods'][order] == 1
        hunger = game.s['wilderness']['hunger']
        run(game, 'eet de ' + order, 'Je hebt minder honger')
        assert game.s['wilderness']['hunger'] == max(0, hunger - item['relief'])
        assert game.s['foundation']['goods'][order] == 0
        assert purse.purse_value(game.s['foundation']) == coins - item['price']
        assert len(game.s['foundation']['learning_evidence']) == 3
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot}, separate group plan and purchase, branch-specific notice, reload and consumption')

assert all(item not in foundation.market_items('fd_ca_r05') for item in foundation.KITCHEN_MENU)
