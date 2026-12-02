"""Both outcomes in three independent stories and their shared legacy locations."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import music_and_markets as stories
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def act(game, command, expected=''):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    assert expected in message, (command, expected, message)
    return message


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


def play(game, stage, wrong, answer, outcome):
    walk(game, stage.START)
    act(game, 'quest neem ' + stage.TITLE, stage.TITLE)
    act(game, 'quest antwoord ' + answer, 'Lees eerst beide bronnen')
    for source in stage.sources:
        walk(game, source.room or stage.START)
        act(game, source.command, source.text)
    walk(game, stage.START)
    before = purse.purse_value(game.s['foundation'])
    act(game, 'quest antwoord ' + wrong, stage.feedback)
    act(game, 'quest antwoord ' + answer, outcome)
    act(game, 'quest inleveren', outcome)
    assert purse.purse_value(game.s['foundation']) == before + stage.reward
    act(game, 'quest inleveren', outcome)
    assert purse.purse_value(game.s['foundation']) == before + stage.reward


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for use_alternative in (False, True):
        name = f'wide{int(use_alternative)}'
        terminal.persist(name, terminal.fresh())
        game = terminal.Game(name)
        act(game, 'ga leerportaal waterdeep')
        music_start = stories.MUSIC.STAGES[0]
        play(game, music_start, 'voor de middag een kort wijsje', music_start.answers[0], music_start.result)
        stage = stories.MUSIC.STAGES[1]
        answers, outcome = (stage.alternatives[0] if use_alternative else (stage.answers, stage.result))
        play(game, stage, 'een wijsje alleen luid', answers[0], outcome)
        game = terminal.Game(name)
        act(game, 'kijk', 'Sam speelt alleen' if use_alternative else 'De zaal blijft nog even stil')
        walk(game, stories.CLOAKS)
        act(game, 'kijk', 'volgende week' if use_alternative else 'Nela zacht te bedanken')
        for story, invalid, site in (
            (stories.LUSKAN_STORY, 'regen kade brood', stories.LUSKAN if use_alternative else stories.LUSKAN_QUAY),
            (stories.LEILON_STORY, 'afdak vader lang', stories.LEILON),
        ):
            stage = story.STAGES[0]
            answers, outcome = (stage.alternatives[0] if use_alternative else (stage.answers, stage.result))
            play(game, stage, invalid, answers[0], outcome)
            game = terminal.Game(name)
            walk(game, site)
            act(game, 'kijk', outcome)

        assert not any(quest_system.done(game.s, stage.KEY) for stage in silver_marches.STAGES)
        assert not game.s['foundation']['journeys']

print('PASS: rehearsal, performance or postponement, and both local meetings from new characters')
