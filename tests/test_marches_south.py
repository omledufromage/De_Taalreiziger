"""The southern household can help independently of the main campaign."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_south as south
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


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for kind, choice, contribution, wrong, outcome in (
        ('nacht', 'slapen na het werk samen', 'deken brood hier', 'kommen brood hier', 'Mettes deken'),
        ('tafel', 'eten overdag samen', 'kommen brood hier', 'deken brood hier', 'twee kommen uit Daggerford'),
    ):
        untouched = terminal.fresh()
        untouched['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(kind, untouched)
        game = terminal.Game(kind)
        act(game, 'ga leerportaal waterdeep')
        act(game, 'quest route er kan nog iemand bij', south.STAGES[0].TITLE)
        walk(game, south.COURT)
        act(game, 'vul fles', 'geen water')
        assert game.s['wilderness']['water'] == 0
        for stage, answer, mistaken in ((south.STAGES[0], choice, 'slapen na het werk apart'),
                                          (south.STAGES[1], contribution, wrong)):
            if game.s['room'] != stage.START:
                walk(game, stage.START)
            act(game, 'quest neem ' + stage.KEY, stage.TITLE)
            for source in stage.sources:
                walk(game, source.room or stage.START)
                act(game, source.command, source.text)
            walk(game, stage.START)
            act(game, 'quest antwoord ' + mistaken, stage.feedback)
            act(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
            act(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))
        game = terminal.Game(kind)
        walk(game, south.COURT)
        act(game, 'kijk', 'kruik drinkwater')
        act(game, 'vul fles', 'Je vult je lege fles')
        act(game, 'vul fles', 'nog gevuld')
        assert game.s['wilderness']['water'] == 1
        walk(game, south.HOME)
        act(game, 'kijk', outcome)
        act(game, 'bekijk juna', 'gnoom')
        assert south.reception(game.s['foundation']) == kind
        assert purse.purse_value(game.s['foundation']) == 41
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)
        walk(game, 'fd_wd_gate')
        assert purse.purse_value(game.s['foundation']) == 41

print('PASS: both household and supply outcomes, fresh characters, free route and independent quest state')
