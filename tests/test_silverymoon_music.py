"""Play the Southbank route, loan and repair through the terminal commands."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger.quests import silverymoon_music as music
from taalreiziger import terminal


def command(game, action, phrase=None, room=None):
    result = StringIO()
    with redirect_stdout(result):
        assert game.run(action)
    output = result.getvalue()
    if phrase:
        assert phrase in output, (action, output)
    if room:
        assert game.s['room'] == room, (action, output)


rooms = {music.DESK, music.STOCK, music.CASES, music.PASSAGE, music.RETURN,
         music.WORKSHOP, music.COATS, music.REHEARSAL}
back = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for room in rooms:
    for direction, target in terminal.ROOMS[room]['exits'].items():
        assert terminal.ROOMS[target]['exits'][back[direction]] == room

with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_ev_r00'
    terminal.persist('music', save)
    game = terminal.Game('music')
    command(game, 'reis Silverymoon gewone', '36 koperstukken', 'fd_sm_r00')
    command(game, 'quest reeks', music.TITLE)
    command(game, 'zuid', room='fd_sm_r04')
    command(game, 'zuid', room='fd_sm_r08')
    command(game, 'oost', room='fd_sm_r09')
    command(game, 'zuid', room='fd_sm_r13')
    command(game, 'zuid', room=music.DESK)
    command(game, 'bekijk sam', 'Muziekleraar Sam')
    command(game, 'oost', room=music.PASSAGE)
    command(game, 'zuid', room=music.RETURN)
    command(game, 'quest aanbod', 'Op slot:')
    command(game, 'noord', room=music.PASSAGE)
    command(game, 'west', room=music.DESK)

    loan, repair = music.STAGES
    command(game, 'quest neem', loan.TITLE + ' [A2]')
    command(game, 'quest antwoord c 17 uur', 'Lees eerst beide bronnen')
    command(game, 'praat sam over de repetitie', 'kleine viool')
    command(game, 'zuid', room=music.STOCK)
    command(game, 'onderzoek de uitleenlijst', '17.30 uur')
    command(game, 'west', room=music.CASES)
    command(game, 'onderzoek het naamkaartje', 'Naam en instrument')
    command(game, 'oost', room=music.STOCK)
    command(game, 'noord', room=music.DESK)
    command(game, 'quest antwoord b 17 uur', 'Vergelijk het formaat')
    command(game, 'quest antwoord c 17.30', 'Vergelijk het formaat')
    command(game, 'quest antwoord viool c 17 uur', loan.result)
    game = terminal.Game('music')
    assert not quest_system.done(game.s, loan.KEY)
    command(game, 'onderzoek de uitleenkaart', loan.goal)
    command(game, 'quest inleveren', '16 koperstukken')
    command(game, 'onderzoek de uitleenkaart', loan.result)
    command(game, 'oost', room=music.PASSAGE)
    command(game, 'zuid', room=music.RETURN)

    command(game, 'quest neem ' + repair.TITLE, repair.TITLE + ' [B1]')
    command(game, 'bekijk nela', 'Muzikante Nela')
    command(game, 'praat nela over de snaar', 'De snaar is niet gebroken.')
    command(game, 'zuid', room=music.WORKSHOP)
    command(game, 'onderzoek de werkplaatsafspraken', 'Forell Luekuan')
    command(game, 'noord', room=music.RETURN)
    command(game, 'quest antwoord werkplaats gebroken snaar', 'Lees wat Nela zegt')
    command(game, 'quest antwoord rek losse stemknop', 'Lees wat Nela zegt')
    command(game, 'quest antwoord naar de werkplaats losse stemknop', 'Zelfcheck')
    command(game, 'quest inleveren', '29 koperstukken')
    command(game, 'quest inleveren')
    game = terminal.Game('music')
    command(game, 'onderzoek de terugbrengkaart', repair.result)
    assert all(quest_system.done(game.s, stage.KEY) for stage in music.STAGES)
    assert purse.purse_value(game.s['foundation']) == 300 - 36 + 16 + 29
    assert [e['attempts'] for e in game.s['foundation']['learning_evidence']] == [3, 3]

    command(game, 'oost', room=music.COATS)
    command(game, 'noord', room=music.REHEARSAL)
    command(game, 'noord', room='fd_sm_r15')
    assert rooms <= set(game.s['visited'])
    command(game, 'noord', room='fd_sm_r11')
    command(game, 'noord', room='fd_sm_r07')
    command(game, 'noord', room='fd_sm_r03')
    for _ in range(3):
        command(game, 'west')
    command(game, 'reis Everlund gewone', '36 koperstukken', 'fd_ev_r00')

print('PASS: eight music rooms, two linked assignments, saved loan and repair, paid round trip')
