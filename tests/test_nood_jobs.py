"""`werk nood` draws from its own pool n1-n10 (TODO 43); the regular courier work keeps k1-k3; old saves with k1-k3 pending still pay."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import careers, purse
from taalreiziger.engine.professions import ECHOES, JOBS, NOOD_JOBS


def run(game, action, *, expect='', absent=None):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action)
    text = out.getvalue()
    assert expect in text, (action, expect, text)
    assert absent is None or absent not in text, (action, absent, text)
    return text


def wait(game, hours):
    for _ in range(hours // 12):
        run(game, 'wacht 12')


assert [job['id'] for job in NOOD_JOBS] == [f'n{n}' for n in range(1, 11)]
assert [job['id'] for job in JOBS['koerier']] == ['k1', 'k2', 'k3']
assert [job['cefr'] for job in NOOD_JOBS] == ['A1', 'A2', 'A2', 'A2', 'A2', 'A2', 'A2', 'B1', 'A2', 'A2']
assert all(job['profession'] == 'koerier' and job['answers'] and job['hint'] and job['skill'] and job['text'] for job in NOOD_JOBS)
assert all(job['id'] in ECHOES and job['id'] in careers.JOB_IDS for job in NOOD_JOBS)
assert not {job['id'] for job in NOOD_JOBS} & {job['id'] for job in JOBS['koerier']}

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    state = terminal.fresh()
    state['room'] = 'fd_wd_stop'
    terminal.persist('nood', state)
    game = terminal.Game('nood')
    f = game.s['foundation']

    # The ten jobs in order, each answer accepted, a wrong one refused; the cycle restarts after n10.
    for turn in range(12):
        job = NOOD_JOBS[turn % 10]
        f['purse'] = purse.from_legacy(0)
        run(game, 'werk nood', expect=job['text'])
        assert f['job_info'] == job['id'] and f['job_pending'] and f['job_mode'] == 'recovery'
        run(game, 'werk antwoord onzin', expect=job['hint'])
        assert f['job_pending'] and purse.purse_value(f) == 0
        for answer in job['answers']:       # every listed answer is accepted, one per round
            f['job_info'], f['job_pending'], f['job_mode'] = job['id'], True, 'recovery'
            f['career']['repeat_at'] = 0
            f['purse'] = purse.from_legacy(0)
            count = f['career']['recovery_count']
            run(game, 'werk antwoord ' + answer)
            assert not f['job_pending'] and purse.purse_value(f) > 0 and f['career']['recovery_count'] == count + 1
            f['career']['recovery_count'] = count
        f['career']['recovery_count'] = turn + 1
        f['career']['repeat_at'] = 0
    assert f['career']['paid_jobs'] == []           # emergency work is not a regular shift

    # The regular courier profession still gives k1 first, never an n-job.
    state = terminal.fresh()
    state['room'] = 'fd_wd_guild'
    terminal.persist('regular', state)
    regular = terminal.Game('regular')
    run(regular, 'beroep koerier')
    text = run(regular, 'werk', expect=JOBS['koerier'][0]['text'])
    assert not any(job['text'] in text for job in NOOD_JOBS)

    # An old save (before the n-pool) with a pending recovery job k2: the answer still resolves and pays as before.
    state = terminal.fresh()
    state['room'] = 'fd_wd_stop'
    old = state['foundation']
    old['purse'] = purse.from_legacy(0)
    old['career']['recovery_count'] = 1
    old.update(job_pending=True, job_info='k2', job_mode='recovery', job_selected=False)
    terminal.persist('old', state)
    game = terminal.Game('old')
    f = game.s['foundation']
    assert f['job_info'] == 'k2' and f['job_pending']
    run(game, 'werk', expect=JOBS['koerier'][1]['text'])      # CR1-1: re-reading shows the pending k2, not n2
    assert f['job_info'] == 'k2' and f['job_pending'] and f['job_mode'] == 'recovery'
    run(game, 'werk antwoord onzin', expect=JOBS['koerier'][1]['hint'])
    run(game, 'werk antwoord ' + JOBS['koerier'][1]['answers'][0])
    assert not f['job_pending'] and purse.purse_value(f) == careers.RECOVERY_PAY and f['career']['recovery_count'] == 2
    wait(game, 48)
    run(game, 'werk nood', expect=NOOD_JOBS[2]['text'])      # the next emergency job is n3: the counter carries on

    # CR1-1 (code review): a pending recovery job is re-read by bare `werk` even in cooldown or at the travel fund.
    f['career']['repeat_at'] = 10 ** 9
    f.update(job_pending=True, job_info='n4', job_mode='recovery')
    out = run(game, 'werk', expect=NOOD_JOBS[3]['text'])
    assert ' 0 koperstukken' not in out and 'Beloning' not in out
    assert careers.CONTENT.text('show_recovery_limit_print_2', value=careers.remaining(f['career']['repeat_at'], careers.now(game.s))) in out
    assert f['job_pending'] and f['job_info'] == 'n4'
    f['career']['repeat_at'] = 0
    f['purse'] = purse.from_legacy(careers.TRAVEL_FUND + 5)
    out = run(game, 'werk', expect=NOOD_JOBS[3]['text'])
    assert ' 0 koperstukken' not in out and 'Beloning' not in out and careers.CONTENT.text('show_recovery_limit_print', TRAVEL_FUND=careers.TRAVEL_FUND) in out
    assert f['job_pending'] and f['job_info'] == 'n4'

print('PASS: werk nood uses n1-n10 in order, answers checked, k1-k3 stay courier work, old pending k-job pays')
