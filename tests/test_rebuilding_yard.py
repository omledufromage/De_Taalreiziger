"""Walk both rebuilding assignments through the terminal and reload."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger.quests.joiners_passage import EXIT as RESIDENT_GATE
from taalreiziger.quests import rebuilding_yard as yard
from taalreiziger import terminal


def command(game, *commands):
    output = StringIO()
    with redirect_stdout(output):
        for text in commands:
            assert game.run(text)
    return output.getvalue()


new_rooms = {
    yard.START, yard.STORE, yard.REQUESTS, yard.SCHEDULE, 'fd_nw_joiners_bench',
    'fd_nw_sorting_yard', 'fd_nw_rebuild_noticeboard', 'fd_nw_upper_path',
}
inverse = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost',
           RESIDENT_GATE: RESIDENT_GATE}
for room in new_rooms:
    for direction, neighbor in terminal.ROOMS[room]['exits'].items():
        assert terminal.ROOMS[neighbor]['exits'][inverse[direction]] == room

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    for option, answer, remaining in [('trap', 'trap drie toegang', 0), ('luik', 'luik twee voorraad', 1)]:
        save = terminal.fresh()
        save['room'] = 'fd_nw_ext03'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(option, save)
        game = terminal.Game(option)
        command(game, 'zuid')
        assert game.s['room'] == yard.START
        assert yard.TITLE + ' [B1]' in command(game, 'quest aanbod')
        assert 'hun gezamenlijke voorraad op één plek' in command(game, 'quest neem')
        assert 'Lees eerst' in command(game, 'quest kies ' + answer)
        assert 'nog geen bevestigde' in command(game, 'onderzoek de werkbon')
        command(game, 'oost')
        assert 'drie droge planken' in command(game, 'onderzoek de voorraadkaart')
        command(game, 'oost', 'zuid', 'oost')
        assert 'achterpad' in command(game, 'onderzoek de bewonersbrief')
        command(game, 'oost', 'noord')
        assert 'één ploeg' in command(game, 'onderzoek het werkrooster')
        command(game, 'noord')
        assert game.s['room'] == 'fd_nw_ext07'
        command(game, 'zuid', 'west', 'west', 'west', 'west')
        assert game.s['room'] == yard.START
        assert new_rooms <= set(game.s['visited'])
        assert 'Bekijk hoeveel' in command(game, 'quest kies trap 2 toegang')
        assert 'Voorstel:' in command(game, 'quest kies ' + answer)
        game = terminal.Game(option)
        assert not quest_system.done(game.s, yard.KEY)
        assert yard.state(game.s)['draft'] == option
        assert 'nog geen bevestigde' in command(game, 'onderzoek de werkbon')
        assert purse.purse_value(game.s['foundation']) == 0
        command(game, 'quest inleveren', 'quest inleveren')
        game = terminal.Game(option)
        assert quest_system.done(game.s, yard.KEY)
        assert purse.purse_value(game.s['foundation']) == 25
        assert yard.PLANS[option][2] in command(game, 'onderzoek de werkbon')
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['uitkomst'] == option and evidence['attempts'] == 2
        command(game, 'oost')
        assert f'{remaining} droge planken nog vrij' in command(game, 'onderzoek de voorraadkaart')

print('PASS: eight rebuilding rooms, two saved assignments, stock changes and single payouts')
