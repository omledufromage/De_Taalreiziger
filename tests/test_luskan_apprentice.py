"""A false claim and honest mistake are distinguishable with ordinary evidence."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import luskan_apprentice as story
from taalreiziger.engine import magic_items
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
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
    for gear in (False, True):
        name = 'wear-ring' if gear else 'ordinary'
        save = terminal.fresh()
        if gear:
            save['foundation'].setdefault('narrative_cases', {})['verdwijning'] = {'complete': True}
        terminal.persist(name, save)
        game = terminal.Game(name)
        act(game, 'ga leerportaal waterdeep')
        if gear:
            act(game, 'draag ring', 'Je draagt de ring')
        check, repair = story.STAGES
        walk(game, story.MARKET)
        act(game, 'bekijk riske', 'een halfelf')
        act(game, 'quest neem ' + check.TITLE, check.TITLE)
        assert magic_items.CHIME not in act(game, check.sources[0].command, 'geen gezicht zien')
        walk(game, story.QUAY)
        act(game, 'bekijk otte', 'zijn werkjas')
        claim = act(game, story.OTTE_CLAIM, 'recht in haar gezicht')
        assert (magic_items.CHIME in claim) == gear
        walk(game, story.MARKET)
        act(game, 'quest antwoord riske op steiger marit', 'Lees eerst alle bronnen')
        walk(game, story.PIER)
        assert magic_items.CHIME not in act(game, check.sources[2].command, 'droeg samen met mij')
        walk(game, story.MARKET)
        act(game, 'quest antwoord riske bij mand elin', check.feedback)
        act(game, 'quest antwoord ' + check.answers[0], check.result)
        act(game, 'quest inleveren', check.result)
        walk(game, story.QUAY)
        act(game, 'quest neem ' + repair.TITLE, repair.TITLE)
        assert magic_items.CHIME not in act(game, story.OTTE_REPLY, 'geen gezicht')
        walk(game, story.MARKET)
        act(game, repair.sources[1].command, 'zelf kiezen')
        walk(game, story.QUAY)
        answer, result = (repair.alternatives[0][0][0], story.PRIVATE) if gear else (repair.answers[0], story.CORRECTED)
        act(game, 'quest antwoord ' + answer, result)
        act(game, 'quest inleveren', result)
        game = terminal.Game(name)
        assert magic_items.CHIME not in act(game, story.OTTE_CLAIM, 'kon het gezicht niet zien')
        if gear:
            walk(game, story.MARKET)
        act(game, 'kijk', result)
        act(game, story.RISKE_REPLY, 'eigen sjaal')
        assert all(quest_system.done(game.s, stage.KEY) for stage in story.STAGES)
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)
        assert purse.purse_value(game.s['foundation']) == 300 + sum(stage.reward for stage in story.STAGES)

print('PASS: Luskan ordinary or ring hearing, both corrections, unchanged coastal paths and persisted outcomes')
