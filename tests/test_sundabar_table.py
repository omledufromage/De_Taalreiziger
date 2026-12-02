"""Carry the bread basket to either public site without opening the undercity."""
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
from taalreiziger.story import silver_marches
from taalreiziger.quests import sundabar_table as story
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    for fragment in expected:
        assert fragment in text, (command, fragment, text)
    return text


def walk(game, destination):
    route = journey_planner.find_route(
        game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route is not None
    for step in route:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == destination


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for choice, destination, other, meal in (
        (0, story.OVEN, story.GATE, story.OVEN_MEAL),
        (1, story.GATE, story.OVEN, story.GATE_MEAL),
    ):
        name = f'bread{choice}'
        save = terminal.fresh()
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(name, save)
        game = terminal.Game(name)
        act(game, 'ga leerportaal waterdeep')
        first, second = story.STAGES
        walk(game, first.START)
        act(game, story.CARRY, 'Vraag Loek eerst')
        act(game, 'quest neem ' + first.TITLE)
        for source in first.sources:
            walk(game, source.room or first.START)
            act(game, source.command, source.text)
        walk(game, first.START)
        act(game, 'quest antwoord kleine tafel oude oven', first.feedback)
        answer = first.alternatives[0][0][0] if choice else first.answers[0]
        act(game, 'quest antwoord ' + answer, 'Na het inleveren')
        act(game, 'quest inleveren', '13 koperstukken')
        act(game, 'quest neem ' + second.TITLE, story.CARRY)
        for source in second.sources:
            walk(game, source.room or second.START)
            act(game, source.command, source.text)
        walk(game, second.START)
        invalid, answer = second.answers[0], second.alternatives[0][0][0]
        if not choice:
            invalid, answer = answer, invalid
        act(game, 'quest antwoord ' + invalid, second.feedback)
        act(game, 'quest antwoord ' + answer, meal)
        assert purse.purse_value(game.s['foundation']) == 13
        act(game, 'quest inleveren', 'Zet de broodmand eerst')
        walk(game, destination)
        act(game, story.SET_DOWN, 'Haal de broodmand bij Loek op')
        walk(game, second.START)
        act(game, story.CARRY, 'Je neemt de broodmand')
        act(game, story.CARRY, 'Je draagt de broodmand al')
        game = terminal.Game(name)
        walk(game, other)
        act(game, story.SET_DOWN, 'Hier staat een andere tafel')
        walk(game, destination)
        act(game, story.SET_DOWN, 'laat de doorgang vrij')
        act(game, 'kijk', 'een gevulde broodmand')
        walk(game, second.START)
        act(game, 'quest inleveren', '19 koperstukken')
        game = terminal.Game(name)
        walk(game, destination)
        act(game, 'kijk', meal)
        act(game, story.SET_DOWN, 'staat al op de afgesproken tafel')
        assert not game.s['foundation']['journeys']
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)
        assert purse.purse_value(game.s['foundation']) == 32

print('PASS: both Sundabar tables, actual protected delivery after a reload, visible gathering and free access')
