"""Cover both new rooms, the evidence sequence and the persisted correction."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import delivery_correction as case
from taalreiziger.quests import dock_permit
from taalreiziger.engine import journey_planner
from taalreiziger.engine import magic_items
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, *commands):
    output = StringIO()
    with redirect_stdout(output):
        for line in commands:
            assert game.run(line)
    return output.getvalue()


def walk(game, target):
    route = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda first, second: quest_system.blocked_entry(game.s, first, second),
        save=game.s,
    )
    assert route is not None
    for step in route:
        command(game, step.command)
    assert game.s['room'] == target


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_civic_court'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('report', save)
    game = terminal.Game('report')

    command(game, 'noord', 'noord')
    assert game.s['room'] == case.START
    assert 'Wachtklerk Sela' in command(game, 'bekijk sela')
    assert case.TITLE + ' [B2]' in command(game, 'quest aanbod')
    command(game, 'quest neem', 'onderzoek meldingsblad')
    assert 'vraag Roel' in command(game, 'quest vraag lege handkar')
    assert 'Verduidelijk eerst' in command(game, 'quest besluit afgeleverd onbekend')
    command(game, 'oost')
    assert game.s['room'] == case.OFFICE
    assert 'Magazijnmedewerker Roel' in command(game, 'bekijk roel')
    assert case.ACCOUNT in command(game, 'praat roel over de melding')
    assert case.REGISTER in command(game, 'onderzoek ontvangstregister')
    command(game, 'west')
    assert 'Welke wagen' in command(game, 'quest vraag kist')
    assert 'noteert' in command(game, 'quest vraag een lege handkar')
    game = terminal.Game('report')
    assert 'H17 en H71' in command(game, 'quest besluit verdwenen onbekend')
    assert 'naam van de koerier' in command(game, 'quest besluit afgeleverd bekend')
    assert 'Geef eerst een besluit' in command(game, 'quest inleveren')
    assert purse.purse_value(game.s['foundation']) == 0
    assert case.RULING in command(game, 'quest besluit ontvangen onbekend')
    assert case.REPORT in command(game, 'onderzoek meldingsblad')
    output = command(game, 'quest inleveren')
    assert 'zet de melding recht' in output and 'magische beloning: de onzichtbaarheidsmantel' in output.lower() and '\nMagische beloning: ' in '\n' + output

    game = terminal.Game('report')
    assert case.RULING in command(game, 'onderzoek meldingsblad')
    command(game, 'quest inleveren', 'zuid', 'zuid')
    assert game.s['room'] == 'fd_wd_civic_court'
    assert purse.purse_value(game.s['foundation']) == case.REWARD
    assert game.s['foundation']['purse'] == {'goud': 0, 'zilver': 3, 'koper': 0}      # paid as 3 silver coins
    evidence, = game.s['foundation']['learning_evidence']
    assert evidence['task'] == case.KEY and evidence['attempts'] == 5

    for earlier in dock_permit.STAGES[:2]:
        walk(game, earlier.START)
        assert earlier.TITLE in command(game, 'quest neem ' + earlier.KEY)
        for source in earlier.sources:
            walk(game, source.room or earlier.START)
            assert source.text in command(game, source.command)
        walk(game, earlier.START)
        assert earlier.result in command(game, 'quest antwoord ' + earlier.answers[0])
        assert format(earlier.reward_money, 'cijfer') in command(game, 'quest inleveren')
    lobby = dock_permit.STAGES[2]
    walk(game, lobby.START)
    assert lobby.TITLE in command(game, 'quest neem ' + lobby.KEY)
    cloak_output = command(game, 'gebruik mantel')
    assert magic_items.CLOAK_END in cloak_output and 'Bron genoteerd' in cloak_output
    assert game.s['room'] == lobby.START
    assert 'Lees eerst beide bronnen' in command(game, 'quest antwoord ' + lobby.answers[0])
    source = lobby.sources[1]
    walk(game, source.room)
    assert source.text in command(game, source.command)
    walk(game, lobby.START)
    game = terminal.Game('report')
    assert lobby.result in command(game, 'quest antwoord ' + lobby.answers[0])
    command(game, 'quest inleveren')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['mantel']
    assert not any('invisib' in key for key in game.s['foundation'])

print('PASS: original cloak award, bounded scene within the later investigation, sources, reload and one payout')
