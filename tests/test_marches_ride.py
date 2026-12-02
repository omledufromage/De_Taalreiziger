"""The refuge card uses existing ordinary roads without charging or minting copper."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import foundation
from taalreiziger.story import marches_council as council
from taalreiziger.story import marches_ride as ride
from taalreiziger import terminal
from taalreiziger.engine.world_clock import advance_clock, clock_minutes


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    for fragment in expected:
        assert fragment in text, (command, fragment, text)
    return text


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    terminal.persist('fresh', terminal.fresh())
    act(terminal.Game('fresh'), 'verzameling rit opvangkaart', 'nog niet verdiend')
    for name, outcome, count in (('local', council.LOCAL, 1), ('pact', council.LIMITED, 3), ('league', council.RENEWED, 4)):
        save = terminal.fresh()
        save['room'] = 'fd_ev_r00'
        save['visited'].append(save['room'])
        save['foundation']['purse'] = purse.from_legacy(0)
        save['foundation'][council.DECISION] = {'complete': True, 'result': outcome}
        terminal.persist(name, save)
        game = terminal.Game(name)

        roads = ride.edges(game.s)
        assert len(roads) == count
        for origin, target in roads:
            assert foundation.ROAD_LINKS[origin][target] == foundation.ROAD_LINKS[target][origin]
        act(game, 'kijk', 'Plaats op een hulpwagen')
        act(game, 'verzameling opvangkaart', 'zeven speldagen')
        quote = act(game, 'verzameling rit opvangkaart', 'Silverymoon', '38 uur, 0 koperstukken')
        assert 'Yartar' not in quote
        before = deepcopy(game.s)
        act(game, 'verzameling rit opvangkaart yartar', 'geen hulpwagen naar die plaats')
        assert game.s == before
        act(game, 'verzameling rit opvangkaart silverymoon', 'Betaald: 0 koperstukken')
        assert game.s['room'] == 'fd_sm_r00'
        assert clock_minutes(game.s['worldClock']) - clock_minutes(before['worldClock']) == 38 * 60
        assert purse.purse_value(game.s['foundation']) == 0
        assert not game.s['foundation']['learning_evidence']
        trip = game.s['foundation']['journeys'][-1]
        assert trip['kind'] == 'opvangrit' and trip['hours'] == 38
        assert not trip['contract_delivery']

        game = terminal.Game(name)
        assert game.s['room'] == 'fd_sm_r00'
        act(game, 'routes', '36 koper')
        act(game, 'verzameling rit opvangkaart everlund', '168 speluren')
        advance_clock(game.s, 7 * 1440 - 1)
        act(game, 'verzameling rit opvangkaart everlund', '1 speluur')
        advance_clock(game.s, 1)
        act(game, 'verzameling rit opvangkaart everlund', 'Betaald: 0 koperstukken')
        assert game.s['room'] == 'fd_ev_r00'
        assert len(game.s['foundation']['journeys']) == 2
        assert purse.purse_value(game.s['foundation']) == 0

print('PASS: one, three or four routes by outcome, original fares, safe retries, cooldown and zero coins after reload')
