"""Check beginner orientation, both changed notices and the visitor arrangement."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import neighbourhood_lesson as quest
from taalreiziger import terminal


def run(game, action, expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(action), action
    result = output.getvalue()
    assert expected in result, (action, result)
    return result


arrival, activity, update, guest = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, choice, enrolled, own, other, updated in (
        ('lees', 'lezen het boek', quest.READ, quest.READ_REPLIES, quest.DRAW_REPLIES, quest.READ_UPDATE),
        ('teken', 'tekenen het potlood', quest.DRAW, quest.DRAW_REPLIES, quest.READ_REPLIES, quest.DRAW_UPDATE),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_nw_ext05'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest route ' + quest.TITLE, arrival.TITLE)
        run(game, 'z', 'Het bord voor bezoekers')
        run(game, 'onderzoek bezoekerskaart', 'nog geen nieuwe bezoekerskaart')
        run(game, 'n', 'De kleine stadsbibliotheek')
        run(game, 'n', 'Het onthaal voor buurtlessen')
        run(game, 'quest neem', '[A1]')
        run(game, 'bekijk mila', 'blauwe mantel')
        run(game, 'praat mila over haar eerste les', 'Ik ken Lotte nog niet')
        run(game, 'quest antwoord lotte bank', 'Lees eerst')
        run(game, 'n', 'De hoek met het wachtbankbord')
        run(game, 'onderzoek wachtbankbord', 'Korte aanwijzing')
        run(game, 'z', 'Het onthaal')
        run(game, 'quest antwoord lotte bank', 'Lees eerst')
        run(game, 'z', 'De kleine stadsbibliotheek')
        run(game, 'onderzoek startbord', 'Finn wacht bij de deur')
        run(game, 'n', 'Het onthaal')
        run(game, 'quest antwoord finn deur', arrival.feedback)
        run(game, 'quest antwoord lotte bij de bank', arrival.result)
        run(game, 'quest inleveren', arrival.result)
        run(game, 'w', 'De keuzetafel')
        run(game, 'quest neem', '[A1]')
        run(game, 'bekijk lotte', 'gele doek')
        run(game, 'praat lotte over de les', 'kan lezen of tekenen')
        run(game, 'w', 'De kast')
        run(game, 'onderzoek activiteitenkaart', 'gebruik een potlood')
        run(game, 'n', 'De leeszaal')
        run(game, 'onderzoek leesboek', 'korte zinnen')
        run(game, 'z', 'De kast')
        run(game, 'o', 'De keuzetafel')
        run(game, 'quest antwoord lezen potlood', activity.feedback)
        run(game, 'quest antwoord ' + choice, enrolled)
        run(game, 'quest inleveren', enrolled)
        game = terminal.Game(slot)
        run(game, 'z', 'De berichttafel')
        run(game, 'quest neem', '[A2]')
        source = run(game, 'onderzoek het laatste briefje', update.updates[enrolled][0])
        assert all(row[0] not in source for key, row in update.updates.items() if key != enrolled)
        run(game, 'w', 'De plank')
        run(game, 'onderzoek leeswijzer', 'Het eerste uur')
        run(game, 'w', 'Het kleine tekenatelier')
        run(game, 'onderzoek tekenblad', 'twee lijnen')
        run(game, 'o', 'De plank')
        run(game, 'o', 'De berichttafel')
        run(game, 'quest antwoord ' + other[0], update.wrong_branch_feedback)
        run(game, 'quest antwoord ' + own[1], updated)
        snapshot = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn korte bericht.'):
            run(game, 'quest schrijf', 'elf uur' if slot == 'lees' else 'drie uur')
        assert game.s == terminal.load(slot) == snapshot
        run(game, 'quest inleveren', updated)
        run(game, 'z', 'Het bezoekersloket')
        run(game, 'quest neem', '[B1]')
        run(game, 'praat mila over de buur', 'alleen kijken')
        run(game, 'z', 'De leestafel')
        run(game, 'onderzoek bezoekersafspraak', 'op de bezoekersbank')
        run(game, 'n', 'Het bezoekersloket')
        run(game, 'quest antwoord plaats afstaan inschrijven', guest.feedback)
        run(game, 'quest antwoord bank kijken niet inschrijven', guest.result)
        run(game, 'quest inleveren', guest.result)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', guest.result)
        run(game, 'o', 'Het bord voor bezoekers')
        public = run(game, 'onderzoek bezoekerskaart', quest.VISITOR_NOTICE)
        assert 'Mila' not in public
        run(game, 'o', 'De bezoekersbank')
        run(game, 'onderzoek bezoekersbank', 'naar de les kijken')
        run(game, 'w', 'Het bord')
        run(game, 'n', 'De kleine stadsbibliotheek')
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in quest.STAGES)
        assert len(game.s['foundation']['learning_evidence']) == 4
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot}, beginner sources, matching change, private draft and public visitor rule')
