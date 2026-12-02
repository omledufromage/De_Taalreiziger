"""Exercise the real terminal commands for a zero-cash ordinary fare."""
from taalreiziger.engine import purse
from taalreiziger.engine.careers import RECOVERY_PAY, TRAVEL_FUND
from taalreiziger.engine.professions import JOBS


def earn_fare(game, command, required):
    assert 0 < required <= TRAVEL_FUND
    foundation = game.s['foundation']
    for _ in range(12):
        before = purse.purse_value(foundation)
        if before >= required:
            return
        output = command('werk nood')
        if 'NOODWERK' not in output:
            assert 'Nieuw betaald herhaal- of noodwerk over' in output, output
            command('wacht 12')
            command('wacht 12')
            continue
        job = next(job for job in JOBS['koerier'] if job['id'] == foundation['job_info'])
        assert 'niet de gezochte' in command('werk antwoord onzin')
        assert purse.purse_value(foundation) == before
        assert 'Correct begrepen' in command('werk antwoord ' + job['answers'][0])
        assert purse.purse_value(foundation) == min(TRAVEL_FUND, before + RECOVERY_PAY)
    assert purse.purse_value(foundation) >= required
