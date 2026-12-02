"""Replay a full campaign using the installed command line and ordinary character setup."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_council as council
from taalreiziger.story import marches_felbarr
from taalreiziger.quests import ordinary_lives
from taalreiziger.quests import music_and_markets
from taalreiziger.quests import luskan_apprentice
from taalreiziger.quests import sundabar_table
from taalreiziger.story.marches_inland import REFUGE
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def build_replay(slot_dir, mixed=False):
    commands = []

    def send(game, command, expected=''):
        commands.append(command)
        with redirect_stdout(StringIO()) as transcript:
            assert game.run(command), command
        output = transcript.getvalue()
        assert expected in output, (command, expected, output)
        return output

    def walk(game, destination):
        route = journey_planner.find_route(
            game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
            lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
        )
        assert route is not None
        for step in route:
            assert step.walking
            send(game, step.command)
        assert game.s['room'] == destination

    with patch.multiple(terminal, SAVES=slot_dir, BACKUPS=slot_dir / 'backups'):
        terminal.persist('path', terminal.fresh())
        game = terminal.Game('path')
        send(game, 'ga leerportaal waterdeep')
        send(game, 'quest route ' + silver_marches.TITLE, silver_marches.STAGES[0].location)
        def play(stage, answer):
            walk(game, stage.START)
            lead = quest_system.opening(stage.KEY)
            send(game, lead.command or 'praat', 'quest neem ' + stage.TITLE)
            send(game, 'quest neem ' + stage.TITLE, 'Opdracht aanvaard:')
            send(game, 'quest route bron', stage.available_sources(game.s)[0].command)
            for source in stage.available_sources(game.s):
                walk(game, source.room or stage.START)
                send(game, source.command, source.text)
            walk(game, stage.START)
            send(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
            if physical := stage.required_action:
                walk(game, physical.room)
                send(game, physical.command, physical.done)
                walk(game, stage.START)
            if stage.KEY == sundabar_table.BREAD:
                send(game, sundabar_table.CARRY, 'Je neemt de broodmand')
                walk(game, sundabar_table.OVEN)
                send(game, sundabar_table.SET_DOWN, 'Je zet de mand op de tafel')
                walk(game, stage.START)
            send(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))

        side_stories = {
            silver_marches.SHELTER: ordinary_lives.LOST_DOG.STAGES,
            'marches:luskan': music_and_markets.LUSKAN_STORY.STAGES + luskan_apprentice.STAGES,
            'marches:sundabar': sundabar_table.STAGES,
        }
        for stage in silver_marches.STAGES:
            if mixed:
                for sidestage in side_stories.get(stage.KEY, ()):
                    play(sidestage, sidestage.answers[0])
            answer = {
                marches_felbarr.TERMS: 'proef liga later',
                marches_felbarr.CLOSURE: 'overleefd ontmoeten',
                council.DECISION: 'liga reizigers',
            }.get(stage.KEY, stage.answers[0])
            play(stage, answer)
        if mixed:
            walk(game, luskan_apprentice.QUAY)
            send(game, 'kijk', music_and_markets.QUAY_MEAL)
            send(game, 'kijk', luskan_apprentice.CORRECTED)
        send(game, 'verzameling opvangkaart', council.RENEWED)
        walk(game, REFUGE)
    return commands


def cli(install, commands, *args):
    result = subprocess.run(
        [sys.executable, str(install / 'terminal.py'), *args],
        cwd=install.parent, input='\n'.join(commands) + '\n', text=True, capture_output=True,
        timeout=60, env={**os.environ, 'NO_COLOR': '1', 'PYTHONIOENCODING': 'utf-8'},
    )
    assert result.returncode == 0, result.stderr
    assert not result.stderr
    assert 'Onbekend commando' not in result.stdout
    return result.stdout


with TemporaryDirectory() as folder:
    sandbox = Path(folder)
    install = sandbox / 'De Taalreiziger'
    shutil.copytree(ROOT, install, ignore=shutil.ignore_patterns('saves', '__pycache__', '.git'))
    assert not (install / 'saves').exists()
    walkthrough = build_replay(sandbox / 'route-planner')
    opening = cli(install, ['nieuw', 'Routeproef', '4', 'halfling', 'ontdekkingsreiziger', 'help quest', *walkthrough, 'stop'])
    assert terminal.RELEASE not in opening
    assert 'Typ help voor de categorieën' in opening
    assert 'Personage aangemaakt: Routeproef' in opening
    assert 'Zilvermarsen: quest spoor voor je volgende stap' in opening
    assert opening.count('Opdracht aanvaard:') == len(silver_marches.STAGES)
    assert council.RENEWED in opening

    closing = cli(install, ['personage', 'kijk', 'vul fles', 'verzameling opvangkaart', 'stop'], '--slot', 'Routeproef')
    assert 'Ras: halfling' in closing
    assert 'drinkwater klaar' in closing
    assert 'Je vult je lege fles' in closing
    assert council.RENEWED in closing
    saved = list((install / 'saves').glob('*.json'))
    assert len(saved) == 1
    state = json.loads(saved[0].read_text())['state']
    assert all(quest_system.done(state, stage.KEY) for stage in silver_marches.STAGES)
    assert state['wilderness']['water'] == 1
    assert 'Routeproef (' in cli(install, [], '--list')
    if output := os.environ.get('TAALREIZIGER_TEST_TRANSCRIPT'):
        Path(output).write_text(opening + '\n--- RELOAD ---\n' + closing, encoding='utf-8')


    # An actual CLI character can play local arcs in between campaign chapters.
    mixed = build_replay(sandbox / 'mixed-planner', mixed=True)
    mixed_output = cli(install, ['nieuw', 'Gemengd', '1', 'dwerg', 'ontdekkingsreiziger', *mixed, 'stop'])
    assert mixed_output.count('Opdracht aanvaard:') == len(silver_marches.STAGES) + 7
    assert ordinary_lives.REUNITED in mixed_output
    assert sundabar_table.OVEN_MEAL in mixed_output
    resumed = cli(install, ['verzameling opvangkaart', 'stop'], '--slot', 'Gemengd')
    assert council.RENEWED in resumed

    # Check the loading names and race display through character setup for every
    # remaining race without changing the already tested campaign characters.
    for race in ('mens', 'elf', 'gnoom'):
        name = 'Controle-' + race
        start = cli(install, ['nieuw', name, '1', race, 'ontdekkingsreiziger', 'personage', 'stop'])
        assert f'Personage aangemaakt: {name}' in start
        assert f'Ras: {race}' in cli(install, ['personage', 'stop'], '--slot', name)
    assert len(list((install / 'saves').glob('*.json'))) == 5

print('PASS: two clean terminal campaign replays, seven interleaved stages, all five player races and named save/reload')
