"""Connect a paid and owned ride north with the two-part stable care quest."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger.quests import owned_mount as mount
from taalreiziger.quests import quest_system
from taalreiziger.quests import stable_care as care
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes

WATERDEEP = 'fd_wd_hire_stable'


def run(game, command, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for item in fragments:
        assert item in output, (command, item, output)
    return output


def walk(game, destination):
    plan = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert plan is not None
    for step in plan:
        assert step.walking
        run(game, step.command)


def complete(game, stage, bad):
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    run(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst beide bronnen')
    for src in stage.sources:
        walk(game, src.room or stage.START)
        run(game, src.command, src.text)
    walk(game, stage.START)
    run(game, 'quest antwoord ' + bad, stage.feedback)
    run(game, 'quest antwoord ' + stage.answers[0], 'Gebruik quest inleveren')
    run(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))


assert foundation.RIDE_LINKS[care.NEVERWINTER] == {care.LEILON: (76, 13)}
assert foundation.RIDE_LINKS[care.LEILON][care.NEVERWINTER] == (76, 13)
assert care.NEVERWINTER not in foundation.RIDE_LINKS[WATERDEEP]

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = WATERDEEP
    terminal.persist('rider', save)
    game = terminal.Game('rider')
    run(game, 'paard koop')
    run(game, 'paard voer')
    run(game, 'paard reis leilon', '12 uur')
    run(game, 'paard routes', 'Eigen paard naar Waterdeep', 'Eigen paard naar Neverwinter')
    run(game, 'paard reis neverwinter', '8 uur en 0 minuten rusten')
    run(game, 'wacht 8')
    run(game, 'paard voer')
    start = clock_minutes(game.s['worldClock'])
    run(game, 'paard reis neverwinter', '13 uur', 'Betaald: 12')
    assert clock_minutes(game.s['worldClock']) - start == 13 * 60
    assert game.s['room'] == care.NEVERWINTER
    run(game, 'bekijk maya', 'halster')
    run(game, 'routes', 'Leilon: paard — 76 koper / 13 uur')
    first, second = care.STAGES
    complete(game, first, 'stalhouder begeleider')

    # Leave the horse behind, then return by hire with the earned feed voucher.
    run(game, 'reis leilon paard', 'Betaald: 76')
    run(game, 'paard', 'paard staat in Neverwinter')
    complete(game, second, '15.00 voer gehad')
    assert mount.has_feed_voucher(game.s['foundation'])
    game = terminal.Game('rider')
    walk(game, care.NEVERWINTER)
    before = purse.purse_value(game.s['foundation'])
    run(game, 'paard routes', 'Je hebt één voerbon')
    run(game, 'paard voer', 'Je betaalt niets')
    assert purse.purse_value(game.s['foundation']) == before
    assert not mount.has_feed_voucher(game.s['foundation'])
    run(game, 'paard reis leilon', '13 uur')
    run(game, 'paard voer', '4 koperstukken')
    assert purse.purse_value(game.s['foundation']) == before - 12 - 4
    run(game, 'paard reis waterdeep', '8 uur en 0 minuten rusten')
    run(game, 'wacht 8')
    run(game, 'paard reis waterdeep', '12 uur')
    assert game.s['room'] == WATERDEEP

print('PASS: northbound and southbound owned rides, public hire, stable care, voucher and phase gates')
