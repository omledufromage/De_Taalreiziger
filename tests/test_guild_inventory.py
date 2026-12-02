"""Exercise formal guild recognition and loose inventory capacity in the terminal."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.engine import capacity, careers, guilds


def command(game, raw):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(raw)
    return output.getvalue()


with TemporaryDirectory() as temp:
    saves = Path(temp)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        state = terminal.fresh()
        state['room'] = 'fd_wd_market'
        state['foundation']['goods']['fakkel'] = capacity.LIMIT
        terminal.persist('traveler', state)
        game = terminal.Game('traveler')
        trade = game.s['foundation']
        full = f'{capacity.LIMIT}/{capacity.LIMIT}'
        assert f'Losse plaatsen {full}' in command(game, 'inventaris')
        assert f'[*{capacity.LIMIT}] fakkel' in command(game, 'inventaris')
        coins = purse.purse_value(trade)
        assert 'geen vrije plaats' in command(game, 'koop brood')
        assert purse.purse_value(trade) == coins
        assert 'Gekocht' in command(game, 'koop rugzak')
        assert 'Je steekt je fakkel aan.' in command(game, 'steek fakkel aan')
        assert capacity.used(game.s) == capacity.LIMIT
        assert 'Je stopt' in command(game, 'leg fakkel in rugzak')
        assert capacity.used(game.s) == capacity.LIMIT - 1
        game.s['room'] = 'r0_0_0'
        assert 'Gevonden' in command(game, 'neem notitieboekje')
        assert 'geen vrije plaats' in command(game, 'haal fakkel uit rugzak')
        assert 'Je stopt' in command(game, 'leg het notitieboekje in rugzak')
        assert 'al' in command(game, 'neem notitieboekje')
        assert 'Er ligt een notitieboekje' not in command(game, 'kijk')
        game = terminal.Game('traveler')
        assert 'het notitieboekje' in command(game, 'bekijk rugzak')
        assert 'Je haalt' in command(game, 'haal notitieboekje uit rugzak')
        assert 'geen vrije plaats' in command(game, 'haal fakkel uit rugzak')
        assert 'Je dooft' in command(game, 'doof fakkel')
        assert 'Je haalt' in command(game, 'haal fakkel uit rugzak')
        assert capacity.used(game.s) == capacity.LIMIT

        listing = command(game, 'gilde')
        assert 'Zie ook:' in command(game, 'hulp gilde')
        courier = guilds.GUILDS['koerier']
        game.s['room'] = 'fd_wd_market'
        assert courier['greeting'] not in command(game, 'oost')
        assert 'juiste insigne' in command(game, 'gilde gesprek')
        assert 'nog niet beschikbaar' in command(game, 'draag koeriersinsigne')
        for role, guild in guilds.GUILDS.items():
            assert guild['name'] in listing
            for room in guild['rooms']:
                assert game.room_name(room) in listing and terminal.ROOMS[room]['npc']
            trade = game.s['foundation']
            trade['profession_xp'][role] = careers.BONUS_XP
            command(game, 'draag ' + guild['badge'])
            assert game.s['wear']['insigne'] == guild['badge']
            game.s['room'] = guild['rooms'][0]
            assert guild['greeting'] in command(game, 'praat')
            assert guild['prompt'] in command(game, 'gilde gesprek')
            wrong = 3 - guild['answer']
            assert 'opnieuw kiezen' in command(game, f'gilde antwoord {wrong}')
            assert guild['feedback'] in command(game, f'gilde antwoord {guild["answer"]}')
            assert trade['profession_xp'][role] == careers.BONUS_XP
        command(game, 'draag koeriersinsigne')
        game.s['room'] = 'fd_wd_market'
        assert courier['greeting'] in command(game, 'oost')
        game.s['room'] = guilds.GUILDS['handelaar']['rooms'][0]
        assert 'juiste insigne' in command(game, 'gilde gesprek')

print('PASS: guild directory, badge recognition, reading feedback, capacity and backpack recovery')
