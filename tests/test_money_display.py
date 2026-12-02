"""Spec 03 E5: the purse displays (geld, personage, inventaris), the change line and the price list in `kort`."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # terse lines, see tests/echo_switch.py
from taalreiziger import terminal
from taalreiziger.engine import money, purse, shop_display


def set_purse(game, g=0, s=0, c=0):
    game.s['foundation']['purse'] = {'goud': g, 'zilver': s, 'koper': c}


with TemporaryDirectory() as temp:
    saves = Path(temp)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        terminal.persist('geld', terminal.fresh())
        game = terminal.Game('geld')

        def run(command):
            out = StringIO()
            with redirect_stdout(out):
                assert game.run(command)
            return out.getvalue().replace('\xa0', ' ')   # the symbols use a non-breaking space

        # geld, personage, inventaris: mixed purse, a single coin, an empty purse
        set_purse(game, 3, 2, 15)
        assert 'Je hebt 3 goudstukken, 2 zilverstukken en 15 koperstukken.' in run('geld')
        assert 'koperstukken = 1 goudstuk' not in run('geld')
        assert 'Geld: 3 gs 2 zs 15 ks · Geregistreerde taalopdrachten:' in run('personage')
        assert 'Geld: 3 gs 2 zs 15 ks' in run('inventaris')
        set_purse(game, 0, 1, 0)
        assert 'Je hebt 1 zilverstuk.' in run('geld')
        assert 'Geld: 1 zs · Geregistreerde taalopdrachten:' in run('personage')
        assert 'Geld: 1 zs' in run('inventaris')
        set_purse(game)
        assert 'Je hebt geen geld.' in run('geld')
        assert 'koperstukken' not in run('geld') and '0' not in run('geld')
        assert 'Geld: geen · Geregistreerde taalopdrachten:' in run('personage')
        assert 'Geld: geen' in run('inventaris')

        # the change line: only when change is given
        assert money.change_line({'goud': 1}, {}) == '' and money.change_line({'koper': 12}, {'koper': 0}) == ''
        line = money.change_line({'goud': 1}, {'zilver': 9, 'koper': 2})
        assert '1 goudstuk' in line and '9 zilverstukken en 2 koperstukken' in line, line
        run('oost'); run('oost')
        set_purse(game, 3)
        out = run('koop brood')
        assert 'terug' in out and '1 goudstuk' in out, out
        assert purse.purse_value(game.s['foundation']) < 300
        set_purse(game, 0, 0, 12)
        out = run('koop sleutelring')
        assert 'terug' not in out and 'Gekocht' in out, out
        assert game.s['foundation']['purse'] == {'goud': 0, 'zilver': 0, 'koper': 0}

        # the price list in kort, right-aligned
        out = run('prijzen')
        assert ' ks' in out and 'koperstukken' not in out, out
        rows = [line for line in out.splitlines() if line.endswith(' ks') or ' ks ' in line]
        assert rows and len({line.index(' ks') + 3 for line in rows if line.rstrip().endswith('ks')}) == 1, out

# the order after `koop` and `verkoop` (spec 4.3): the purchase and the reaction, the price, the change, what is left
with TemporaryDirectory() as temp, patch.multiple(terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'):
    from taalreiziger.engine import echo

    def market(slot, **settings):
        save = terminal.fresh()
        save['room'] = 'fd_wd_market'
        save['magicSettings'].update(settings)
        terminal.persist(slot, save)
        return terminal.Game(slot)

    def said(game, command):
        out = StringIO()
        with redirect_stdout(out):
            assert game.run(command)
        return out.getvalue().replace('\xa0', ' ')

    for mode in ('volledig', 'kort'):
        game = market('order-' + mode, echo=mode)
        set_purse(game, 3)
        echo.seed(1)
        out = said(game, 'koop brood')
        lines = out.strip().splitlines()
        change = [i for i, line in enumerate(lines) if line.startswith('Je geeft') and 'terug' in line]
        left = [i for i, line in enumerate(lines) if line.startswith('Je hebt nog')]
        price = [i for i, line in enumerate(lines) if '8 koperstukken' in line]
        assert len(change) == 1 and len(left) == 1 and price, (mode, out)
        assert price[0] < change[0] < left[0] == len(lines) - 1, (mode, out)
    # no echo (`uit`): the terse purchase line, then the change line
    game = market('order-uit', echo='uit')
    set_purse(game, 3)
    out = said(game, 'koop brood')
    assert out.index('voor 8 koperstukken') < out.index('Je geeft') and out.count('Je geeft') == 1, out
    # an exact payment prints no change line; the balance is the last line
    game = market('order-exact', echo='volledig')
    set_purse(game, 0, 0, 20)
    echo.seed(1)
    out = said(game, 'koop brood')
    assert 'terug' not in out and out.strip().splitlines()[-1].startswith('Je hebt nog'), out
    # selling gives no change line: the price, then what is left
    game = market('order-sell', echo='volledig')
    game.s['foundation']['goods']['brood'] = 1
    set_purse(game, 0, 0, 5)
    echo.seed(1)
    out = said(game, 'verkoop brood')
    lines = out.strip().splitlines()
    assert 'terug' not in out and 'Je geeft' not in out and lines[-1].startswith('Je hebt nog'), out
    assert out.index('3 koperstukken') < out.index('Je hebt nog'), out

# a fare: the line that names the price first, then the change line
with TemporaryDirectory() as temp, patch.multiple(terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'):
    save = terminal.fresh()
    save['room'] = 'fd_wd_stop'
    save['foundation']['purse'] = {'goud': 1, 'zilver': 0, 'koper': 0}
    terminal.persist('fare', save)
    game = terminal.Game('fare')
    out = StringIO()
    with redirect_stdout(out):
        assert game.run('reis neverwinter gewone')
    text = out.getvalue().replace('\xa0', ' ')
    assert text.count('Je geeft 1 goudstuk. Je krijgt 6 zilverstukken terug.') == 1, text
    assert text.index('Betaald: 40 koperstukken') < text.index('Je geeft'), text

out = StringIO()
with redirect_stdout(out):
    shop_display.show_prices('Verkoper', [('brood', 8, ''), ('paard', 155, '')])
lines = out.getvalue().replace('\xa0', ' ').splitlines()
assert lines[1].endswith('  8 ks') and lines[2].endswith('155 ks'), lines
print('ok')
