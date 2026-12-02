"""Use the terminal entry point to play new stages through established rooms."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game.engine import purse
from game.engine import journey_planner
from game.quests import quest_system
from game import terminal


def walk(origin, destination):
    route = journey_planner.find_route(origin, destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                       lambda _a, _b: False)
    assert all(step.walking for step in route)
    return [step.command for step in route]


expected_rooms = {
    'market_allocation:receipt': {'fd_wd_ext01'},
    'exhibition_loan:intake': {'fd_nw_market'},
    'exhibition_loan:permission': {'fd_ll_workshop'},
    'adbar_kitchen:request': {'fd_ca_r10'},
    'neighbourhood_lesson:arrival': {'fd_nw_ext05'},
    'waiting_time_study:read': {'fd_wd_study'},
    'listening_survey:count': {'fd_sm_public_reading'},
}
for key, rooms in expected_rooms.items():
    assert rooms <= {source.room for source in quest_system.LOCAL_QUESTS[key].sources}


def session(directory, lines, *args):
    return subprocess.run(
        [sys.executable, 'terminal.py', *args], cwd=directory,
        env={**os.environ, 'NO_COLOR': '1'}, input='\n'.join(lines)+'\n',
        capture_output=True, text=True, check=True,
    ).stdout


with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    shutil.copy2(ROOT / 'terminal.py', directory)
    shutil.copytree(ROOT / 'game', directory / 'game', ignore=shutil.ignore_patterns('__pycache__'))
    name = 'Nieuwe reiziger'
    output = session(directory, [
        'nieuw', name, '1', 'mens', 'ontdekkingsreiziger',
        'ga leerportaal waterdeep',
        'quest route acht vellen voor de markt',
        *walk('fd_wd_gate','wd_paper_dock'),
        'quest neem', 'quest route bron', 'quest route bron 1',
        'o', 'onderzoek controlekaart', 'w',
        'quest antwoord 8 4',
        'z', 'onderzoek ontvangstbon', 'n',
        'quest antwoord 8 4', 'quest inleveren',
        *walk('wd_paper_dock','fd_wd_stop'),
        'reis neverwinter gewone',
        'quest route voor het eerst naar de buurtles',
        *walk('fd_nw_stop','nw_lesson_welcome'),
        'quest neem', 'praat mila over haar eerste les',
        'quest antwoord lotte bank', 'z', 'onderzoek startbord', 'n',
        'quest antwoord lotte bank', 'quest inleveren', 'stop',
    ])
    for fragment in (
        f'Personage aangemaakt: {name}', 'Het kantoor voor zeetransport ten zuiden',
        'Commando bij de bron: onderzoek de ontvangstbon', 'Gelost: twaalf vellen.', 'Acht vellen zijn vrijgegeven',
        'Je reist 48 uur met de karavaan naar Neverwinter.',
        'De kleine stadsbibliotheek', 'Lotte wacht bij de bank.', 'Mila vindt Lotte bij de bank',
    ):
        assert fragment.casefold() in output.casefold(), fragment
    assert output.count('Lees eerst beide bronnen.') == 2
    profile, = (directory/'saves').glob('slot_*.json')
    state = json.loads(profile.read_text())['state']
    assert [entry['task'] for entry in state['foundation']['learning_evidence']] == [
        'market_allocation:receipt', 'neighbourhood_lesson:arrival',
    ]
    assert purse.purse_value(state['foundation']) == 300 + 12 - 40 + 8
    resumed = session(directory, ['quest route voor het eerst naar de buurtles', 'stop'], '--slot', name)
    assert 'Ik wil graag meedoen' in resumed
    print('PASS: from a new character, use required clues in the old shipping office and library, complete both stages and resume.')
