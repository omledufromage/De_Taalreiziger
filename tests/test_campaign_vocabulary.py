"""Glossaries and source markers help without changing quest progress."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_echoes
from taalreiziger.quests import local_approaches
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.quests import luskan_apprentice
from taalreiziger.story import marches_south
from taalreiziger.quests import music_and_markets
from taalreiziger.quests import ordinary_lives
from taalreiziger.story import silver_marches
from taalreiziger.quests import sundabar_table
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    for fragment in expected:
        assert fragment in text, (command, fragment, text)
    return text


for module in (silver_marches, marches_south, ordinary_lives, music_and_markets,
               local_approaches, adbar_echoes, luskan_apprentice, sundabar_table):
    assert all(stage.glossary() for stage in module.STAGES), module
    for stage in module.STAGES:
        assert all(term and meaning for term, meaning in stage.glossary())

with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    save = terminal.fresh()
    save['room'] = ordinary_lives.GARDEN
    terminal.persist('glossary', save)
    game = terminal.Game('glossary')
    stage = ordinary_lives.LOST_DOG.STAGES[0]
    act(game, 'quest neem ' + stage.TITLE, 'quest woorden')
    initial = deepcopy(game.s)
    act(game, 'quest woorden', 'het afdak — canopy', 'de linkervoorpoot — front left paw')
    act(game, 'vertaal linkervoorpoot', 'de linkervoorpoot — front left paw')
    act(game, 'quest route bron', '[te bezoeken]', 'EN-hulp na waarneming')
    act(game, 'quest vertaal bron 1', 'Lees of beluister de aanwijzing eerst ter plaatse')
    assert game.s == initial
    act(game, stage.sources[0].command, 'linkervoorpoot')
    game = terminal.Game('glossary')
    summary = act(game, 'quest route bron', '[genoteerd]', '[te bezoeken]')
    assert 'praat naima over haar hond' in next(line for line in summary.splitlines() if '[genoteerd]' in line)
    act(game, 'quest route bron 1', 'Deze aanwijzing staat al genoteerd')
    act(game, 'quest antwoord afdak witte linkervoorpoot', 'Lees eerst beide bronnen')
    assert purse.purse_value(game.s['foundation']) == purse.purse_value(initial['foundation'])
    assert not game.s['foundation']['learning_evidence']
    act(game, 'quest vertaal bron 1', 'EN — Naima’s dog is missing')
    game = terminal.Game('glossary')
    act(game, 'quest vertaal bron 1', 'white left front paw')
    task = game.s['foundation'][stage.KEY]
    assert task['source_translation_help'] == [stage.sources[0].command]
    assert len(task['sources']) == 1

    def walk(destination):
        route = journey_planner.find_route(
            game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
            lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
        )
        assert route is not None
        for step in route:
            assert step.walking
            act(game, step.command)
        assert game.s['room'] == destination
    walk(ordinary_lives.SHED)
    act(game, stage.sources[1].command, 'witte achterpoten')
    walk(stage.START)
    act(game, 'quest antwoord afdak witte linkervoorpoot', stage.result)
    act(game, 'quest inleveren', '1 zilverstuk')
    before = deepcopy(game.s)
    act(game, 'quest vertaal bron 2', 'two white hind paws')
    assert game.s == before
    assert game.s['foundation']['learning_evidence'][-1]['source_translation_help'] == [stage.sources[0].command]


print('PASS: contextual glossaries, recorded optional English help, source states and no early credit')
