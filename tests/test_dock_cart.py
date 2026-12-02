"""Walk the new Dock Ward loop and confirm both persisted dispatch choices."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import dock_cart as cart
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, action, phrase=None, room=None):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(action)
    result = output.getvalue()
    if phrase:
        assert phrase in result, (action, result)
    if room:
        assert game.s['room'] == room, (action, result)


rooms = {cart.START, cart.REQUEST, cart.OFFERS, cart.STOCK, cart.ALLEY, cart.RETURN}
back = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for room in rooms:
    for direction, destination in terminal.ROOMS[room]['exits'].items():
        assert terminal.ROOMS[destination]['exits'][back[direction]] == room

with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for name, answer, remaining in (
        ('afhalen', 'afhalen twaalf 12', 'zes koperstukken over'),
        ('bezorgen', 'bezorgen 17 half twaalf', 'één koperstuk over'),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_wd_quay'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(name, save)
        game = terminal.Game(name)
        command(game, 'zuid', room='fd_wd_ext00')
        command(game, 'oost', room='fd_wd_ext01')
        command(game, 'zuid', room=cart.START)
        command(game, 'bekijk arne', 'Loketbediende Arne')
        command(game, 'quest neem', cart.TITLE + ' [B1]')
        command(game, 'quest voorstel ' + answer, 'Lees eerst')
        command(game, 'oost', room=cart.REQUEST)
        command(game, 'onderzoek de werkbrief', 'hoogstens achttien')
        command(game, 'zuid', room=cart.STOCK)
        command(game, 'west', room=cart.OFFERS)
        command(game, 'bekijk de offertes', 'eenentwintig koperstukken')
        command(game, 'noord', room=cart.START)
        command(game, 'quest voorstel bezorgen 21 11 uur', 'Vergelijk de prijs')
        command(game, 'quest voorstel afhalen 12 10 uur', 'Vergelijk de prijs')
        command(game, 'quest voorstel ' + answer, 'Zelfcheck')
        game = terminal.Game(name)
        command(game, 'onderzoek de verhuurbon', 'nog geen gekozen dienst')
        assert not quest_system.done(game.s, cart.KEY)
        assert purse.purse_value(game.s['foundation']) == 0
        command(game, 'quest inleveren', remaining)
        command(game, 'quest inleveren')
        game = terminal.Game(name)
        command(game, 'onderzoek de verhuurbon', remaining)
        assert quest_system.done(game.s, cart.KEY)
        assert purse.purse_value(game.s['foundation']) == cart.REWARD
        assert game.s['foundation']['profession_xp'] == {'handelaar': 1}
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['uitkomst'] == name and evidence['attempts'] == 3

        command(game, 'zuid', room=cart.OFFERS)
        command(game, 'oost', room=cart.STOCK)
        command(game, 'oost', room=cart.ALLEY)
        command(game, 'noord', room=cart.RETURN)
        command(game, 'noord', room='fd_wd_ext03')
        assert rooms <= set(game.s['visited'])

print('PASS: six Dock Ward rooms, both quotes, no player fee, saved decisions and one-time pay')
