"""Regression checks for read-only help, save selection and campaign progress."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import shutil
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game.language.answer_quality import grade
from game.language import handbook
from game.story import silver_marches
from game import terminal


def run(game, command):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command)
    return output.getvalue()


def cli(install, commands, *args):
    result = subprocess.run(
        [sys.executable, str(install / 'terminal.py'), *args],
        input='\n'.join(commands) + '\n', capture_output=True, text=True, timeout=15,
        env={**os.environ, 'NO_COLOR': '1', 'PYTHONIOENCODING': 'utf-8'},
    )
    assert result.returncode == 0 and not result.stderr, (result.stdout, result.stderr)
    return result.stdout


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder) / 'saves', BACKUPS=Path(folder) / 'saves/backups',
):
    start, second = silver_marches.STAGES[:2]
    state = terminal.fresh()
    terminal.persist('player', state)
    game = terminal.Game('player')
    card = run(game, 'personage')
    assert '[---------------] 0/15' in card
    assert all(stage.TITLE not in card for stage in silver_marches.STAGES)
    assert 'Mara' not in card
    game.s['room'] = start.START
    run(game, 'quest neem ' + start.KEY)
    assert 'Huidig hoofdstuk · ' + start.TITLE in run(game, 'personage')
    assert second.TITLE not in run(game, 'personage')
    observed, pending = start.sources
    game.s['room'] = observed.room
    run(game, observed.command)
    assert terminal.Game('player').s['trackedQuest'] == start.KEY
    run(game, 'quest stop')
    game = terminal.Game('player')
    snapshot = deepcopy(game.s)
    save_path = terminal.SAVES / 'player.json'
    original = save_path.read_bytes()
    stand = run(game, 'quest stand 1')
    assert '[1/2 bronnen]' in stand and observed.text in stand and pending.text not in stand
    assert 'Typ quest volg 1' in stand and pending.command in stand
    assert 'Te voet:' in run(game, 'quest route stand 1')
    assert 'het dorp' in run(game, 'handboek lidwoorden')
    assert 'woordenboek' in run(game, 'handboek woorden')
    assert 'brief —' in run(game, 'woordenboek de brief')
    assert 'deelwoord geschreven' in run(game, 'woordenboek schrijven')
    word_order = run(game, 'handboek woordvolgorde')
    for level, incorrect in {
        'A1': 'Ik vandaag ga naar het dorp.',
        'A2': 'Gisteren ik heb een brief geschreven.',
        'B1': 'Ik bleef thuis omdat regende het hard.',
        'B2': 'Hoewel de brug gesloten was, we vonden een andere route.',
    }.items():
        sample = handbook.MODELS[level]
        assert sample in word_order
        assert grade(sample, [sample]) == 'correct'
        assert grade(incorrect, [sample]) != 'correct'
    with patch('builtins.input', return_value='stop'):
        assert 'Modelzin' not in run(game, 'zinnen')
    assert save_path.read_bytes() == original and game.s == snapshot
    run(game, 'quest volg ' + start.TITLE)
    assert 'het achterpad —' in run(game, 'handboek woorden')
    assert 'Hoofdverhaal' not in terminal.prompt_text(game.s, game.room)

    with patch.dict(terminal.SENTENCE_MODELS, {game.room['district']: handbook.MODELS['A2']}):
        with patch('builtins.input', side_effect=[
            'Gisteren ik heb een brief geschreven.', handbook.MODELS['A2'],
        ]):
            exercise = run(game, 'zinnen')
    assert 'Nog niet dezelfde woordvolgorde' in exercise and 'Correct!' in exercise
    assert game.s['sentenceProgress'][game.room['district']]['order'] == 1

    # Stable acceptance numbers cross pages and filters. Campaign unit fixtures
    # only exercise the display. Full progression is covered by the campaign tests.
    legacy = [quest['id'] for room in terminal.ROOMS.values() for quest in room.get('quests', [])][:13]
    game.s['acceptedQuests'].extend(legacy)
    game.s['foundation'][start.KEY]['complete'] = True
    game.s['done'].extend(legacy[:3])
    default = run(game, 'quest lijst')
    assert len(re.findall(r'^\d+\. ', default, re.M)) == 8
    assert 'Volgende pagina' in default
    assert re.search(r'^9\. ', run(game, 'quest lijst 2'), re.M)
    assert re.findall(r'^(\d+)\. ', run(game, 'quest lijst afgerond'), re.M) == ['1', '2', '3', '4']
    assert re.search(r'^5\. ', run(game, 'quest lijst open'), re.M)
    assert 'bestaat niet' in run(game, 'quest lijst open 99')
    assert 'Afgerond' in run(game, 'quest stand 1')
    run(game, 'quest volg 9')
    assert game.s['trackedQuest'] == game.s['acceptedQuests'][8]
    assert terminal.Game('player').s['trackedQuest'] == game.s['trackedQuest']
    for stage in silver_marches.STAGES:
        if stage != silver_marches.PRIVATE_CHAPTER:
            game.s['foundation'][stage.KEY] = {'complete': True, 'result': 'PRIVATE OUTCOME'}
    text = run(game, 'personage')
    assert '[###############] 15/15' in text and 'gesprek met Mara beschikbaar' in text
    assert 'PRIVATE OUTCOME' not in text and silver_marches.PRIVATE_CHAPTER.TITLE not in text
    game.s['foundation'][silver_marches.PRIVATE_CHAPTER.KEY] = {'complete': True}
    assert 'gesprek met Mara afgerond' in run(game, 'personage')
    assert '[###############] 15/15' in run(game, 'personage')

    # A real terminal process uses files relative to its install, independently
    # of the current working directory and of the in-process fixture above.
    install = Path(folder) / 'install'
    install.mkdir()
    shutil.copy2(ROOT / 'terminal.py', install)
    shutil.copytree(ROOT / 'game', install / 'game', ignore=shutil.ignore_patterns('__pycache__'))
    created = cli(install, ['nieuw', 'Gezond', '1', 'mens', 'ontdekkingsreiziger', 'stop'])
    assert 'Personage aangemaakt: Gezond' in created
    slots = install / 'saves'
    envelope = json.loads(next(slots.glob('*.json')).read_bytes())
    envelope['state']['room'] = 'bad_room'
    envelope['state']['profile']['name'] = 'Beschadigd'
    damaged_files = {'badroom': json.dumps(envelope).encode(), 'broken': b'{unreadable', 'scalar': b'[]'}
    for slot, payload in damaged_files.items():
        (slots / f'{slot}.json').write_bytes(payload)
    error = cli(install, ['broken', 'scalar', 'Gezond', 'personage', 'stop'], '--slot', 'badroom')
    assert 'Ongeldige kamer' in error and 'geen leesbare JSON' in error and 'Onbekend opslagformaat' in error
    assert 'saves/backups/' in error and 'Naam: Gezond' in error
    for slot, payload in damaged_files.items():
        assert (slots / f'{slot}.json').read_bytes() == payload
        assert not list((slots / 'backups').glob(f'{slot}_*.json'))

print('PASS: character progress, stable journal pages, saved evidence and next route, handbook, and safe invalid-save selection')
