"""NPC description coverage and the player's appearance and wardrobe."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal


assert all(room.get('npc_description', '').strip() for room in terminal.ROOMS.values() if room['npc'])
assert terminal.ROOMS['r0_0_0']['npc_description'] == terminal.ROOMS['r0_1_0']['npc_description']

with TemporaryDirectory() as folder:
    saves = Path(folder)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        initial = terminal.fresh()
        initial['profile']['name'] = 'Aster de Reiziger'
        terminal.persist('a', initial)
        game = terminal.Game('a')

        def run(command):
            with redirect_stdout(StringIO()) as output:
                assert game.run(command)
            return output.getvalue()

        assert 'Aster de Reiziger' not in run('kijk')
        assert 'bruine ogen' in run('bekijk Mevrouw Peeters')
        self_view = run('bekijk aster de reiziger')
        assert 'het linnen hemd' in self_view and 'de wollen broek' in self_view and 'de leren laarzen' in self_view
        assert '3 XP' in run('beschrijf jezelf')
        assert 'nog niet beschikbaar' in run('draag koeriersjas')
        game.s['foundation']['profession_xp']['koerier'] = 3
        with redirect_stdout(StringIO()) as notice:
            game.save()
            game.save()
        assert notice.getvalue().count('Typ beschrijf jezelf') == 1
        assert 'blauwe koeriersjas' in run('kleding')
        with patch('builtins.input', side_effect=['4', 'blauwe ogen', '2', '']):
            editor = run('beschrijf jezelf')
        assert 'Ik heb geen haar en blauwe ogen. Ik ben stevig gebouwd.' in editor
        assert 'Je uiterlijk is opgeslagen.' in editor
        run('draag koeriersjas')
        assert 'de blauwe koeriersjas' in run('bekijk jezelf')
        with patch('builtins.input', side_effect=['2', '', '', 'Ik heb lang donker haar en blauwe ogen.']):
            run('beschrijf jezelf')
        with patch('builtins.input', side_effect=['stop']):
            run('beschrijf jezelf')
        game = terminal.Game('a')
        assert 'Ik heb lang donker haar en blauwe ogen.' in run('bekijk Aster de Reiziger')
        assert 'de blauwe koeriersjas' in run('bekijk Aster de Reiziger')
        assert 'nog niet beschikbaar' in run('draag koerierslaarzen')
        game.s['foundation']['profession_xp']['koerier'] = 8
        run('draag koerierslaarzen')
        self_view = run('bekijk jezelf')
        assert 'verstevigde koerierslaarzen' in self_view and 'de leren laarzen' not in self_view
        assert 'witte wegpaal' in run('bekijk koeriersinsigne')
        assert 'nog niet beschikbaar' in run('draag handelaarsinsigne')
        run('draag koeriersinsigne')
        assert 'het koeriersinsigne' in run('bekijk jezelf')
        run('doe koeriersjas uit')
        assert 'blauwe koeriersjas' not in run('bekijk jezelf')

        legacy = terminal.fresh()
        legacy.pop('clothingInitialized')
        legacy['wear'] = {}
        terminal.persist('legacy', legacy)
        game = terminal.Game('legacy')
        assert 'linnen hemd' in run('bekijk jezelf')
        run('doe hemd uit')
        game = terminal.Game('legacy')
        assert 'linnen hemd' not in run('bekijk jezelf')

print('PASS: every NPC has a description, self-inspection by name, guided writing, wardrobe ranks, and save migration')
