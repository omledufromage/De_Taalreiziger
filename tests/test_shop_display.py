"""Verify seller presence, on-entry greetings, and readable live prices."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import echo
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.engine import foundation
from taalreiziger.quests import owned_mount


with TemporaryDirectory() as folder:
    saves = Path(folder)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        terminal.persist('shops', terminal.fresh())
        game = terminal.Game('shops')

        def command(raw):
            with redirect_stdout(StringIO()) as out:
                assert game.run(raw)
            return out.getvalue()

        buy_help = command('hulp koop')
        assert 'koop <artikel>' in buy_help and 'koop brood' in buy_help
        assert 'Zie ook: prijzen, winkel, inventaris.' in buy_help
        assert command('help koop') == buy_help
        price_help = command('hulp prijzen')
        assert 'Zie ook: koop,' in price_help
        assert command('hulp winkel') == price_help

        command('oost')
        arrival = command('oost')
        assert 'KOOPVROUW LINDE:' in arrival and '“Goedendag!' in arrival
        assert '(Typ prijzen · praat koopvrouw Linde.)' in arrival
        assert command('prijzen') == command('winkel')
        price_list = command('prijzen')
        assert 'PRIJSLIJST — Koopvrouw Linde' in price_list
        goods = [line for line in price_list.splitlines() if '\xa0ks' in line]
        assert len({line.index('\xa0ks') for line in goods}) == 1
        assert re.search(r'het brood +8\xa0ks', price_list)
        assert re.search(r'de rugzak +80\xa0ks', price_list)
        assert 'voor 8 koperstukken' in command('koop brood')
        assert re.search(r'de bruine reismantel +36\xa0ks', price_list)
        assert 'koeriersinsigne' not in price_list
        assert 'staat niet op de prijslijst' in command('koop koeriersinsigne')
        assert 'voor 36 koperstukken' in command('koop de bruine reismantel')
        assert 'bruine reismantel' in command('kleding')
        assert 'bruine mantel met een kap' in command('bekijk reismantel')
        command('draag reismantel')
        assert 'de bruine reismantel' in command('bekijk jezelf')
        assert 'Doe dit kledingstuk eerst uit' in command('verkoop reismantel')
        command('koop rugzak')
        assert 'Doe dit kledingstuk eerst uit' in command('leg reismantel in rugzak')
        command('doe reismantel uit')
        command('leg reismantel in rugzak')
        assert 'zit in je rugzak' in command('draag reismantel')
        command('haal reismantel uit rugzak')
        assert '12 koperstukken' in command('verkoop de bruine reismantel')
        assert 'bruine reismantel' not in command('kleding')

        for room in foundation.SHOP_ROOMS.keys() | foundation.RIDE_STABLES.keys():
            game.s['room'] = room
            seller = terminal.ROOMS[room]['npc']
            assert seller
            with redirect_stdout(StringIO()) as out:
                game.look(arriving=True)
            assert seller.upper() + ':' in out.getvalue()
            assert any(word in out.getvalue() for word in ('“Welkom', '“Goedendag'))
            assert 'prijzen' in out.getvalue()

        game.s['room'] = 'fd_wd_hire_stable'
        assert command('prijzen') == command('paard prijzen')
        assert 'PRIJSLIJST — Liesbeth' in command('prijzen')
        game.s['foundation'][owned_mount.VOUCHER_QUEST] = {'complete': True}
        assert re.search(r'paardenvoer +0\xa0ks · met je voerbon', command('prijzen'))
        assert '“Welkom!' not in command('kijk')
        command('newbie off')
        with redirect_stdout(StringIO()) as out:
            game.look(arriving=True)
        assert '“Welkom!' in out.getvalue() and 'Typ prijzen' not in out.getvalue()
        assert 'PRIJSLIJST' in command('prijzen')

print('PASS: sellers at shops and stables, entry greetings, aligned live prices, and help toggle')
