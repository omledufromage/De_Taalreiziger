"""Exercise outdoor and cavern darkness, purchases, burn time, and saves."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.engine import harptos, lighting, world_clock


assert harptos.date_on(0).label == '4 Alturiak 1490 DR'
assert harptos.date_on(87).label == 'Greengrass 1490 DR'
assert harptos.date_on(88).label == '1 Mirtul 1490 DR'
assert harptos.date_on(696).label == '1 Hammer 1492 DR'
assert harptos.date_on(908).label == 'Midsummer 1492 DR'
assert harptos.date_on(909).label == 'Shieldmeet 1492 DR'
assert harptos.date_on(910).label == '1 Eleasis 1492 DR'
assert world_clock.is_night({'day': 0, 'minute': 17 * 60})
assert not world_clock.is_night({'day': 180, 'minute': 17 * 60})

with TemporaryDirectory() as folder:
    saves = Path(folder)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        initial = terminal.fresh()
        initial['room'] = 'fd_wd_market'
        terminal.persist('light', initial)
        game = terminal.Game('light')

        def run(command):
            with redirect_stdout(StringIO()) as output:
                assert game.run(command)
            return output.getvalue()

        assert 'steek fakkel aan' in run('hulp licht')
        calendar = run('hulp kalender')
        assert 'DE KALENDER VAN HARPTOS' in calendar
        assert 'Dalereckoning' in calendar and '4 Alturiak 1490 DR' in calendar
        assert 'Shieldmeet' in calendar and '1492 DR' in calendar
        assert '08:00–17:00' in calendar and '05:00–22:00' in calendar
        assert all(month in calendar for month in harptos.MONTHS)
        assert 'Zie ook: kalender, licht.' in run('hulp datum')
        assert '4 Alturiak 1490 DR' in run('datum')
        assert 'zonsondergang om 17:00' in run('datum')
        game.s['room'] = 'wild_3_7'
        game.s['worldClock']['minute'] = 16 * 60
        assert 'De zon is ondergegaan.' in run('wacht 1')
        assert 'te donker' in run('kijk')
        run('wacht 12')
        assert 'De zon is opgekomen.' in run('wacht 3')
        game.s['room'] = 'fd_wd_market'
        menu = run('prijzen')
        assert all(item in menu for item in ('de fakkel', 'de lantaarn', 'de lampolie'))
        for item in ('fakkel', 'fakkel', 'lantaarn', 'lampolie'):
            assert 'Gekocht:' in run('koop ' + item)
        assert '[*2] fakkel' in run('inventaris')
        run('koop rugzak')
        run('leg fakkel in rugzak')
        run('leg fakkel in rugzak')
        assert 'Rugzak (2/12 plaatsen): [*2] fakkel' in run('bekijk rugzak')
        assert 'Je hebt er 2.' in run('bekijk fakkel')
        run('haal fakkel uit rugzak')
        run('haal fakkel uit rugzak')
        game.s['worldClock']['minute'] = 22 * 60
        assert 'KOOPVROUW LINDE' in run('kijk')
        game.s['room'] = 'r0_0_0'
        assert 'te donker' in run('kijk noord')
        night = run('noord')
        assert 'te donker' in night and '[Uitgangen:' in night
        assert 'te donker' in run('onderzoek omgeving')
        assert 'te donker' in run('neem')
        assert 'Je steekt je fakkel aan.' in run('steek de fakkel aan')
        assert 'brandende fakkel (Geeft licht)' in run('inventaris')
        assert 'te donker' not in run('kijk')
        assert '6 uur en 0 minuten' in run('licht')
        run('wacht 5')
        game = terminal.Game('light')
        assert '1 uur en 0 minuten' in run('licht')
        assert 'Je fakkel is opgebrand.' in run('wacht 1')
        assert 'te donker' in run('kijk')
        assert 'te donker' in run('noord') and game.s['room'] == 'wild_3_6'

        game.s['room'] = 'fd_mi_r22'
        game.s['worldClock']['minute'] = 12 * 60
        assert 'te donker' not in run('kijk')
        assert 'te donker' in run('kijk zuid')
        assert 'te donker' in run('zuid')
        assert game.s['room'] == 'mi_quarry_cavern'
        blind = run('kijk')
        assert 'houten kist' not in blind and 'lichtstaf' not in blind
        assert 'te donker' in run('neem lichtstaf')
        assert 'steekt' in run('steek fakkel aan')
        assert 'dooft' in run('doof fakkel')
        assert 'geen fakkel' in run('steek fakkel aan')
        assert 'lampolie' in run('steek lantaarn aan')
        assert 'vult je lantaarn' in run('vul lantaarn')
        assert 'steekt' in run('steek lantaarn aan')
        assert '48 uur en 0 minuten' in run('licht')
        run('wacht 1')
        assert 'dooft' in run('doof lantaarn')
        run('wacht 1')
        run('steek lantaarn aan')
        assert '47 uur en 0 minuten' in run('licht')
        assert 'de lichtstaf (Magisch)' in run('kijk')
        assert 'Gevonden:' in run('neem lichtstaf')
        assert 'geeft zacht licht' in run('gebruik lichtstaf')
        assert 'de lichtstaf (Magisch) (Geeft licht)' in run('inventaris')
        assert 'houten kist' in run('kijk')
        game = terminal.Game('light')
        for _ in range(5):
            run('wacht 12')
        assert lighting.active(game.s) == lighting.STAFF
        assert 'dooft' in run('gebruik lichtstaf')
        assert 'te donker' in run('kijk')
        assert 'Je steekt je lantaarn aan.' in run('steek lantaarn aan')
        assert '47 uur en 0 minuten' in run('licht')
        for _ in range(3):
            run('wacht 12')
        assert 'De lampolie is op.' in run('wacht 11')
        assert 'te donker' in run('kijk')
        run('noord')
        assert game.s['room'] == 'fd_mi_r22'

print('PASS: night and cavern visibility, safe exits, market lights, timed fuel, and persistent magical light')
