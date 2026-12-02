"""Sail the northbound coast segment or reach its active pier on foot."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import coastal_handoff as coast
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes


def act(game, command, *matches):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    message = out.getvalue()
    for match in matches:
        assert match in message, (command, match, message)
    return message


def walk(game, target):
    steps = journey_planner.find_route(game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
                                      lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert steps is not None
    for step in steps:
        assert step.walking
        act(game, step.command)


def stage(game, chapter, wrong):
    walk(game, chapter.START)
    act(game, 'quest neem ' + chapter.KEY, chapter.TITLE)
    act(game, 'quest antwoord ' + chapter.answers[0], 'Lees eerst beide bronnen')
    for source in chapter.sources:
        walk(game, source.room or chapter.START)
        act(game, source.command, source.text)
    walk(game, chapter.START)
    act(game, 'quest antwoord ' + wrong, chapter.feedback)
    act(game, 'quest antwoord ' + chapter.answers[-1], 'Gebruik quest inleveren')
    act(game, 'quest inleveren', format(chapter.reward_money, 'cijfer'))


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups',
):
    state = terminal.fresh()
    state['room'] = coast.NEVERWINTER
    terminal.persist('sail', state)
    game = terminal.Game('sail')
    assert foundation.PORTS[coast.LUSKAN]['water'] == 'Zee van Zwaarden'
    routes = act(game, 'routes', 'Luskan: boot — 44 koper / 26 uur', 'Waterdeep: boot — 38 koper / 36 uur')
    act(game, 'atlas', 'Luskan ↔ Neverwinter', '44 koperstukken / 26 uur')
    act(game, 'reis silverymoon boot', 'niet rechtstreeks bereikbaar')
    first, second = coast.STAGES
    stage(game, first, 'snelle 60 18')
    before = purse.purse_value(game.s['foundation'])
    now = clock_minutes(game.s['worldClock'])
    act(game, 'reis luskan boot', '26 uur met de boot naar Luskan', 'Betaald: 44')
    assert game.s['room'] == coast.LUSKAN
    assert before - purse.purse_value(game.s['foundation']) == 44
    assert clock_minutes(game.s['worldClock']) - now == 26 * 60
    game = terminal.Game('sail')
    act(game, 'bekijk marit', 'ontvangstboek')
    stage(game, second, 'vrachtloket schipper')
    act(game, 'reis neverwinter boot', '26 uur met de boot naar Neverwinter', 'Betaald: 44')
    assert game.s['room'] == coast.NEVERWINTER
    assert purse.purse_value(game.s['foundation']) == 300 + first.reward + second.reward - 88
    game.s['foundation']['purse'] = purse.from_legacy(0)
    act(game, 'reis luskan boot', 'niet genoeg geld')
    walk(game, coast.LUSKAN)
    walk(game, coast.NEVERWINTER)
    assert purse.purse_value(game.s['foundation']) == 0
    assert len(game.s['foundation']['journeys']) == 2

print('PASS: two coastal destinations from Neverwinter, fares, supported docks, free fallback and letter handover')
