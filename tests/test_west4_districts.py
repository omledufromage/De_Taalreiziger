"""Terminal playthroughs for limited market stock, merchant work and parcel practice."""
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
from taalreiziger.engine import foundation
from taalreiziger.quests import harbor_order as harbor
from taalreiziger.quests import parcel_practice as parcel
from taalreiziger import terminal


def command(game, *commands):
    output = StringIO()
    with redirect_stdout(output):
        for line in commands:
            assert game.run(line)
    return output.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for order, item, amount, quote in (
        ('balie', 'katoenen doek', 2, 'twee katoenen doeken 12 koperstukken'),
        ('buitenkade', 'zeildoek', 1, 'één zeildoek 14'),
    ):
        base = terminal.fresh()
        base['room'] = 'fd_df_stop'
        base['foundation']['purse'] = purse.from_legacy(90)
        base['foundation']['has_bag'] = True
        terminal.persist(order, base)
        game = terminal.Game(order)
        assert "Baldur's Gate" in command(game, "reis baldur's gate gewone")
        assert purse.purse_value(game.s['foundation']) == 0
        command(game, 'z', 'o', 'z', 'z')
        assert game.s['room'] == harbor.START
        assert 'Remy' in command(game, 'bekijk remy')
        assert harbor.TITLE in command(game, 'quest neem')
        assert 'Lees eerst' in command(game, f'quest bestel {order} {quote}')
        command(game, 'n')
        assert 'waterdicht' in command(game, 'onderzoek het bestelbriefje')
        command(game, 'n')
        assert 'WERK' in command(game, 'werk')
        before = (len(game.s['foundation']['career']['paid_jobs']), purse.purse_value(game.s['foundation']))
        assert game.s['foundation']['job_pending']
        command(game, 'werk antwoord bakker')
        assert not game.s['foundation']['job_pending']      # accepted: the job is done, paid and counted, whatever the echo says
        assert len(game.s['foundation']['career']['paid_jobs']) == before[0] + 1 and purse.purse_value(game.s['foundation']) > before[1]
        command(game, 'w')
        assert 'op voorraad' in command(game, 'onderzoek de prijslijst')
        command(game, 'o', 'z', 'z')
        assert 'Vermenigvuldig' in command(game, f'quest bestel {order} 1 zeildoek 6')
        assert 'neemt je raming over' in command(game, f'quest bestel {order} {quote}')
        game = terminal.Game(order)
        command(game, 'n')
        assert 'niet genoeg' in command(game, 'quest inleveren')
        command(game, 'n', 'w')
        assert 'Gekocht' in command(game, *(['koop ' + item] * amount))
        assert purse.purse_value(game.s['foundation']) == 25 - harbor.terms(order)[2]
        command(game, 'leg ' + item + ' in rugzak')
        assert foundation.HARBOR_GOODS[item]['name'] in command(game, 'onderzoek rugzak')
        command(game, 'o', 'z')
        assert 'niet genoeg' in command(game, 'quest inleveren')
        command(game, 'haal ' + item + ' uit rugzak')
        assert harbor.ORDERS[order][2] in command(game, 'quest inleveren')
        game = terminal.Game(order)
        assert purse.purse_value(game.s['foundation']) == 45
        assert game.s['foundation']['goods'][item] == 0
        assert game.s['foundation']['profession_xp']['handelaar'] == 1
        assert 'handelaar: 1' in command(game, 'beroep')
        assert harbor.ORDERS[order][2] in command(game, 'praat liv')
        assert 'al afgehandeld' in command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == 45

    base['room'] = 'fd_bg_r04'
    base['foundation']['purse'] = purse.from_legacy(100)
    terminal.persist('stock', base)
    game = terminal.Game('stock')
    command(game, 'koop zeildoek', 'koop het zeildoek')
    assert 'Uitverkocht' in command(game, 'koop zeildoek')
    game = terminal.Game('stock')
    assert '0 op voorraad' in command(game, 'prijzen')
    assert '7 koperstukken' in command(game, 'verkoop zeildoek')
    assert purse.purse_value(game.s['foundation']) == 79
    assert 'Uitverkocht' in command(game, 'koop zeildoek')
    command(game, 'wacht 12', 'wacht 12')
    assert 'Gekocht' in command(game, 'koop zeildoek')
    base['room'] = 'fd_wd_market'
    terminal.persist('foreign_market', base)
    game = terminal.Game('foreign_market')
    assert 'zeildoek' not in command(game, 'prijzen')
    assert 'staat niet' in command(game, 'koop zeildoek')

    for minutes in ('30', '59'):
        base = terminal.fresh()
        base['room'] = 'fd_wd_knowledge_court'
        terminal.persist(minutes, base)
        game = terminal.Game(minutes)
        command(game, 'z')
        assert game.s['room'] == parcel.START
        assert parcel.TITLE in command(game, 'quest neem')
        assert 'Lees eerst' in command(game, f'quest plan vrijdag 17:{minutes}')
        assert 'P42' in command(game, 'onderzoek de folderkast')
        command(game, 'z')
        assert 'Donderdag open' in command(game, 'onderzoek informatiebord')
        assert 'Kies eerst' in command(game, 'quest verzoeken')
        command(game, 'n')
        for wrong in ('donderdag 17:30', 'vrijdag 17:15', 'vrijdag 18:00', 'zaterdag 10:30'):
            assert 'Probeer opnieuw' in command(game, 'quest plan ' + wrong)
        assert 'Dat lukt' in command(game, f'quest plan vrijdag om 17.{minutes}')
        game = terminal.Game(minutes)
        command(game, 'z')
        assert 'Mijn afhaalcode is P42' in command(game, 'quest verzoeken')
        assert 'Lees het bericht' in command(game, 'quest vraag afhalen q42 identiteitskaart')
        assert 'Lees het bericht' in command(game, 'quest vraag afhalen p42 rijbewijs')
        assert 'Lees het bericht' in command(game, 'quest vraag terugsturen p42 identiteitskaart')
        assert 'Alles in orde' in command(game, 'quest vraag afhalen p42 mijn e-id')
        game = terminal.Game(minutes)
        assert 'Bespreek' in command(game, 'quest inleveren')
        command(game, 'n')
        assert 'niet automatisch beoordeeld' in command(game, 'quest inleveren')
        assert 'leerlogboek' in command(game, 'quest inleveren')
        saved = terminal.load(minutes)
        evidence, = saved['foundation']['learning_evidence']
        assert evidence['slot'] == f'17:{minutes}'
        assert purse.purse_value(saved['foundation']) == 300

print('PASS: both harbor orders, local stock, sale loss, bag access, paid work, merchant XP, and parcel practice with retries and reload')
