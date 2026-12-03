"""Exercise numbered examination, container contents, and key-ring use."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.records import objects
from taalreiziger.engine import natural_commands


with TemporaryDirectory() as temp:
    saves = Path(temp)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        terminal.persist('pack', terminal.fresh())
        game = terminal.Game('pack')

        def run(command):
            out = StringIO()
            with redirect_stdout(out):
                assert game.run(command)
            return out.getvalue()

        def number_of(label):
            return re.search(rf'^\s*(\d+)\. {re.escape(label)}$', run('inventaris'), re.M)[1]

        assert 'staat niet' in run('bekijk 1.')
        run('neem notitieboekje')
        assert '1. het notitieboekje' in run('inventaris')
        assert 'Je bekijkt het notitieboekje.' in run('bekijk 1.')
        assert 'Je bekijkt het notitieboekje.' in run('bekijk het notitieboekje')
        assert 'staat niet' in run('bekijk 0')
        run('oost')
        run('oost')
        assert re.search(r'de sleutelring +12\xa0ks', run('prijzen'))
        assert 'Gekocht: de sleutelring' in run('koop sleutelring')
        coins = purse.purse_value(game.s['foundation'])
        assert 'al een sleutelring' in run('koop sleutelring')
        assert purse.purse_value(game.s['foundation']) == coins
        run('koop rugzak')
        run('koop brood')
        run('leg brood in rugzak')
        assert 'Rugzak (1/12 plaatsen): het brood' in run(f'bekijk {number_of("de rugzak")}.')
        assert 'Je bekijkt het brood.' in run('bekijk brood')
        assert 'alleen een losse sleutel' in run('hang notitieboekje aan sleutelring')
        assert 'Sleutelring (0/12 plaatsen): leeg' in run(f'bekijk {number_of("de sleutelring")}')

        objects.grant_items(game.s, 'community_key:door')
        assert 'De blauwe sleutel past' in run('bekijk sleutel van de zijdeur')
        assert 'hangt de sleutel' in run('hang de sleutel van de zijdeur aan de sleutelring')
        assert 'sleutel van de zijdeur' not in run('inventaris')
        assert 'Sleutelring (1/12 plaatsen): de sleutel van de zijdeur' in run('bekijk sleutelring')
        assert 'De blauwe sleutel past' in run('bekijk sleutel van de zijdeur')
        assert 'Haal eerst de sleutels' in run('verkoop sleutelring')
        objects.grant_items(game.s, 'community_key:door')
        assert 'buurthuis_side_key' not in game.s['inventory']
        assert 'haalt de sleutel' in run('haal sleutel van de zijdeur van sleutelring')
        assert 'sleutel van de zijdeur' in run('inventaris')
        run('leg sleutel van de zijdeur in sleutelring')

        game = terminal.Game('pack')
        assert '1/12' in run('bekijk sleutelring')
        game.s['room'] = 'r0_1_3'
        before = deepcopy(game.s)
        # Samira is not in this room: the message names her (rule 4), nothing changes.
        refusal = run('geef sleutel aan samira')
        assert 'quest inleveren' not in refusal and 'Samira' in refusal, refusal
        assert game.s == before
        unlocked = run('ontgrendel zijdeur')      # the echo variant is random: whichever it is names the door and the lock
        assert game.s['foundation'].get('unlocked_doors'), game.s['foundation']
        assert 'zijdeur' in unlocked and 'slot' in unlocked and 'Onbekend' not in unlocked, unlocked
        assert '1/12' in run('bekijk sleutelring')
        assert 'binnendeur' not in game.s['foundation'].get('opened_doors', ())
        opened = run('open zijdeur')
        assert game.s['foundation'].get('opened_doors'), game.s['foundation']
        assert 'zijdeur' in opened and 'Onbekend' not in opened, opened
        run('noord')
        assert game.s['room'] == 'r0_0_15'

print('PASS: numbered inventory, container inspection, key-ring purchase and persistence, unlocking, and safe give fallback')
