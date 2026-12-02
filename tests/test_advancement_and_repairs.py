"""Regression for careers, rewards, the parcel deadline and audit repairs."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import advancement
from taalreiziger import terminal


def command(game, *commands):
    out = StringIO()
    with redirect_stdout(out):
        for text in commands:
            assert game.run(text)
    return out.getvalue()


def start(slot, room, xp=0):
    save = terminal.fresh()
    save['room'] = room
    save['foundation']['profession_xp']['koerier'] = xp
    terminal.persist(slot, save)
    return terminal.Game(slot)


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    game = start('career', 'fd_bg_r00', 8)
    assert 'lading linnen' in command(game, 'praat marn over geruchten')
    assert 'nog niet' in command(game, 'speld bemiddelaar')
    assert '0/4' in command(game, 'verzameling')
    assert 'onderzoeker' in command(game, 'specialisatie geleerde')
    assert purse.purse_value(game.s['foundation']) == 300
    assert '75 koperstukken' in command(game, 'specialisatie handelaar')
    assert purse.purse_value(game.s['foundation']) == 300
    command(game, 'specialisatie wissel bemiddelaar')
    assert purse.purse_value(game.s['foundation']) == 225
    game = terminal.Game('career')
    from taalreiziger.quests.quest_system import LOCAL_QUESTS
    # Stage completion itself is exercised through hand-in in test_gray_harbor_chain.
    LOCAL_QUESTS[advancement.BROOCH].state(game.s)['complete'] = True
    assert 'onderzoeker' in command(game, 'speld geleerde')
    assert 'Speld van Twee Vakken: in je bezit' in command(game, 'verzameling')
    game = terminal.Game('career')
    assert advancement.active_classes(game.s) == ['bemiddelaar', 'onderzoeker']
    command(game, 'oost', 'zuid')
    assert game.s['room'] == 'fd_bg_r05'
    command(game, 'beroep koerier')
    assert '30 koperstukken' in command(game, 'werk kies k2')
    assert '30 koperstukken' in command(game, 'werk')
    assert 'niet de gezochte' in command(game, 'werk antwoord morgen')
    assert purse.purse_value(game.s['foundation']) == 225
    assert '30 koperstukken' in command(game, 'werk antwoord 16.00')
    assert 'vakkracht' in command(game, 'beroep')
    assert 'weer van beroep wisselen' in command(game, 'beroep wissel geleerde')
    command(game, *(['wacht 12'] * 6))
    assert 'Bevestig met beroep wissel geleerde' in command(game, 'beroep geleerde')
    assert 'onbetaalde opleiding' in command(game, 'beroep wissel geleerde')
    assert 'vanaf 3 punten' in command(game, 'werk kies g3')
    command(game, 'werk', 'werk antwoord maandag')
    assert 'klasse balans' in command(game, 'specialisatie premie')
    game = terminal.Game('career')
    assert 'klasse balans' in command(game, 'specialisatie premie')
    assert purse.purse_value(game.s['foundation']) == 225 + 30
    assert game.s['foundation']['profession_xp'] == {'koerier': 9}
    command(game, 'speld af')
    assert advancement.active_classes(game.s) == ['bemiddelaar']

    game = start('deadline', 'fd_wd_stop')
    command(game, 'quest neem ' + terminal.quest_system.CONTRACT_ID, 'quest antwoord de gewone karavaan veertig koperstukken twee dagen')
    assert game.s['foundation']['quest_state'] == 'delivery'
    command(game, *(['wacht 12'] * 3), 'reis neverwinter gewone', 'oost', 'oost')
    assert 'verstreken' in command(game, 'quest inleveren')
    assert purse.purse_value(game.s['foundation']) == 260
    command(game, 'west', 'west', 'reis waterdeep gewone', 'quest neem ' + terminal.quest_system.CONTRACT_ID, 'quest antwoord gewone 40 2')
    assert game.s['foundation']['quest_state'] == 'delivery'
    command(game, 'reis neverwinter gewone', 'oost', 'oost')
    assert '11 zilverstukken' in command(game, 'quest inleveren')
    assert purse.purse_value(game.s['foundation']) == 290
    command(game, 'quest inleveren')
    assert purse.purse_value(game.s['foundation']) == 290

    game = start('geography', 'fd_ll_guild')
    command(game, 'zuid', 'noord')
    assert game.s['room'] == 'fd_ll_guild'
    game = start('gallery', 'fd_wd_fiction_gallery')
    command(game, 'oost', 'west')
    assert game.s['room'] == 'fd_wd_fiction_gallery'
    game = start('npc', 'fd_ca_hall_receiving')
    assert 'ontvangstkaart' in command(game, 'praat mette')

    game = start('beginner', 'fd_wd_ext05')
    assert 'Waar kan ik wachten? [A1]' in command(game, 'quest neem waar kan ik wachten')
    command(game, 'praat lotte over wachten', 'onderzoek openingstijden')
    assert 'welke plek al open' in command(game, 'quest antwoord infobalie')
    command(game, 'quest antwoord in de wachtruimte', 'quest inleveren')
    assert 'vanaf acht uur' in command(game, 'onderzoek het routekaartje')
    assert purse.purse_value(game.s['foundation']) == 314

    game = start('advanced', 'fd_bg_r07')
    assert 'Wat mag in het openbare verslag? [B2]' in command(game, 'quest neem wat mag in het openbare verslag')
    command(game, 'onderzoek het aankomstboek', 'noord', 'west')
    assert game.s['room'] == 'fd_bg_r02'
    command(game, 'onderzoek het toegangsbericht', 'oost', 'zuid')
    assert 'de telling klaar is' in command(game, 'quest antwoord onbevestigd niet geteld')
    assert 'Zelfcheck' in command(game, 'quest antwoord intern controle van de verpakking')
    command(game, 'quest inleveren')
    game = terminal.Game('advanced')
    assert 'aantal blijft intern' in command(game, 'onderzoek het openbare verslag')
    assert purse.purse_value(game.s['foundation']) == 336

print('PASS: career ranks, both active classes after reload, rare rewards, deadline retry, directions and NPC greeting')
