"""Buy, feed, travel, stable and sell one horse through the terminal."""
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
from taalreiziger.engine import journey_planner
from taalreiziger.quests import owned_mount as horse
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.professions import JOBS, NOOD_JOBS
from taalreiziger.engine.world_clock import clock_minutes

WATERDEEP = 'fd_wd_hire_stable'
LEILON = 'fd_ll_hire_stable'


def run(game, command, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for fragment in fragments:
        assert fragment in output, (command, fragment, output)
    return output


def walk(game, destination):
    path = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert path is not None
    for step in path:
        assert step.walking
        run(game, step.command)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    profile = terminal.fresh()
    profile['room'] = WATERDEEP
    terminal.persist('rider', profile)
    game = terminal.Game('rider')
    run(game, 'routes', '72 koper / 12 uur', 'paard prijzen')
    menu = ' '.join(run(game, 'paard prijzen').split())
    for line in ('een paard kopen 155', 'een paard verkopen 95', 'paardenvoer 4', 'stalgeld 12'):
        assert line + ' ks' in menu
    run(game, 'paard koop')       # the echo variant is random: assert the state, not the wording
    assert game.s['foundation'][horse.RECORD] == {'stable': WATERDEEP, 'fed': False, 'rest_until': 0}
    assert purse.purse_value(game.s['foundation']) == 300 - horse.BUY_PRICE
    run(game, 'paard koop', 'hebt al')
    run(game, 'paard reis leilon', 'voer nodig')
    run(game, 'paard voer', '4 koperstukken')
    run(game, 'paard voer', 'al voer')
    game = terminal.Game('rider')
    ready = deepcopy(game.s)
    run(game, 'paard reis neverwinter', 'Geen rechtstreekse rit voor je eigen paard')
    assert game.s == ready
    start = clock_minutes(game.s['worldClock'])
    run(game, 'paard routes', 'Eigen paard naar Leilon', '12 uur')
    run(game, 'paard reis leilon', 'Betaald: 12 koperstukken', 'Je eigen paard staat nu in de stal')
    assert game.s['room'] == LEILON and game.s['foundation'][horse.RECORD]['stable'] == LEILON
    assert purse.purse_value(game.s['foundation']) == 300 - horse.BUY_PRICE - horse.FEED_PRICE - horse.STABLE_FEE
    assert clock_minutes(game.s['worldClock']) - start == 720
    assert game.s['foundation']['journeys'][-1]['kind'] == 'eigenpaard'
    game = terminal.Game('rider')
    run(game, 'paard reis waterdeep', 'nog 8 uur en 0 minuten rusten')
    run(game, 'wacht 8')
    run(game, 'paard reis waterdeep', 'voer nodig')

    # Ordinary walking does not move or sell the horse. Hire rules still work.
    walk(game, WATERDEEP)
    run(game, 'paard', 'paard staat in Leilon')
    run(game, 'paard verkoop', 'Haal het daar op')
    run(game, 'reis leilon paard', 'Betaald: 72 koperstukken', 'neemt het huurpaard over')
    assert game.s['room'] == LEILON and horse.RECORD in game.s['foundation']

    # Fare recovery at either stable covers feed and stabling from zero.
    game.s['foundation']['purse'] = purse.from_legacy(0)
    run(game, 'paard voer', 'nodig voor voer')
    run(game, 'werk nood', '20 koperstukken')
    taskid = game.s['foundation']['job_info']
    job = next(task for task in NOOD_JOBS if task['id'] == taskid)
    run(game, 'werk antwoord ' + job['answers'][0], '20 koperstukken')
    run(game, 'paard voer', '4 koperstukken')
    run(game, 'paard reis waterdeep', 'Betaald: 12 koperstukken')
    assert game.s['room'] == WATERDEEP and purse.purse_value(game.s['foundation']) == 4
    run(game, 'paard verkoop', '95 koperstukken')
    run(game, 'paard verkoop', 'geen eigen paard')
    assert purse.purse_value(game.s['foundation']) == 4 + horse.SALE_PRICE
    game = terminal.Game('rider')
    run(game, 'paard', 'geen eigen paard')

print('PASS: purchase, both directions, feed, rest, hire compatibility, absent horse, recovery and sale')
