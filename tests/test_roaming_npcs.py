"""Verify game-time NPC movement through the real terminal commands."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import natural_commands, roaming_npcs

NAME = 'Mandendrager Marrit'
GATE = 'fd_wd_gate'
MARKET = 'fd_wd_market'
WORKPOST = 'fd_wd_guild'
GENERIC_ABSENT = terminal.CONTENT.text('run_print_44_message', names='').split('. ')[0] + '.'  # read from the content
assert GENERIC_ABSENT.startswith('Die persoon'), GENERIC_ABSENT


def run(game, command):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command)
    return output.getvalue()


with TemporaryDirectory() as temp:
    saves = Path(temp)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        state = terminal.fresh()
        state['room'] = GATE
        state['profile']['name'] = 'Aster'
        terminal.persist('walker', state)
        game = terminal.Game('walker')

        assert NAME + ' is hier.' in run(game, 'kijk')
        assert 'Aster' not in run(game, 'kijk')
        assert 'Aster' in run(game, 'bekijk Aster')
        assert 'kort donker haar' in run(game, 'bekijk Marrit')
        assert 'lege manden op' in run(game, 'praat Marrit')
        assert NAME not in run(game, 'kijk oost')
        assert game.s['worldClock']['minute'] == 480

        departure = run(game, 'wacht')
        assert departure.count(NAME + ' loopt naar het oosten.') == 1
        assert NAME not in run(game, 'kijk')
        assert '- ' + NAME in run(game, 'kijk oost')
        assert GENERIC_ABSENT not in run(game, 'praat Marrit') and 'Marrit' in run(game, 'praat Marrit')  # rule 4: names the absent person
        assert NAME not in run(game, 'oost')
        assert game.s['room'] == MARKET
        assert 'Koopvrouw Linde' in run(game, 'praat Linde')
        assert GENERIC_ABSENT not in run(game, 'praat Marrit') and 'Marrit' in run(game, 'praat Marrit')  # rule 4: names the absent person
        preview = run(game, 'kijk oost')
        assert 'Koerier Bas' in preview and NAME in preview
        assert game.s['worldClock']['minute'] == 550

        assert NAME in run(game, 'oost')
        assert game.s['room'] == WORKPOST
        assert NAME + ' loopt naar het westen.' in run(game, 'wacht')
        assert NAME not in run(game, 'wacht')
        arrival = run(game, 'wacht')
        assert arrival.count(NAME + ' komt uit het westen aangelopen.') == 1
        game = terminal.Game('walker')
        assert NAME + ' is hier.' in run(game, 'kijk')
        assert NAME in run(game, 'bekijk Marrit')

        game.s['room'] = MARKET
        game.s['worldClock']['minute'] = 545
        both = run(game, 'wacht')
        assert both.index('loopt naar het oosten.') < both.index('komt uit het oosten aangelopen.')

        route = terminal.ROAMING_NPCS['mandendrager_marrit']
        try:
            roaming_npcs.load_routes(terminal.DATA_DIR / 'npcs', terminal.ROOMS,
                                    {frozenset((GATE, MARKET))})
        except ValueError as error:
            assert 'open local compass passage' in str(error)
        else:
            raise AssertionError('A blocked passage was accepted')
        assert not list(roaming_npcs.notices(terminal.ROAMING_NPCS, MARKET,
                                             game.s['worldClock'],
                                             {'day': 0, 'minute': game.s['worldClock']['minute'] + route.ends[-1]}))

print('PASS: player omitted from look, NPC arrivals and departures, adjacent preview, dialogue, route validation and reload')
