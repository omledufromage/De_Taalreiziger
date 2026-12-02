"""Two conversational and observational stories with no campaign requirements."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import ordinary_lives as ordinary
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


def play(game, stage, wrong, answer):
    walk(game, stage.START)
    act(game, 'quest neem ' + stage.KEY, stage.TITLE)
    act(game, 'quest antwoord ' + answer, 'Lees eerst beide bronnen')
    for source in stage.sources:
        walk(game, source.room or stage.START)
        act(game, source.command, source.text)
    walk(game, stage.START)
    act(game, 'quest antwoord ' + wrong, stage.feedback)
    act(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
    act(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for tag, version, where, outcome in (
        ('bank', 'bank tien minuten nadia kiest', ordinary.BENCH, ordinary.AT_BENCH),
        ('deur', 'deur nieuwe dag nadia kiest', ordinary.ROW_HOUSES, ordinary.AT_DOOR),
    ):
        terminal.persist(tag, terminal.fresh())
        game = terminal.Game(tag)
        act(game, 'ga leerportaal waterdeep')
        start, finish = ordinary.FRIENDS.STAGES
        play(game, start, 'lage bank wil niet afspreken', 'lage bank wil afspreken')
        act(game, 'bekijk sanne', 'een elf')
        play(game, finish, 'deur tien minuten nadia kiest', version)
        game = terminal.Game(tag)
        walk(game, where)
        act(game, 'kijk', outcome)
        if tag == 'deur':
            other = ordinary.BENCH
        else:
            other = ordinary.ROW_HOUSES
        walk(game, other)
        assert outcome not in act(game, 'kijk')
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)

    terminal.persist('dog', terminal.fresh())
    game = terminal.Game('dog')
    act(game, 'ga leerportaal waterdeep')
    start, finish = ordinary.LOST_DOG.STAGES
    play(game, start, 'tuinpad twee witte achterpoten', 'afdak witte linkervoorpoot')
    play(game, finish, 'bezoeker luid roepen', 'naima stil wachten')
    game = terminal.Game('dog')
    act(game, 'onderzoek de hond bij het tuinhok', 'terug bij Naima')
    walk(game, ordinary.GARDEN)
    act(game, 'kijk', 'witte voorpoot steekt')
    assert purse.purse_value(game.s['foundation']) == 324

print('PASS: two independent local stories, both Nadia outcomes, old tracks and the dog’s location after reload')
