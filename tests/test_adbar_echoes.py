"""Follow the echoes as a new traveller, with and without previous magic gear."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_echoes as story
from taalreiziger.engine import journey_planner
from taalreiziger.engine import magic_items
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal
from taalreiziger.engine.world_clock import advance_clock, clean_clock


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
        name = 'amulet' if gear else 'foot'
        save = terminal.fresh()
        save['foundation']['purse'] = purse.from_legacy(0)
        if gear:
            save['foundation'].setdefault('narrative_cases', {})['karavaan'] = {'complete': True}
        terminal.persist(name, save)
        game = terminal.Game(name)
        act(game, 'ga leerportaal waterdeep')
        walk(game, story.NOTICE)
        act(game, 'quest neem ' + story.STAGES[0].TITLE, story.STAGES[0].goal)
        act(game, story.STAGES[0].sources[0].command, 'mijn kousen')

        if gear:
            walk(game, story.LANDING)
            current = clean_clock(game.s['worldClock'])['minute']
            advance_clock(game.s, (14 * 60 - current) % 1440)
            act(game, 'gebruik amulet', 'De amulet blijft koud')
            advance_clock(game.s, 2 * 60)
            act(game, 'gebruik amulet', 'ten westen')
            act(game, 'west')
            act(game, story.HELPER, 'naast de deur', 'Bron genoteerd')
            act(game, 'bekijk gerte', 'Ze laat de doorgang vrij')
        else:
            walk(game, story.GALLERY)
            act(game, story.WALL, 'Naast de deur hoor je')

        walk(game, story.NOTICE)
        act(game, 'quest antwoord achter de deur kom beneden', story.STAGES[0].feedback)
        act(game, 'quest antwoord naast de deur ik sta op mijn kousen', story.FOUND)
        act(game, 'quest inleveren', story.FOUND)
        walk(game, story.BENCH)
        act(game, story.PLACE_LAMP, 'Kijk eerst')
        act(game, 'quest neem ' + story.STAGES[1].TITLE)
        act(game, story.STAGES[1].sources[0].command, 'uiteinde')
        walk(game, story.LANDING)
        act(game, story.STAGES[1].sources[1].command, 'droge plek')
        act(game, 'west')
        act(game, 'quest antwoord midden in de gang door de deur', story.STAGES[1].feedback)
        act(game, 'quest antwoord bij de bank naar het licht', story.REUNION)
        act(game, 'quest inleveren', 'Voer eerst de afgesproken handeling uit', story.PLACE_LAMP)
        act(game, story.PLACE_LAMP, 'De doorgang blijft vrij')
        game = terminal.Game(name)
        act(game, 'quest inleveren', story.REUNION)
        act(game, 'kijk', 'kleine deur blijft dicht')
        act(game, 'quest inleveren', story.REUNION)
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in story.STAGES)
        walk(game, story.NOTICE)
        act(game, story.COMFORT, 'naast Elsa zitten')
        act(game, 'bekijk jaar', 'een dwergenkind')
        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)
        evidence = game.s['foundation']['learning_evidence'][0]
        assert evidence.get('hulpmiddelen', []) == (['amulet'] if gear else [])
        assert not game.s['foundation']['journeys']

print('PASS: dark Adbar side story, alternative witness, real lantern action and unchanged quest requirements')
