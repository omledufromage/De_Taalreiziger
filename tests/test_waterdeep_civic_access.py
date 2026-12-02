"""Verify both Waterdeep schedules and the three-room civic topology."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import civic_access as civic
from taalreiziger.quests.market_allocation import BOARD
from taalreiziger import terminal

assert terminal.ROOMS['fd_wd_ext08']['exits']['noord'] == civic.START
assert terminal.ROOMS[civic.START]['exits'] == {
    'zuid': 'fd_wd_ext08', 'oost': civic.RESIDENTS, 'noord': civic.LOADING, 'west': BOARD,
}
assert terminal.ROOMS[BOARD]['exits']['oost'] == civic.START
assert terminal.ROOMS[civic.RESIDENTS]['exits']['west'] == civic.START
assert terminal.ROOMS[civic.LOADING]['exits']['zuid'] == civic.START


def command(game, *lines):
    output = StringIO()
    with redirect_stdout(output):
        for line in lines:
            assert game.run(line)
    return output.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for gate, response in (
        ('westpoort', 'westpoort van 10.00 tot 11 uur snelheid'),
        ('oostpoort', 'oostpoort 14 15 doorgang'),
    ):
        state = terminal.fresh()
        state['room'] = 'fd_wd_ext08'
        state['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(gate, state)
        game = terminal.Game(gate)
        command(game, 'n')
        assert 'Oskar' in command(game, 'bekijk oskar')
        assert civic.TITLE + ' [B1]' in command(game, 'quest aanbod')
        assert 'nog niet bekendgemaakt' in command(game, 'onderzoek buurtbord')
        command(game, 'quest neem')
        assert 'Lees de bewonersbrief' in command(game, 'quest adviseer ' + response)
        command(game, 'o')
        assert 'Nadia' in command(game, 'bekijk nadia')
        assert '12 en 14 uur' in command(game, 'onderzoek de bewonersbrief')
        command(game, 'w', 'n')
        assert 'Jasmin' in command(game, 'bekijk jasmin')
        assert '10 tot 11 uur' in command(game, 'onderzoek het werkrooster')
        assert 'hele doorgang vrij' in command(game, 'praat jasmin over lossen')
        assert 'Bespreek' in command(game, 'quest adviseer ' + response)
        command(game, 'z')
        assert 'Kijk opnieuw' in command(game, 'quest adviseer westpoort 12 14 snelheid')
        assert 'Kijk opnieuw' in command(game, 'quest adviseer westpoort 10 11 doorgang')
        assert 'eerst een voorstel' in command(game, 'quest inleveren')
        assert civic.PLANS[gate]['notice'] in command(game, 'quest adviseer ' + response)
        assert 'nog niet bekendgemaakt' in command(game, 'onderzoek buurtbord')
        game = terminal.Game(gate)
        assert 'hangt het bericht op' in command(game, 'quest inleveren')
        game = terminal.Game(gate)
        assert civic.PLANS[gate]['notice'] in command(game, 'onderzoek buurtbord')
        command(game, 'o')
        assert civic.PLANS[gate]['reaction'] in command(game, 'praat nadia over doorgang')
        command(game, 'w', 'quest inleveren', 'z')
        assert game.s['room'] == 'fd_wd_ext08'
        assert purse.purse_value(game.s['foundation']) == civic.REWARD
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['poort'] == gate and evidence['attempts'] == 3

print('PASS: three connected civic rooms, two published schedules, B1 discovery, rejection of unsupported terms and one saved payout')
