"""S5: Complete a Belgian school exercise and visit three learning worlds."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, action, phrase=None, room=None):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(action)
    result = out.getvalue()
    if phrase:
        assert phrase in result, (action, result)
        print(f'> {action}')
        print(next(line for line in result.splitlines() if phrase in line))
    if room:
        assert game.s['room'] == room, (action, result)
    return result


def visit(game, gateway, index, destination, access):
    command(game, f'ga leerwereld {index}', access, destination)
    assert terminal.load('institutions')['room'] == destination
    command(game, 'reisplan Waterdeep', 'fysieke wereld', destination)
    command(game, 'ga terug naar de instelling', room=gateway)
    assert terminal.load('institutions')['room'] == gateway


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_gate'
    terminal.persist('institutions', save)
    game = terminal.Game('institutions')
    first_balance = purse.purse_value(game.s['foundation'])
    command(game, 'zuid', room='fd_wd_knowledge_court')
    command(game, 'zuid', 'Het Huis van de Taal', 'fd_wd_language_hall')
    command(game, 'zuid', 'hedendaags Belgisch Nederlands', 'fd_wd_modern_studio')
    command(game, 'zuid', room='fd_wd_school_desk')
    command(game, 'oost', room='fd_wd_school_notice')
    command(game, 'quest neem', 'Een afwezigheid correct melden [B1]')
    command(game, 'quest lees', 'verwittigt u de school vóór 09.00 uur')
    command(game, 'quest antwoord leraar', 'Nog niet juist')
    command(game, 'quest antwoord Het secretariaat!', 'Dat klopt.')
    game = terminal.Game('institutions')
    command(game, 'quest neem', 'Vraag 2:')
    command(game, 'quest antwoord de naam en de klas', 'Dat klopt.')
    command(game, 'quest antwoord nee', 'De drie feiten zijn gecontroleerd')
    game = terminal.Game('institutions')
    command(game, 'quest neem', 'Ga naar de schoolbalie')
    command(game, 'quest lees', 'schrijf')
    assert purse.purse_value(game.s['foundation']) == first_balance
    command(game, 'west', room='fd_wd_school_desk')
    command(game, 'quest inleveren', 'de melding is geregistreerd')
    command(game, 'quest inleveren', 'geen tweede betaling')
    assert purse.purse_value(game.s['foundation']) == first_balance + 25
    assert quest_system.done(game.s, 'lesson:schoolbericht')

    command(game, 'noord', room='fd_wd_modern_studio')
    command(game, 'noord', room='fd_wd_language_hall')
    command(game, 'noord', room='fd_wd_knowledge_court')
    command(game, 'west', room='fd_wd_museum')
    command(game, 'zuid', room='fd_wd_memorial_gallery')
    visit(game, 'fd_wd_memorial_gallery', 29, 'r28_0_0', 'Historische tentoonstelling')
    command(game, 'noord', room='fd_wd_museum')
    command(game, 'oost', room='fd_wd_knowledge_court')
    command(game, 'oost', room='fd_wd_library')
    command(game, 'zuid', room='fd_wd_fiction_gallery')
    visit(game, 'fd_wd_fiction_gallery', 27, 'r26_0_0', 'Fictieve boekenwereld')
    command(game, 'noord', room='fd_wd_library')
    command(game, 'west', room='fd_wd_knowledge_court')
    command(game, 'zuid', room='fd_wd_language_hall')
    command(game, 'oost', room='fd_wd_study')
    visit(game, 'fd_wd_study', 10, 'r9_0_0', 'Onderzoekssimulatie')
    command(game, 'west', room='fd_wd_language_hall')
    command(game, 'noord', room='fd_wd_knowledge_court')
    command(game, 'noord', room='fd_wd_gate')
    game = terminal.Game('institutions')
    assert game.s['room'] == 'fd_wd_gate'
    assert not game.s['foundation']['journeys']
    assert purse.purse_value(game.s['foundation']) == first_balance + 25
    assert quest_system.done(game.s, 'lesson:schoolbericht')
    evidence, = game.s['foundation']['learning_evidence']
    assert evidence['task'] == 'school_notice_absence' and evidence['attempts'] == 4

print('PASS: Belgian school report, two resume states, three labelled excursions and saved returns')
