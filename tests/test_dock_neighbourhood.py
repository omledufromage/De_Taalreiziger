"""Traverse the Waterdeep loop and verify both saved notice outcomes."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import dock_neighbourhood as dock
from taalreiziger.quests import quest_system
from taalreiziger import terminal

warehouse = 'fd_wd_ext04'
passage = 'fd_wd_ext08'
rooms = {key for key in terminal.ROOMS if key.startswith('fd_wd_dock_')}
assert len(rooms) == 7
inverse = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for key in rooms:
    for direction, neighbor in terminal.ROOMS[key]['exits'].items():
        assert terminal.ROOMS[neighbor]['exits'][inverse[direction]] == key


def command(game, *texts):
    result = StringIO()
    with redirect_stdout(result):
        for text in texts:
            assert game.run(text)
    return result.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp)/'backups'):
    for variant, answer in (('openbaar', 'openbaar een sjaal'), ('gesloten', 'gesloten via de huisbewaarder')):
        save = terminal.fresh()
        save['room'] = warehouse
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(variant, save)
        game = terminal.Game(variant)
        command(game, 'zuid')
        assert game.s['room'] == dock.START
        assert 'Loketbediende Hanne' in command(game, 'bekijk hanne')
        assert dock.TITLE + ' [B1]' in command(game, 'quest aanbod')
        command(game, 'quest neem')
        assert 'Lees eerst' in command(game, 'quest herken donkerblauw gele steek')
        assert 'Herken eerst' in command(game, 'quest kies ' + answer)
        command(game, 'oost')
        assert 'gele steek' in command(game, 'onderzoek de beschrijving')
        command(game, 'oost', 'zuid')
        assert 'Houd de trap vrij' in command(game, 'onderzoek het tekstplaatje')
        command(game, 'oost')
        assert 'Zelfcheck' in command(game, 'onderzoek oefenbriefje')
        command(game, 'noord')
        assert 'gesloten briefje' in command(game, 'bekijk afhaalkaart')
        assert 'Huisbewaarder Sef' in command(game, 'bekijk sef')
        command(game, 'oost')
        assert 'herkenningsdetail' in command(game, 'onderzoek huisregel')
        assert 'geen bericht' in command(game, 'onderzoek buurtbord')
        command(game, 'noord')
        assert game.s['room'] == passage
        command(game, *(['west'] * 4), 'zuid')
        assert game.s['room'] == dock.START
        assert 'binnenkant' in command(game, 'quest herken donkerblauw blauwe steek')
        assert 'genoeg' in command(game, 'quest herken donkerblauw met een gele steek')
        assert 'Lees de huisregel' in command(game, 'quest kies openbaar gele steek')
        assert 'Voorstel:' in command(game, 'quest kies ' + answer)
        assert purse.purse_value(game.s['foundation']) == 0
        game = terminal.Game(variant)
        assert not quest_system.done(game.s, dock.KEY)
        command(game, 'quest inleveren', 'quest inleveren')
        game = terminal.Game(variant)
        assert quest_system.done(game.s, dock.KEY)
        assert 'De eigenaar is verwittigd' in command(game, 'onderzoek het ontvangstboek')
        assert purse.purse_value(game.s['foundation']) == 24
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['uitkomst'] == variant and evidence['attempts'] == 4
        assert rooms <= set(game.s['visited'])
        command(game, 'oost', 'oost', 'oost')
        closed = command(game, 'onderzoek brievenvak')
        command(game, 'oost')
        public = command(game, 'bekijk buurtbord')
        assert ('heeft Els' in closed) == (variant == 'gesloten')
        assert ('Gevonden: een sjaal' in public) == (variant == 'openbaar')
        assert all(secret not in public for secret in ('Els', 'gele steek', 'donkerblauw'))

print('PASS: seven Dock Ward rooms, three sources, privacy checks, two lasting outcomes and one reward')
