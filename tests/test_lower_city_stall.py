"""Play the Lower City stall permit and the changed approach in one save."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import lower_city_stall as stall
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, action, phrase=None, room=None):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(action)
    result = out.getvalue()
    if phrase:
        assert phrase in result, (action, result)
    if room:
        assert game.s['room'] == room, (action, result)


rooms = {stall.DESK, stall.PLACES, stall.FORMS, stall.NOTICE, stall.PIER, stall.ALCOVE}
reverse = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for room_id in rooms:
    for direction, target in terminal.ROOMS[room_id]['exits'].items():
        assert terminal.ROOMS[target]['exits'][reverse[direction]] == room_id

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    state = terminal.fresh()
    state['room'] = 'fd_df_stop'
    terminal.persist('stall', state)
    game = terminal.Game('stall')
    balance = purse.purse_value(game.s['foundation'])
    command(game, "reis Baldur's Gate gewone", '90 koperstukken', 'fd_bg_r00')
    command(game, 'quest reeks', stall.TITLE)
    for _ in range(2):
        command(game, 'oost')
    for _ in range(4):
        command(game, 'zuid')
    assert game.s['room'] == stall.DESK
    command(game, 'bekijk lina', 'Bakker Lina')
    command(game, 'oost', room=stall.FORMS)
    command(game, 'oost', room=stall.NOTICE)
    command(game, 'quest neem', 'Op slot: Wat verandert aan de kade? [B1]')
    command(game, 'west', room=stall.FORMS)
    command(game, 'west', room=stall.DESK)
    command(game, 'quest neem', 'Een plek voor de kraam [A2]')
    command(game, 'quest antwoord b 12 uur', 'Lees eerst beide bronnen')
    command(game, 'praat lina over de kraam', 'twee meter breed')
    command(game, 'zuid', room=stall.PLACES)
    command(game, 'onderzoek de plaatsen', 'maximaal drie meter')
    command(game, 'noord', room=stall.DESK)
    command(game, 'quest antwoord a 12 uur', 'Controleer tegelijk')
    command(game, 'quest antwoord b 12.00', 'Gebruik quest inleveren')
    game = terminal.Game('stall')
    assert not quest_system.done(game.s, stall.STAGES[0].KEY)
    command(game, 'quest inleveren', '16 koperstukken')
    command(game, 'onderzoek de aanvraag', 'plek B tot 12 uur')
    command(game, 'oost', room=stall.FORMS)
    command(game, 'oost', room=stall.NOTICE)
    command(game, 'quest neem', 'Wat verandert aan de kade? [B1]')
    command(game, 'onderzoek de vergunning', 'oorspronkelijke afspraak')
    command(game, 'noord', room=stall.PIER)
    command(game, 'onderzoek het bericht van allandra', 'Allandra Grey, 9 uur')
    command(game, 'zuid', room=stall.NOTICE)
    command(game, 'quest antwoord zijstraat verhuist', 'Gaat de wijziging over de kar')
    command(game, 'quest antwoord zijstraat blijft', 'Zelfcheck')
    command(game, 'quest inleveren', '3 zilverstukken')
    command(game, 'quest inleveren')
    game = terminal.Game('stall')
    command(game, 'onderzoek het buurtbericht', 'Tafel B blijft op haar vergunde plek')
    assert purse.purse_value(game.s['foundation']) == balance - 90 + 16 + 30
    assert all(quest_system.done(game.s, stage.KEY) for stage in stall.STAGES)
    assert [e['attempts'] for e in game.s['foundation']['learning_evidence']] == [2, 2]
    command(game, 'oost', room=stall.ALCOVE)
    command(game, 'onderzoek het proefbord', 'vanaf wanneer')
    command(game, 'west', room=stall.NOTICE)
    command(game, 'noord', room=stall.PIER)
    command(game, 'west', room='fd_bg_r15')
    assert rooms <= set(game.s['visited'])
    for _ in range(3):
        command(game, 'noord')
    for _ in range(3):
        command(game, 'west')
    command(game, 'reis Daggerford gewone', '90 koperstukken', 'fd_df_stop')

print('PASS: six Lower City rooms, A2–B1 unlock, posted restriction and return')
