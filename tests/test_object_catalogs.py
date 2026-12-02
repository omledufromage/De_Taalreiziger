"""Validate catalog references and play an explicitly placed portable object."""
import json
import os
from pathlib import Path
import shutil
from subprocess import run
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from tools.project_copy import copy_project
from taalreiziger.paths import DATA_DIR, PROJECT_ROOT
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)
from tools.build_world import WorldBuildError, export_world
from taalreiziger.records import objects
from taalreiziger.quests import quest_system
from taalreiziger.quests.linked_quest import Stage


assert all(isinstance(quest_system.LOCAL_QUESTS[key], Stage)
           for key in objects.placements('quest_items.json'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


with TemporaryDirectory() as folder:
    install = Path(folder)
    copy_project(install)
    data = install / DATA_REL
    region_file = data / 'regions' / 'het-dorpsplein.json'
    region = json.loads(region_file.read_text(encoding='utf-8'))
    square = next(room for room in region['rooms'] if room['id'] == 'r0_0_0')
    catalogue = data / 'items' / 'example.json'
    write(catalogue, {
        'oefenkaart': {'nl': 'de oefenkaart', 'en': 'practice card',
                      'description': 'Op de kaart staat een plattegrond.', 'price': 3, 'buyback': 1}
    })
    # A definition alone leaves the world export byte-for-byte intact.
    export_world(data, check=True)

    square['items'] = ['missing_item']
    write(region_file, region)
    original = (data / 'world_export.json').read_bytes()
    try:
        export_world(data)
    except WorldBuildError as error:
        assert all(word in str(error) for word in ('het-dorpsplein.json', 'r0_0_0', 'missing_item'))
    else:
        raise AssertionError('An unknown object placement should fail the build')
    assert (data / 'world_export.json').read_bytes() == original

    square['items'] = [{'ref': 'oefenkaart', 'id': 'plein_kaart'}]
    second = next(room for room in region['rooms'] if room['id'] == 'r0_0_4')
    second['items'] = [{'ref': 'oefenkaart', 'id': 'straat_kaart'}]
    write(region_file, region)
    export_world(data)

    def play(commands, *args):
        return run([sys.executable, 'terminal.py', *args], cwd=install,
                   env={**os.environ, 'NO_COLOR': '1'},
                   input='\n'.join(commands) + '\n', capture_output=True,
                   check=True, text=True).stdout

    output = play(['nieuw', 'Catalogusproef', '', '', '', 'vertelling uit', 'neem', 'onderzoek oefenkaart',
                   'neem oefenkaart', 'zuid', 'neem oefenkaart', 'inventaris', 'stop', ''])
    assert 'Welk voorwerp wil je meenemen?' in output
    assert 'Je bekijkt de oefenkaart. Op de kaart staat een plattegrond.' in output
    assert output.count('Gevonden: de oefenkaart') == 2
    assert '1. [*2] oefenkaart' in output
    save, = (install / 'saves').glob('*.json')
    saved = save.read_bytes()
    state = json.loads(saved)['state']
    assert state['inventory'] == ['plein_kaart', 'straat_kaart']
    assert state['inventory_refs'] == {'plein_kaart': 'oefenkaart', 'straat_kaart': 'oefenkaart'}
    assert not state['done']
    assert 'Spel opslaan? (J/n)' in output and 'Voortgang opgeslagen' in output

    discarded = play(['noord', 'oost', 'quit', 'maybe', 'n'], '--slot', 'Catalogusproef')
    assert discarded.count('Spel opslaan? (J/n)') == 2
    assert 'Deze sessie is niet opgeslagen.' in discarded
    assert save.read_bytes() == saved
    committed = play(['noord', 'stop', ''], '--slot', 'Catalogusproef')
    assert 'Voortgang opgeslagen' in committed and json.loads(save.read_bytes())['state']['room'] == 'r0_0_0'
    listing = play(['oost', 'oost', 'prijzen', 'koop oefenkaart', 'stop', 'n'], '--slot', 'Catalogusproef')
    assert 'Dit artikel staat niet op de prijslijst.' in listing

print('PASS: inert definitions, validated references, reusable item instances, and Yes/No quit persistence')
