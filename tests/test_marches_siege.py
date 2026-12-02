"""Put reliable but partial memories in order, then revisit the chosen reception point."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_inland
from taalreiziger.story import marches_siege as siege
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


def walk(game, target):
    route = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route is not None
    for step in route:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == target


relief, trace = silver_marches.STAGES[7:9]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for spot, destination, scene in (
        ('binnenpoort', 'fd_su_gatehouse', 'Bij de binnenpoort houdt Runa'),
        ('oven', siege.HEARTH, 'Bij de oude oven staat een bank'),
    ):
        save = terminal.fresh()
        save['room'] = marches_inland.REFUGE
        save['foundation']['purse'] = purse.from_legacy(0)
        for old in silver_marches.STAGES[:7]:
            save['acceptedQuests'].append(old.KEY)
            save['foundation'][old.KEY] = {'complete': True, 'result': old.result}
        terminal.persist(spot, save)
        game = terminal.Game(spot)
        walk(game, relief.START)
        act(game, 'bekijk ana', 'halfelf')
        act(game, relief.sources[0].command, 'als Mara je om hulp')
        act(game, 'quest neem ' + relief.KEY, relief.TITLE)
        act(game, relief.sources[0].command, 'sein kreeg')
        walk(game, siege.WATCH)
        act(game, relief.sources[1].command, 'hoelang mensen in Sundabar')
        walk(game, relief.START)
        act(game, 'quest antwoord aanval wachttijd bekend', relief.feedback)
        act(game, 'quest antwoord sein wachttijd onbekend', relief.result)
        act(game, 'quest inleveren', '23 koperstukken')
        walk(game, siege.AUVANDELL)
        act(game, 'bekijk meren', 'gnoom')
        act(game, siege.AUVANDELL_COMMAND, 'vrijgemaakte strook')
        walk(game, trace.START)
        act(game, 'quest neem ' + trace.KEY, trace.TITLE)
        act(game, trace.sources[0].command, 'straat al onbegaanbaar')
        walk(game, siege.HEARTH)
        act(game, 'bekijk eske', 'dwerg')
        act(game, trace.sources[1].command, 'volgende wacht van Felbarr')
        walk(game, trace.START)
        act(game, 'quest antwoord eentje adbar oven', trace.feedback)
        act(game, 'quest antwoord allebei felbarr ' + spot, 'Over Jelle praat ze alleen met Mara')
        act(game, 'quest inleveren', '31 koperstukken')
        game = terminal.Game(spot)
        walk(game, destination)
        act(game, 'kijk', scene)
        walk(game, 'fd_av_stop')
        walk(game, 'fd_sm_r00')
        assert purse.purse_value(game.s['foundation']) == 54
        assert len(game.s['foundation']['learning_evidence']) == 2

print('PASS: both credible war perspectives, accessible surface visit, saved arrival branches, free return')
