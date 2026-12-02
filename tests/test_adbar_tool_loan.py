"""Play the Adbar equipment service and verify the refundable deposit."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_tool_loan as loan
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for fragment in fragments:
        assert fragment in output, (command, fragment, output)
    return output


def walk(game, target):
    plan = journey_planner.find_route(game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert plan is not None
    for step in plan:
        assert step.walking
        run(game, step.command)


def sources(game, stage):
    for source in stage.sources:
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_ca_r07'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('visitor', save)
    game = terminal.Game('visitor')
    run(game, 'ga uitleenbank bij de werkplaatsen', 'uitleenbord')
    assert game.s['room'] == loan.COUNTER
    run(game, 'bekijk lena', 'riemen stevig')
    run(game, 'leen inspectielamp', 'rond Een lamp')
    pick, reading, returning = loan.STAGES
    run(game, 'quest neem', pick.TITLE, 'Sinds de oorlog delen de ploegen hun lampen')
    run(game, 'quest antwoord inspectielamp 12', 'Lees eerst beide bronnen')
    sources(game, pick)
    run(game, 'quest antwoord handlamp 12', pick.feedback)
    run(game, 'quest antwoord inspectielamp twaalf', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '17 koperstukken')
    run(game, 'quest neem', reading.TITLE)
    run(game, 'west')
    assert game.s['room'] == loan.MODEL_BAY
    run(game, loan.MODEL_COMMAND, 'vallen in de schaduw')
    run(game, 'oost')
    run(game, 'leen de inspectielamp', 'houdt 12 koperstukken als waarborg')
    assert purse.purse_value(game.s['foundation']) == 17 - loan.DEPOSIT
    game = terminal.Game('visitor')
    run(game, 'inventaris', 'Geleend: de inspectielamp')
    run(game, 'leen inspectielamp', 'hebt al')
    sources(game, reading)
    run(game, 'quest antwoord 24 rechts', reading.feedback)
    run(game, 'quest antwoord 18 cm links', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '23 koperstukken')
    walk(game, loan.FOUNDRY)
    run(game, 'quest neem ' + returning.KEY, returning.TITLE)
    sources(game, returning)
    run(game, 'quest antwoord werkpost nieuwe schade', returning.feedback)
    run(game, 'quest antwoord rek oude vlek', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', 'Breng de lamp terug')
    assert not quest_system.done(game.s, returning.KEY)
    walk(game, loan.COUNTER)
    run(game, 'geef inspectielamp terug', '12 koperstukken terug')
    run(game, 'geef inspectielamp terug', 'geen geleende inspectielamp')
    game = terminal.Game('visitor')
    assert not loan.held(game.s)
    walk(game, loan.FOUNDRY)
    run(game, 'quest inleveren', '28 koperstukken')
    assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in loan.STAGES)
    run(game, 'onderzoek het afgewerkt retourblad', returning.result)
    assert quest_system.done(game.s, returning.KEY)

print('PASS: both equipment rooms, correct lamp and reading, persisted custody, refund exactly once and completed report')
