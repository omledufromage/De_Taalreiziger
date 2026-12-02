"""Official reopening changes the actual foot route while the original walk remains."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import joiners_passage as passage
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes

repair, notice = passage.STAGES
cross = 'ga ' + passage.EXIT


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


def footpath(game):
    return journey_planner.find_route(
        game.s['room'], passage.BENCH, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda first, second: quest_system.blocked_entry(game.s, first, second),
        save=game.s,
    )


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    state = terminal.fresh()
    state['room'] = passage.BENCH
    terminal.persist('mare', state)
    game = terminal.Game('mare')
    act(game, 'bekijk mare', 'Schrijnwerker Mare')
    act(game, cross, 'op slot')
    assert game.s['room'] == passage.BENCH
    act(game, 'zuid')
    act(game, 'oost')
    assert game.s['room'] == passage.COUNTER
    act(game, cross, 'op slot')
    assert [step.command for step in footpath(game)] == ['west', 'noord']
    act(game, 'quest neem ' + notice.KEY, 'Rond eerst')
    act(game, 'west')
    act(game, 'noord')
    act(game, 'quest aanbod', repair.TITLE)
    act(game, 'quest neem ' + repair.KEY, repair.TITLE, 'langs het prikbord')
    act(game, repair.sources[0].command, repair.sources[0].text)
    act(game, 'quest antwoord ' + repair.answers[0], 'Lees eerst beide bronnen')
    act(game, 'oost')
    act(game, repair.sources[1].command, repair.sources[1].text)
    act(game, 'west')
    act(game, 'quest antwoord c 100 droog', repair.feedback)
    assert purse.purse_value(game.s['foundation']) == 300
    act(game, 'quest antwoord ' + repair.answers[0], 'Gebruik quest inleveren')
    act(game, 'quest inleveren', '18 koperstukken')
    act(game, cross, 'op slot')
    act(game, 'zuid')
    act(game, 'oost')
    act(game, 'quest neem ' + notice.KEY, notice.TITLE)
    act(game, notice.sources[0].command, notice.sources[0].text)
    act(game, 'west')
    act(game, 'noord')
    act(game, 'west')
    act(game, 'west')
    assert game.s['room'] == passage.OFFICE
    act(game, notice.sources[1].command, notice.sources[1].text)
    game = terminal.Game('mare')
    for direction in ('oost', 'oost', 'zuid', 'oost'):
        act(game, direction)
    act(game, 'quest antwoord brede wagens kleine dicht', notice.feedback)
    act(game, 'quest antwoord ' + notice.answers[-1], 'Gebruik quest inleveren')
    act(game, cross, 'op slot')
    act(game, 'quest inleveren', '27 koperstukken')
    assert [step.command for step in footpath(game)] == [cross]
    act(game, 'onderzoek de actuele melding bij de poort', notice.result)
    before = clock_minutes(game.s['worldClock'])
    act(game, cross, 'De bank van de schrijnwerker')
    act(game, cross, 'Het bewonersloket bij de werf')
    assert clock_minutes(game.s['worldClock']) - before == 20
    game = terminal.Game('mare')
    act(game, 'quest inleveren', notice.result)
    assert purse.purse_value(game.s['foundation']) == 345
    act(game, cross, 'De bank van de schrijnwerker')
    act(game, 'zuid')
    act(game, 'oost')
    assert game.s['room'] == passage.COUNTER

print('PASS: repaired gate, locked and open walks, source checks, one payout and persistent shortcut')
