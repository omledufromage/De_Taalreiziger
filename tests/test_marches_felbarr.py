"""Keep the family's answer private and independent of Felbarr's offer."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_adbar
from taalreiziger.story import marches_felbarr as felbarr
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


truth, terms, closure = silver_marches.STAGES[11:14]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for permission, choice, final, reply in (
        ('proef', 'luisteren', felbarr.LISTEN, 'Jelle stierf in Felbarr'),
        ('onderdak', 'ontmoeten', felbarr.MEET, 'Hilde graag zelf ontmoeten'),
        ('onderdak', 'pauze', felbarr.PAUSE, 'Vandaag wil ik even alleen zijn'),
    ):
        save = terminal.fresh()
        save['room'] = marches_adbar.AWNING
        save['foundation']['purse'] = purse.from_legacy(0)
        for old in silver_marches.STAGES[:11]:
            save['acceptedQuests'].append(old.KEY)
            save['foundation'][old.KEY] = {'complete': True, 'result': old.result}
        terminal.persist(choice, save)
        game = terminal.Game(choice)
        for stage, wrong, answer in (
            (truth, 'na bera openbaar', 'na hilde prive'),
            (terms, 'proef lid nu', permission + ' liga later'),
            (closure, 'omgekomen bij de val luisteren', 'overleefd ' + choice),
        ):
            walk(game, stage.START)
            if stage is closure:
                assert 'stierf' not in act(game, felbarr.MARA_FOLLOWUP, 'eerst zelf kiezen')
            act(game, 'quest neem ' + stage.KEY, stage.TITLE)
            act(game, 'quest antwoord ' + answer, 'Lees eerst beide bronnen')
            for source in stage.sources:
                walk(game, source.room or stage.START)
                act(game, source.command, source.text)
            walk(game, stage.START)
            act(game, 'quest antwoord ' + wrong, stage.feedback)
            act(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
            act(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))
        game = terminal.Game(choice)
        act(game, 'kijk', final)
        expected = felbarr.TRIAL if permission == 'proef' else felbarr.LOCAL
        assert game.s['foundation'][felbarr.TERMS]['result'] == expected
        response = act(game, felbarr.MARA_FOLLOWUP, reply)
        if choice != 'luisteren':
            assert 'stierf' not in response
        walk(game, felbarr.COURT)
        public = act(game, 'kijk', expected)
        assert 'Jelle' not in public and 'stierf' not in public
        assert purse.purse_value(game.s['foundation']) == 76

print('PASS: two rulers and both real offers, three separate family branches and privacy after reload')
