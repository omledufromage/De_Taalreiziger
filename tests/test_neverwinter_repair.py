"""Exercise both district outcomes through the active terminal entry point."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import repair_coordination as repair
from taalreiziger import terminal


def command(game, raw):
    result = StringIO()
    with redirect_stdout(result):
        assert game.run(raw)
    return result.getvalue()


for plan, response, appointment in (
    ('noodherstelling', 'noodherstelling vandaag 16 stadsplein', 'vandaag 16'),
    ('definitief', 'definitieve herstelling morgen om 09.00 via de voetbrug', 'morgen om 09:00 uur'),
):
    with TemporaryDirectory() as tmp, patch.multiple(
        terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
    ):
        initial = terminal.fresh()
        initial['room'] = 'fd_wd_ext00'
        initial['foundation']['purse'] = purse.from_legacy(38)
        terminal.persist('renovatie', initial)
        game = terminal.Game('renovatie')
        assert 'met de boot naar Neverwinter' in command(game, 'reis neverwinter boot')
        for _ in range(2):
            command(game, 'oost')
        assert game.s['room'] == repair.START
        assert 'Sofie' in command(game, 'bekijk sofie')
        assert 'droge gang' in command(game, 'praat sofie')
        opening = command(game, 'quest neem ' + repair.TITLE)
        assert 'Opdracht aanvaard' in opening and 'tijdelijke woning' in opening
        assert 'Lees eerst' in command(game, 'quest plan ' + response)
        assert 'Bevestig eerst' in command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == 0

        for _ in range(4):
            command(game, 'oost')
        assert game.s['room'] == repair.WORKSHOP
        assert 'Mira' in command(game, 'bekijk mira')
        assert 'tijd' in command(game, 'vertaal de werktijd')
        assert 'definitieve herstelling' in command(game, 'praat mira over herstellingen')
        command(game, 'oost')
        assert 'vanaf 15 uur' in command(game, 'praat noor over het lek')
        command(game, 'oost')
        assert 'vandaag dicht' in command(game, 'onderzoek de brugrichtlijn')
        assert 'wijkraad' in command(game, 'quest plan ' + response)

        game = terminal.Game('renovatie')
        assert game.s['trackedQuest'] == repair.KEY
        assert len(repair.state(game.s)['sources']) == 3
        for _ in range(6):
            command(game, 'west')
        assert 'Kijk wanneer' in command(game, 'quest plan noodherstelling vandaag 16 voetbrug')
        assert 'Kijk wanneer' in command(game, 'quest plan definitief !')
        assert not repair.state(game.s).get('plan')
        assert not game.s['foundation']['learning_evidence']
        assert 'houdt een ploeg vrij' in command(game, 'quest plan ' + response)
        assert 'Bevestig eerst' in command(game, 'quest inleveren')
        for _ in range(5):
            command(game, 'oost')
        assert 'vraagt opnieuw' in command(game, 'quest bevestig morgen 11')
        assert 'Afgesproken' in command(game, 'quest bevestig ' + appointment)
        game = terminal.Game('renovatie')
        assert repair.state(game.s)['confirmed']
        assert 'Bevestig eerst' in command(game, 'quest inleveren')
        for _ in range(5):
            command(game, 'west')
        assert repair.OUTCOMES[plan] in command(game, 'quest inleveren')

        game = terminal.Game('renovatie')
        assert purse.purse_value(game.s['foundation']) == repair.REWARD
        assert repair.state(game.s)['complete']
        evidence, = game.s['foundation']['learning_evidence']
        assert evidence['outcome'] == plan and evidence['attempts'] == 3
        assert 'geen vrije tekst' in evidence['assessment_limits']
        command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == repair.REWARD
        for _ in range(5):
            command(game, 'oost')
        assert repair.OUTCOMES[plan] in command(game, 'praat noor')

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    initial = terminal.fresh()
    initial['room'] = 'fd_wd_ext05'
    terminal.persist('informatie', initial)
    game = terminal.Game('informatie')
    assert 'Lotte' in command(game, 'bekijk lotte')
    assert 'oosten' in command(game, 'praat lotte')
    assert 'plein' in command(game, 'oost')
    assert 'school' in command(game, 'oost')
    assert 'achttien' in command(game, 'praat imre')
    assert 'doorgang' in command(game, 'oost')

print('PASS: travel to Neverwinter, actual evidence, two repairs, wrong plans, appointment, save/reload one reward, and Waterdeep’s live directions and invoice')
