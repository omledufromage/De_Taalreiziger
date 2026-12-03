"""End-to-end terminal dispatch, topology, travel and saved-state regressions."""
import contextlib
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import coastal_dispatch as dispatch
from taalreiziger.engine import foundation
from taalreiziger import terminal
from taalreiziger.engine.world_clock import advance_clock

outbound = (dispatch.LANDING, 'boot', 'coastal', 38, 36)
inbound = (dispatch.PIER, 'boot', 'coastal', 38, 36)
assert list(foundation.travel_services(dispatch.PIER)) == [outbound]
assert inbound in list(foundation.travel_services(dispatch.LANDING))
for stop, port in foundation.PORTS.items():
    assert terminal.ROOM_SETTINGS[stop] == 'water'
    assert port['workpost'] in foundation.GUILDS
    assert port['water'] == 'Zee van Zwaarden'
assert not any(service[2] == 'coastal' for service in foundation.travel_services('fd_sm_r00'))

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp)/'backups'
):
    base = terminal.fresh()
    base['room'] = dispatch.START
    base['foundation']['purse'] = purse.from_legacy(38)
    terminal.persist('coast', base)
    game = terminal.Game('coast')

    def command(raw):
        result = io.StringIO()
        with contextlib.redirect_stdout(result):
            game.run(raw)
        return result.getvalue()

    assert 'Nele' in command('bekijk Nele')
    assert 'Volg eerst' in command('quest antwoord boot 38 36')
    assert 'maximaal 50' in command('quest neem ' + dispatch.TITLE)
    assert 'Controleer beide' in command('quest antwoord gewone 40 48')
    assert dispatch.state(game.s).get('approved_at') is None
    assert 'Ilyas' in command('quest inleveren')
    assert 'Nele geeft' in command('quest antwoord de kustboot 38 koperstukken 36 uur')
    game = terminal.Game('coast')
    assert dispatch.state(game.s)['attempts'] == 2
    command('west')
    assert game.s['room'] == dispatch.PIER
    assert '38 koper / 36 uur' in command('routes')
    assert 'kustboot 38 koperstukken / 36 uur' in command('atlas')
    assert 'niet rechtstreeks' in command('reis silverymoon boot')
    assert 'niet rechtstreeks' in command('reis neverwinter gewone')
    assert purse.purse_value(game.s['foundation']) == 38
    before = dispatch.minutes(game.s['worldClock'])
    assert 'met de boot naar Neverwinter' in command('reis neverwinter boot')
    assert dispatch.minutes(game.s['worldClock']) - before == 36*60
    assert game.s['room'] == dispatch.LANDING
    assert purse.purse_value(game.s['foundation']) == 0
    before = dict(game.s['worldClock'])
    assert 'niet genoeg geld' in command('reis waterdeep boot')
    assert game.s['worldClock'] == before
    command('west')
    command('noord')
    assert game.s['room'] == foundation.PORTS[dispatch.LANDING]['workpost']
    assert 'WERK' in command('werk')
    job = next(j for j in foundation.PROFESSION_JOBS['koerier']
               if j['id'] == game.s['foundation']['job_info'])
    pending, evidence, paid = (game.s['foundation']['job_pending'], len(game.s['foundation']['learning_evidence']),
                               len(game.s['foundation']['career']['paid_jobs']))
    assert pending
    command('werk antwoord '+job['answers'][0])
    assert not game.s['foundation']['job_pending']      # the answer was accepted: the job is done and paid, whatever the echo says
    assert len(game.s['foundation']['career']['paid_jobs']) == paid + 1 and len(game.s['foundation']['learning_evidence']) == evidence + 1
    command('zuid')
    for step in range(4):
        command('oost')
    assert game.s['room'] == dispatch.SUBMIT
    assert 'Ilyas' in command('onderzoek Ilyas')
    game.save()
    successful = terminal.load('coast')
    advance_clock(game.s, 5*60)
    assert 'al vertrokken' in command('quest inleveren')
    terminal.persist('coast', successful)
    game = terminal.Game('coast')
    expected = purse.purse_value(game.s['foundation']) + dispatch.BRIEFS['depot']['reward']
    assert 'Beloning: 85' in command('quest inleveren')
    assert purse.purse_value(game.s['foundation']) == expected
    game = terminal.Game('coast')
    assert 'al bezorgd' in command('quest inleveren')
    assert purse.purse_value(game.s['foundation']) == expected
    for step in range(3):
        command('west')
    assert 'met de boot naar Waterdeep' in command('reis waterdeep boot')
    assert terminal.load('coast')['room'] == dispatch.PIER
    assert purse.purse_value(game.s['foundation']) == expected - 38

    base['foundation']['purse'] = purse.from_legacy(70)
    terminal.persist('road', base)
    game = terminal.Game('road')
    command('quest neem ' + dispatch.TITLE)
    assert 'brug gaat dicht' in command('quest kies omleiding')
    assert 'Controleer beide' in command('quest antwoord boot 38 36')
    assert 'karavaanhalte' in command('quest antwoord snelle karavaan 70 24')
    for step in ('west', 'noord', 'west'):
        command(step)
    assert 'met de karavaan' in command('reis neverwinter snelle')
    for step in ('oost', 'oost', 'zuid', 'oost', 'oost', 'oost', 'oost'):
        command(step)
    result = command('quest inleveren')
    assert 'wegwijzers voor de omleiding' in result and 'Beloning: 12 zilverstukken' in result
    assert purse.purse_value(terminal.load('road')['foundation']) == 120
    assert terminal.load('road')['foundation']['purse'] == {'goud': 0, 'zilver': 12, 'koper': 0}      # paid as 12 silver coins

print('PASS: coastal routes, travel hours and fare, comprehension, deadline, paid recovery, persistence and one-time payout')
