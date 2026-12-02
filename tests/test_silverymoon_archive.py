"""Check local source reading, attributed captions and both published outputs."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import archive_editing as archive
from taalreiziger import terminal


def command(game, raw):
    result = StringIO()
    with redirect_stdout(result):
        assert game.run(raw)
    return result.getvalue()


for edition, source_month in (
    ('kaart', 'verslag juli'),
    ('catalogus', 'plan juni'),
):
    with TemporaryDirectory() as tmp, patch.multiple(
        terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
    ):
        initial = terminal.fresh()
        initial['room'] = 'fd_ev_r00'
        initial['foundation']['purse'] = purse.from_legacy(36)
        terminal.persist('bijschrift', initial)
        game = terminal.Game('bijschrift')
        assert 'naar Silverymoon' in command(game, 'reis silverymoon gewone')
        for direction in ('zuid', 'zuid', 'zuid'):
            command(game, direction)
        assert game.s['room'] == archive.START
        assert 'Ada' in command(game, 'bekijk ada')
        assert 'wacht op controle' in command(game, 'onderzoek de samenvattingskaart')
        opening = command(game, 'quest neem ' + archive.TITLE)
        assert archive.TITLE in opening and 'paden langs de Rauvin' in opening
        assert 'Lees eerst' in command(game, f'quest redigeer {edition} {source_month}')
        assert 'eerst een voorstel' in command(game, 'quest inleveren')
        command(game, 'oost')
        assert 'willen' in command(game, 'onderzoek de routewijziging')
        command(game, 'west')
        assert 'Lees eerst' in command(game, f'quest redigeer {edition} {source_month}')
        for direction in ('oost', 'oost', 'oost'):
            command(game, direction)
        assert 'zag ik' in command(game, 'bekijk aankondiging')
        assert 'Ga naar Ada' in command(game, 'quest inleveren')
        for direction in ('west', 'west', 'west'):
            command(game, direction)
        wrong = 'plan juni' if edition == 'kaart' else 'verslag juli'
        assert 'geen waarneming' in command(game, f'quest redigeer {edition} {wrong}')
        assert not archive.state(game.s).get('edition')
        assert not game.s['foundation']['learning_evidence']
        assert archive.EDITIONS[edition][2] in command(game, f'quest redigeer {edition} {source_month}.')
        game = terminal.Game('bijschrift')
        assert 'nagekeken' in command(game, 'quest lijst')
        assert purse.purse_value(game.s['foundation']) == 0
        output = command(game, 'quest inleveren')
        assert 'gepubliceerd' in output and 'magische beloning: de lens voor oude inkt' in output.lower() and '\nMagische beloning: ' in '\n' + output
        game = terminal.Game('bijschrift')
        assert archive.EDITIONS[edition][2] in command(game, 'onderzoek samenvattingskaart')
        assert purse.purse_value(game.s['foundation']) == archive.REWARD
        assert game.s['foundation']['purse'] == {'goud': 0, 'zilver': 3, 'koper': 0}      # paid as 3 silver coins
        assert 'gepubliceerd' in command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == archive.REWARD
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['edition'] == edition and evidence['attempts'] == 2
        assert 'modeltekst' in evidence['assessment_limits']

print('PASS: Silverymoon journey, two authentic sources, rejected overclaim, both saved captions and one payout')
