"""S3: Play both investigations and check the alternative case follow-ups."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.magic_items import CHIME


def command(game, action, phrase=None, room=None):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(action)
    result = out.getvalue()
    if phrase:
        assert phrase in result, (action, result)
        print(f'> {action}')
        print(next(line for line in result.splitlines() if phrase in line))
    if room:
        assert game.s['room'] == room, (action, result)
    return result


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for choice, expected in [('familie', 'schrijft Elians zus'), ('wachtpost', 'vraagt de wachtpost')]:
        state = terminal.fresh()
        state['room'] = 'fd_wd_quay'
        terminal.persist(choice, state)
        game = terminal.Game(choice)

        command(game, 'ga onderzoek verdwijning', room='fd_case_wd_start')
        command(game, 'quest neem', 'De verdwenen kaartenmaker')
        command(game, f'quest vervolg {choice}', 'Leg eerst je onderbouwde conclusie vast')
        command(game, 'ga spoor verdwijning 1', room='fd_case_wd_inn')
        command(game, 'onderzoek het gastenregister', 'Donderdag, 18.20 uur')
        command(game, 'praat Roos over tijd', 'Getuigenverklaring genoteerd (1/2)')
        command(game, 'ga bureau voor vermiste reizigers', room='fd_case_wd_start')
        command(game, 'ga spoor verdwijning 2', room='fd_case_wd_watch')
        command(game, 'onderzoek het wachtverslag', 'veilig bij de volgende halte')
        command(game, 'praat Ilse over route', 'Getuigenverklaring genoteerd (2/2)')
        command(game, 'quest antwoord bij de toren', 'Dit antwoord volgt niet uit de bronnen')
        command(game, 'quest antwoord in de herberg')
        command(game, 'quest antwoord bij de uitkijktoren')
        command(game, 'quest antwoord veilig aangekomen', 'Drie feiten gecontroleerd')
        command(game, 'quest conclusie thuis wachtverslag', 'klopt nog niet')
        command(game, 'quest conclusie veilig wachtverslag', 'Zijn thuiskomst is nog niet bevestigd')
        command(game, f'quest vervolg {choice}', 'Bespreek het vervolg bij')
        command(game, 'ga bureau voor vermiste reizigers', room='fd_case_wd_start')
        command(game, f'quest vervolg {choice}', 'Voorstel:')
        game = terminal.Game(choice)
        assert not quest_system.done(game.s, 'case:verdwijning')
        command(game, 'onderzoek het vervolgbericht', 'nog geen vervolgbericht')
        command(game, 'quest inleveren', expected)
        command(game, 'verzameling', 'De kaartmunt')
        command(game, 'verzameling ring', 'De ring van de valse toon')
        command(game, 'quest inleveren', 'al uitbetaald')
        game = terminal.Game(choice)
        command(game, 'onderzoek het vervolgbericht', expected)
        command(game, 'quest vervolg familie', 'al geregistreerd')
        assert purse.purse_value(game.s['foundation']) == 342
        assert game.s['foundation']['learning_evidence'][0]['uitkomst'] == choice
        assert quest_system.done(game.s, 'case:verdwijning')

    command(game, 'ga oude kade', room='fd_wd_quay')
    command(game, 'zuid', room='fd_wd_ext00')
    command(game, 'reis Neverwinter boot', '38 koperstukken', 'fd_nw_ext01')
    command(game, 'draag ring', 'Je draagt de ring')
    command(game, 'reis Luskan boot', '44 koperstukken', 'fd_ls_coast_pier')
    command(game, 'zuid', room='fd_ls_quay')
    command(game, 'ga onderzoek vrijspraak', room='fd_case_ls_start')
    command(game, 'quest neem', 'De onterecht beschuldigde bootsman')
    command(game, 'ga spoor vrijspraak 1', room='fd_case_ls_registry')
    assert CHIME not in command(game, 'praat aaf over de aankomst', 'Volgens mij')
    command(game, 'onderzoek het passagiersregister', 'vertrok het veer')
    command(game, 'praat Aaf over gegeven', 'Getuigenverklaring genoteerd (1/2)')
    command(game, 'ga onderzoeksloket', room='fd_case_ls_start')
    command(game, 'ga spoor vrijspraak 2', room='fd_case_ls_warehouse')
    command(game, 'praat fer over de kade', CHIME)
    command(game, 'onderzoek het incidentverslag', 'pas om 14.40 uur')
    command(game, 'praat fer over zijn waarneming', 'ik zag Daan helemaal niet')
    command(game, 'praat Fer over tijd', 'Getuigenverklaring genoteerd (2/2)')
    command(game, 'quest antwoord 14.40', 'Dit antwoord volgt niet uit de bronnen')
    command(game, 'quest antwoord 14:00')
    command(game, 'quest antwoord 14:10-14:20')
    command(game, 'quest antwoord niet verenigbaar', 'Drie feiten gecontroleerd')
    command(game, 'quest conclusie diefstal incidentverslag', 'klopt nog niet')
    command(game, 'quest conclusie alibi passagiersregister', 'verdere verificatie')
    command(game, 'ga onderzoeksloket', room='fd_case_ls_start')
    command(game, 'quest inleveren', 'schort de beschuldiging')
    game = terminal.Game('wachtpost')
    assert quest_system.done(game.s, 'case:vrijspraak')
    assert quest_system.done(game.s, 'case:verdwijning')
    assert purse.purse_value(game.s['foundation']) == 300 + 42 - 38 - 44 + 46

print('PASS: two cases by two coastal legs, correctly awarded ring, both kinds of testimony, and one payout')
