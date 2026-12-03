"""Exercise two water schedules from public notice to a persistent free refill."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.quests import riverward_water as water
from taalreiziger import terminal


def run(game, command, *expected):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for line in expected:
        assert line in output, (command, line, output)
    return output


def walk(game, target):
    path = journey_planner.find_route(game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert path is not None
    for step in path:
        assert step.walking
        run(game, step.command)


def stage(game, chapter, response, wrong, rejection):
    walk(game, chapter.START)
    run(game, 'quest neem ' + chapter.KEY, 'Opdracht aanvaard')
    run(game, 'quest antwoord ' + response, 'Lees eerst beide bronnen')
    for source in chapter.sources:
        walk(game, source.room or chapter.START)
        run(game, source.command, source.text)
    walk(game, chapter.START)
    run(game, 'quest antwoord ' + wrong, rejection)
    run(game, 'quest antwoord ' + response, 'Gebruik quest inleveren')
    run(game, 'quest inleveren', format(chapter.reward_money, 'cijfer'))
    return terminal.Game(game.slot)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for morning in (True, False):
        slot = 'morning' if morning else 'afternoon'
        save = terminal.fresh()
        save['room'] = 'fd_nw_ext05'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'oost', 'tuinhek')
        run(game, 'zuid')
        assert game.s['room'] == water.WATER_POINT
        run(game, 'vul fles', 'wacht op een gepubliceerd uurrooster')
        run(game, 'noord')
        assert game.s['room'] == water.GARDEN
        run(game, 'zuid')
        assert game.s['room'] == water.WATER_POINT
        assert terminal.ROOMS[water.WATER_POINT]['area'] == 35

        intro, schedule, publish = water.STAGES
        game = stage(game, intro, intro.answers[0], 'brugstraat waterpunt bij de tuin', 'Welke plaats noemt Jo')
        game = stage(game, schedule,
                     schedule.answers[0] if morning else schedule.alternatives[0][0][0],
                     'beide tijdvakken', 'Wie kan vóór vertrek')
        correct = water.EARLY_ANSWERS[0] if morning else water.LATE_ANSWERS[0]
        wrong = water.LATE_ANSWERS[0] if morning else water.EARLY_ANSWERS[0]
        game = stage(game, publish, correct, wrong, 'Dat tijdvak hoort bij het andere voorstel')
        other_notice = water.LATE_NOTICE if morning else water.EARLY_NOTICE
        notice = water.EARLY_NOTICE if morning else water.LATE_NOTICE
        walk(game, water.WATER_POINT)
        assert other_notice not in run(game, 'onderzoek de openingstijden van het waterpunt', notice)
        start, end = water.WINDOWS[notice]
        game.s['worldClock']['minute'] = start - 1
        run(game, 'vul fles', 'nu gesloten')
        game.s['worldClock']['minute'] = start
        run(game, 'vul de fles', 'Je betaalt niets')
        game = terminal.Game(slot)
        assert purse.purse_value(game.s['foundation']) == sum(chapter.reward for chapter in water.STAGES)
        assert game.s['wilderness']['water'] == 1
        run(game, 'vul fles', 'bevat nog water')
        run(game, 'noord')
        game.s['wilderness']['thirst'] = 40      # PT1-6: drinking at 0% is refused, nothing is used up
        run(game, 'drink water', 'dorst')
        run(game, 'zuid')
        game.s['worldClock']['minute'] = end
        run(game, 'vul fles', 'nu gesloten')
        assert game.s['wilderness']['water'] == 0

print('PASS: both authored water notices, accessible exits, source checks, one-time payouts and time-bound refill')
