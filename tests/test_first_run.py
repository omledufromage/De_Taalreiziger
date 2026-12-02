"""Use the real terminal entry point for every race and specialization."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game.engine.professions import RACES, SPECIALISATIONS


def session(folder, lines, *args, width=80):
    return subprocess.run(
        [sys.executable, 'terminal.py', *args],
        cwd=folder, env={**os.environ, 'NO_COLOR': '1', 'COLUMNS': str(width)},
        input='\n'.join(lines)+'\n', capture_output=True, text=True, check=True,
    ).stdout


with TemporaryDirectory() as temp:
    folder = Path(temp)
    shutil.copy2(ROOT / 'terminal.py', folder)
    shutil.copytree(ROOT / 'game', folder / 'game', ignore=shutil.ignore_patterns('__pycache__'))

    for race, specialization in zip(RACES, SPECIALISATIONS, strict=True):
        name = f'Releasetest {race}'
        output = session(folder, [
            'nieuw', name, '1', race, specialization,
            'oost', 'bekijk joren', 'onderzoek de wegwijzer',
            'prompt uitgebreid', 'lidwoorden uit', 'stop',
        ])
        assert f'Personage aangemaakt: {name}' in output
        assert 'Hedendaagse oefensituatie' in output
        assert 'Hier staat een wegwijzer. (Typ onderzoek wegwijzer.)' in output
        assert 'Bewaker Joren: Joren is' in output
        assert 'Je bekijkt de wegwijzer' in output
        assert 'Kamers ' in output and 'Aangenomen ' in output
        assert 'DE/HET-markering uit.' in output

        resumed = session(folder, ['personage', 'lidwoorden', 'stop'], '--slot', name)
        assert 'De stadspoort [Waterdeep]' in resumed
        assert 'DE/HET-markering uit.' in resumed
        save = next(
            data['state'] for path in (folder/'saves').glob('slot_*.json')
            if (data := json.loads(path.read_text()))['state']['profile']['name'] == name
        )
        assert save['profile']['race'] == race and save['profile']['specialisation'] == specialization
        assert save['room'] == 'fd_wd_gate' and save['promptMode'] == 'uitgebreid'
        assert save['magicSettings']['nouns'] is False
        print(f'PASS {race} / {specialization}: create, Waterdeep exit, inspect, customize and reload')

    listing = session(folder, [], '--list')
    assert all(f'Releasetest {race}' in listing for race in RACES)
    assert 'Kronieken van Faerûn' not in listing

    existing_saves = set((folder / 'saves').glob('*.json'))
    cancelled = session(folder, ['nieuw', 'Afgebroken', '1', 'help'])
    assert 'RASSEN' in cancelled and 'Personage aangemaakt:' not in cancelled
    assert set((folder / 'saves').glob('*.json')) == existing_saves

    output = session(folder, [
        'verkeerd', 'nieuw', '', 'Releasetest mens', 'Nieuwe reiziger', '9', '2',
        'help', 'help elf', 'help klassen', 'help onbekend', 'onbekend', ' ELF ',
        '?', 'hulp rassen', 'help onderzoeker', 'geen klasse', 'ONDERZOEKER',
        'help', 'help personage', 'hulp quest', 'help kijk', 'help ga',
        'help kaart', 'help inventaris', 'help specialisatie', 'help loopbaan',
        'help handboek', 'help oefen', 'help onbekend', 'personage', 'stop',
    ])
    assert output.count('Kronieken van Faerûn') == 1
    assert output.index('De oorlog om de Zilvermarsen is voorbij.') < output.index('Personage > ')
    assert output.count('Nieuwe naam > ') == 3
    assert output.count('Keuze [1] > ') == 2
    assert output.count('Ras [mens] > ') == 6
    assert output.count('Specialisatie [ontdekkingsreiziger] > ') == 5
    assert output.count('Ongeldige keuze.') == 4
    assert 'Ongeldige naam.' in output and 'Die naam is niet beschikbaar.' in output
    assert 'Geen uitleg voor die naam.' in output and 'Geen hulppagina voor dit commando.' in output
    assert all(f'  {name}: ' in output for name in (*RACES, *SPECIALISATIONS))
    assert 'Ras [mens] > Nederlands\nelf: Denk aan' in output
    assert 'Specialisatie [ontdekkingsreiziger] > Nederlands\nonderzoeker: Vergelijk bronnen' in output
    assert 'English\nelf: Think of a connection' in output
    assert 'English\nonderzoeker: Compare sources' in output
    assert 'help ontwikkeling' in output and output.count('\n\nZie ook: ') == 10
    assert '\n\nZie ook: quest, inventaris, specialisatie, loopbaan.' in output
    assert 'Personage aangemaakt: Nieuwe reiziger' in output
    new_saves = set((folder / 'saves').glob('*.json')) - existing_saves
    assert len(new_saves) == 1
    assert json.loads(new_saves.pop().read_text())['state']['profile'] == {
        'name': 'Nieuwe reiziger', 'gender': 'female', 'race': 'elf',
        'specialisation': 'onderzoeker',
    }

    defaults = session(folder, ['nieuw', 'Standaardreiziger', '', '', '', 'personage', 'stop'])
    assert 'Ras: mens · Specialisatie: ontdekkingsreiziger' in defaults
    wide = session(folder, ['help personage', 'stop'], '--slot', 'Nieuwe reiziger', width=100)
    lines = wide.splitlines()
    header = next(line for line in lines if 'Nederlands' in line and '│ English' in line)
    assert len(header) <= 100 and 'PERSONAGE' in wide and '│ CHARACTER' in wide
    assert any('Zie ook:' in line and '│ See also:' in line for line in lines)
    narrow = session(folder, ['help personage', 'stop'], '--slot', 'Nieuwe reiziger', width=65)
    assert 'Nederlands\nPERSONAGE' in narrow and 'English\nCHARACTER' in narrow
    assert '\n\nZie ook: quest, inventaris, specialisatie, loopbaan.' in narrow
    print('PASS opening, creation help, same-step retry, defaults and command help')


with TemporaryDirectory() as tmp:
    install = Path(tmp)
    shutil.copy2(ROOT / 'terminal.py', install)
    shutil.copytree(ROOT / 'game', install / 'game', ignore=shutil.ignore_patterns('__pycache__'))
    prefix = ['nieuw', 'Helpproef', '1', 'mens', 'ontdekkingsreiziger']
    index = session(install, [*prefix, 'help', 'praat mevrouw peeters', 'kijk', 'stop'])
    assert 'TERMINAL ·' not in index
    for category in ('beginnen', 'verkennen', 'reizen', 'opdrachten', 'spullen', 'ontwikkeling', 'leren'):
        assert f'help {category}:' in index
    assert '  quest: ' not in index
    assert 'Hier beschikbaar:' not in index
    assert 'Vind een voorwerp' not in index and 'Taaluitdaging' not in index
    assert '>> \nMevrouw Peeters:' in index
    assert '\n\n4 Alturiak 1490 DR' in index
    sections = session(install, ['help opdrachten', 'hulp spullen', 'help verkennen', 'stop'],
                       '--slot', 'Helpproef')
    assert sections.count('  quest: ') == 2
    assert '  quest aanbod:' not in sections and '  quest maak' not in sections
    assert '  maak [keuzes]:' in sections
    assert sections.count('  onderzoek: ') == 2
    assert '  onderzoek rugzak:' not in sections and '  reis <stad>:' not in sections
    grouped = session(install, ['help onderzoek', 'help reisplan', 'help newbie', 'stop'],
                      '--slot', 'Helpproef')
    assert 'onderzoek wegwijzer' in grouped and 'onderzoek rugzak' in grouped
    assert 'reisplan <stad> vermijd trappen' in grouped
    assert 'newbie off' in grouped and '8 XP in één beroep' in grouped
    quest = session(install, ['help quest route', 'help maak', 'stop'], '--slot', 'Helpproef')
    assert 'Dagboek en voortgang' in quest and 'Bronnen en routes' in quest
    assert 'quest route bron 2' in quest and 'quest lijst open 2' in quest
    assert 'Example for the dispatch tube: maak linnen was buiten.' in quest
    assert 'quest maak' not in quest
