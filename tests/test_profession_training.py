"""Check the apprenticeship, the shared pay limit and migration from older saves."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import careers
from taalreiziger import terminal
from taalreiziger.engine.professions import JOBS, NOOD_JOBS
from taalreiziger.engine.world_clock import advance_clock, clock_minutes


def run(game, action, *, expect=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action)
    assert expect in out.getvalue(), (action, expect, out.getvalue())
    return out.getvalue()


def submit(game, profession, job, *, paid=0):
    before = deepcopy(game.s)
    run(game, 'werk antwoord onzin', expect='Tip:')
    assert game.s == before
    task = next(task for task in (*JOBS[profession], *NOOD_JOBS) if task['id'] == job)
    run(game, 'werk antwoord ' + task['answers'][0])
    assert purse.purse_value(game.s['foundation']) == purse.purse_value(before['foundation']) + paid
    assert clock_minutes(game.s['worldClock']) == clock_minutes(before['worldClock']) + 120


def wait(game, hours):
    for _ in range(hours // 12):
        run(game, 'wacht 12')


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    state = terminal.fresh()
    state['room'] = 'fd_wd_gate'
    terminal.persist('new', state)
    game = terminal.Game('new')
    run(game, 'beroep handelaar', expect='bij een werkpost')
    run(game, 'loopbaan route', expect='Werkpost')
    game.s['room'] = 'fd_wd_guild'
    run(game, 'werk kies', expect='Kies eerst een beroep')
    assert not game.s['foundation']['career']['started']
    run(game, 'beroep handelaar', expect='een betaalde opleiding')
    run(game, 'werk', expect='25 koperstukken')
    submit(game, 'handelaar', 'h1', paid=25)
    run(game, 'werk', expect=JOBS['handelaar'][1]['text'])
    game = terminal.Game('new')
    submit(game, 'handelaar', 'h2', paid=25)
    run(game, 'beroep', expect='huidige beroep: handelaar')
    assert game.s['foundation']['career']['qualified'] == ['handelaar']
    run(game, 'werk', expect=JOBS['handelaar'][2]['text'])
    submit(game, 'handelaar', 'h3', paid=25)
    run(game, 'werk', expect='De reiskas vult alleen aan')
    run(game, 'beroep wissel geleerde', expect='weer van beroep wisselen')

    # At the exact cooldown boundary, preview remains distinct from switching.
    career = game.s['foundation']['career']
    advance_clock(game.s, career['switch_at'] - clock_minutes(game.s['worldClock']) - 1)
    run(game, 'beroep wissel geleerde', expect='0 uur en 1 min.')
    advance_clock(game.s, 1)
    run(game, 'beroep geleerde', expect='Bevestig met beroep wissel geleerde')
    assert game.s['foundation']['profession'] == 'handelaar'
    run(game, 'beroep wissel geleerde', expect='een onbetaalde opleiding')
    wait(game, 12)
    run(game, 'werk', expect='Dit werk is onbetaald')
    submit(game, 'geleerde', 'g1')
    run(game, 'werk', expect=JOBS['geleerde'][1]['text'])
    game = terminal.Game('new')
    submit(game, 'geleerde', 'g2')
    assert game.s['foundation']['profession_xp'] == {'handelaar': 3}
    run(game, 'werk', expect='Je opleidingsopdrachten zijn klaar')
    until = game.s['foundation']['career']['placements']['geleerde']['until']
    advance_clock(game.s, until - clock_minutes(game.s['worldClock']) - 1)
    run(game, 'beroep', expect='2/2 opdrachten')
    advance_clock(game.s, 1)
    run(game, 'beroep', expect='gekwalificeerd als geleerde')
    run(game, 'beroep wissel handelaar', expect='weer van beroep wisselen')
    for job in JOBS['geleerde']:
        run(game, 'werk', expect=job['text'])
        submit(game, 'geleerde', job['id'], paid=25)
    wait(game, 24)
    run(game, 'beroep wissel koerier', expect='een onbetaalde opleiding')
    wait(game, 48)
    run(game, 'beroep', expect='0/2 opdrachten')
    run(game, 'werk', expect='Dit werk is onbetaald')
    submit(game, 'koerier', 'k1')
    run(game, 'werk', expect=JOBS['koerier'][1]['text'])
    submit(game, 'koerier', 'k2')
    assert game.s['foundation']['career']['qualified'] == ['handelaar', 'geleerde', 'koerier']
    for job in JOBS['koerier']:
        run(game, 'werk', expect=job['text'])
        submit(game, 'koerier', job['id'], paid=25)
    f = game.s['foundation']
    assert len(set(f['career']['paid_jobs'])) == 9 and purse.purse_value(f) == 300 + 9 * 25
    assert f['profession_xp'] == {'handelaar': 3, 'geleerde': 3, 'koerier': 3}
    assert len(f['learning_evidence']) == 9
    wait(game, 24)
    run(game, 'beroep wissel handelaar', expect='eerdere kwalificatie blijft geldig')
    assert game.s['foundation']['profession'] == 'handelaar'
    run(game, 'werk', expect='De reiskas vult alleen aan')
    paid = deepcopy(f['profession_xp'])
    records = deepcopy(f['learning_evidence'])

    # One cooldown covers both types of repeat work, across different posts and roles.
    f['purse'] = purse.from_legacy(0)
    run(game, 'werk', expect='12 koperstukken')
    submit(game, 'handelaar', 'h1', paid=12)
    game.s['room'] = 'fd_wd_stop'
    run(game, 'werk nood', expect='Nieuw betaald herhaal- of noodwerk over')
    wait(game, 24)
    run(game, 'werk nood', expect='20 koperstukken')
    game = terminal.Game('new')
    submit(game, 'koerier', 'n1', paid=20)
    f = game.s['foundation']
    assert f['career']['recovery_count'] == 1
    game.s['room'] = 'fd_wd_guild'
    run(game, 'werk', expect='Nieuw betaald herhaal- of noodwerk over')
    fund = careers.TRAVEL_FUND          # careers.TRAVEL_FUND (the engine constant)
    f['purse'] = purse.from_legacy(fund - 13)
    wait(game, 24)
    run(game, 'werk nood', expect='Beloning: 13 koperstukken')
    submit(game, 'koerier', 'n2', paid=13)
    wait(game, 24)
    run(game, 'werk nood', expect=f'De reiskas vult alleen aan tot {fund}')
    assert f['profession_xp'] == paid and f['learning_evidence'] == records

    # Like a real old profile, paid history can come from a daily register or the evidence.
    state = terminal.fresh()
    state['room'] = 'fd_wd_guild'
    f = state['foundation']
    del f['career'], f['purse']
    f.update(coins=800, profession='geleerde', profession_xp={'geleerde': 9},
             job_days={'0': ['g1', 'g2']}, learning_evidence=[{'task': 'job:g3'}])
    terminal.persist('old', state)
    game = terminal.Game('old')
    f = game.s['foundation']
    assert purse.purse_value(f) == 800 and f['profession_xp'] == {'geleerde': 9}
    assert f['career']['qualified'] == ['geleerde'] and f['career']['paid_jobs'] == ['g1', 'g2', 'g3']
    run(game, 'werk', expect='De reiskas vult alleen aan')
    run(game, 'beroep wissel handelaar', expect='een onbetaalde opleiding')

print('PASS: paid start, all nine tasks, cooldown boundaries, unpaid retraining, returning trade, shared travel cap and old wages')
