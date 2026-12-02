"""Exercise both lessons and nearby legacy gateways through terminal commands."""
from contextlib import redirect_stdout
from io import StringIO
from random import Random
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import library_recommendation as library
from taalreiziger.quests import museum_visit as museum
from taalreiziger import terminal


def command(game, *lines):
    output = StringIO()
    with redirect_stdout(output):
        for line in lines:
            assert game.run(line)
    return output.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_gate'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('learning', save)
    g = terminal.Game('learning')

    command(g, 'zuid', 'west')
    assert g.s['room'] == museum.START
    assert museum.TITLE + ' [A2]' in command(g, 'quest aanbod')
    feedback = museum.CONTENT.feedback
    plan = museum.plan_text(museum.LEGACY_PLAN)
    wrong = museum.plan_text([[4, 10, False], [6, 14, False]])
    with patch.object(museum, 'RANDOM', Random(2)):  # seed 2 draws scenario s1 (groups of six and four)
        command(g, 'onderzoek bezoekbord', 'quest neem')
    assert museum.state(g.s)['scenario'] == 's1'
    missing = command(g, 'quest plan')
    assert feedback('read_sources') in missing and feedback('read_sources_again') in missing
    command(g, 'onderzoek het bezoekbord', 'zuid')
    assert 'groep van zes' in command(g, 'praat ivo over groepsbezoek')
    assert feedback('wrong_room') in command(g, 'quest plan')
    command(g, 'ga leerwereld 29')
    assert g.s['room'] == 'r28_0_0'
    command(g, 'ga terug naar de instelling')
    assert g.s['room'] == museum.GALLERY
    command(g, 'noord')
    assert feedback('interview_need_plan') in command(g, 'quest inleveren')
    # Ada's interview: the morning group, its booking, the afternoon group, its booking (groups swapped here).
    assert wrong in command(g, 'quest plan', 'quest antwoord vier', 'quest antwoord nee', 'quest antwoord zes',
                            'quest antwoord nee')
    handed_in = command(g, 'quest inleveren')
    assert feedback('handin_wrong') in handed_in and feedback('need_request') in handed_in
    assert purse.purse_value(g.s['foundation']) == 0
    assert 'request' not in museum.state(g.s) and wrong in command(g, 'onderzoek bezoekbord')
    command(g, 'zuid', 'praat ivo over groepsbezoek', 'noord')
    assert plan in command(g, 'quest plan', 'quest antwoord 6', 'quest antwoord nee', 'quest antwoord 4',
                           'quest antwoord ja')
    assert 'Bezoekersplanning' not in command(g, 'onderzoek bezoekbord')
    g = terminal.Game('learning')
    command(g, 'quest inleveren', 'quest inleveren')
    assert museum.CONTENT.text('planning_display', notice=museum.NOTICE, plan=plan) in command(g, 'onderzoek bezoekbord')

    command(g, 'oost', 'oost')
    assert g.s['room'] == library.START
    command(g, 'ga leerwereld 24')
    assert g.s['room'] == 'r23_0_0'
    command(g, 'ga terug naar de instelling')
    assert g.s['room'] == library.START
    assert library.TITLE + ' [B1]' in command(g, 'quest aanbod')
    command(g, 'quest neem', 'praat noor over leeskring')
    assert 'Lees de fragmenten' in command(g, 'quest raad 1 herstel')
    command(g, 'zuid')
    assert 'FICTIEVE VERHALEN' in command(g, 'onderzoek leesfragmenten')
    assert 'Bespreek' in command(g, 'quest raad 1 herstel')
    command(g, 'noord')
    for answer in ('3 sluiting', '1 sluiting'):
        assert 'hoe het verhaal uiteindelijk afloopt' in command(g, 'quest raad ' + answer)
    assert 'eerst een passend advies' in command(g, 'quest inleveren')
    assert purse.purse_value(g.s['foundation']) == museum.REWARD
    assert library.MODEL in command(g, 'quest raad licht op de trap herstel')
    assert library.MODEL not in command(g, 'onderzoek leesadvies')
    g = terminal.Game('learning')
    command(g, 'quest inleveren')
    g = terminal.Game('learning')
    command(g, 'quest inleveren')
    assert library.MODEL in command(g, 'onderzoek leesadvies')
    assert purse.purse_value(g.s['foundation']) == museum.REWARD + library.REWARD
    assert g.s['foundation']['profession_xp']['geleerde'] == 2
    assert [(e['task'], e['attempts']) for e in g.s['foundation']['learning_evidence']] == [
        (museum.KEY, 2), (library.KEY, 3),
    ]

print('PASS: both institutional lessons, tracked levels, source and reply checks, two archive returns, publication and one-time rewards after reload')
