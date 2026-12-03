"""Profession enrolment, supervised placements and pay for verified work."""
from taalreiziger.engine import echo, purse
from taalreiziger.engine.money import copper

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.engine.professions import GUILD_BOARD, JOBS, NOOD_JOBS, PROFESSIONS, echo_variants
from taalreiziger.engine.world_clock import advance_clock, clock_minutes

CHOICE_XP = 3
BONUS_XP = 8
BASE_PAY = economy_amount('wages', 'careers.base_pay', 'pay')
SKILLED_PAY = economy_amount('wages', 'careers.skilled_pay', 'pay')
FIRST_HOURS = 4
TRAINING_HOURS = 48
SWITCH_HOURS = 72
SHIFT_HOURS = 2
RECOVERY_HOURS = 24
REPEAT_PAY = economy_amount('wages', 'careers.repeat_pay', 'pay')
RECOVERY_PAY = economy_amount('wages', 'careers.recovery_pay', 'pay')
TRAVEL_FUND = economy_amount('other', 'careers.travel_fund', 'amount')
TRAINING_JOBS = 2

JOB_IDS = {job['id'] for catalog in (JOBS, GUILD_BOARD) for jobs in catalog.values() for job in jobs} | {job['id'] for job in NOOD_JOBS}


def fresh():
    return {'started': False, 'qualified': [], 'placements': {}, 'paid_jobs': [],
            'switch_at': 0, 'repeat_at': 0, 'recovery_count': 0}


def migrate(foundation):
    """Keep an existing trade and prevent past wages from counting as new work."""
    if isinstance(foundation.get('career'), dict):
        return
    career = fresh()
    career['started'] = True
    career['qualified'] = [foundation['profession']]
    completed = {job for day in foundation['job_days'].values() if isinstance(day, list)
                 for job in day if isinstance(job, str)}
    completed.update(e['task'][4:] for e in foundation['learning_evidence']
                     if isinstance(e, dict) and isinstance(e.get('task'), str)
                     and e['task'].startswith('job:'))
    career['paid_jobs'] = sorted(JOB_IDS & completed)
    foundation['career'] = career


def now(save):
    return clock_minutes(save['worldClock'])


def remaining(until, minute):
    hours, minutes = divmod(max(0, until - minute), 60)
    return CONTENT.text('remaining_return', hours=hours, minutes=minutes)


def clear_job(f):
    f.update(job_pending=False, job_info=None)
    f.pop('job_selected', None)
    f.pop('job_mode', None)


def enrol(game, profession):
    save = game.s
    f = save['foundation']
    career = f['career']
    first = not career['started']
    career['started'] = True
    career['switch_at'] = now(save) + SWITCH_HOURS * 60
    f['profession'] = profession
    clear_job(f)
    if profession in career['qualified']:
        print(CONTENT.text('enrol_print', profession=profession))
    else:
        if profession not in career['placements']:
            hours = FIRST_HOURS if first else TRAINING_HOURS
            career['placements'][profession] = {'until': now(save) + hours * 60,
                                                'tasks': [], 'paid': first}
        placement = career['placements'][profession]
        print(CONTENT.text('enrol_print_2', value=CONTENT.text('training_paid') if placement['paid'] else CONTENT.text('training_unpaid'), profession=profession, TRAINING_JOBS=TRAINING_JOBS))
    game.save()


def check_qualification(game):
    save = game.s
    f = save['foundation']
    career = f['career']
    profession = f['profession']
    placement = career['placements'].get(profession)
    if placement and len(placement['tasks']) >= TRAINING_JOBS and now(save) >= placement['until']:
        career['qualified'].append(profession)
        del career['placements'][profession]
        print(CONTENT.text('check_qualification_print', profession=profession))
        return True
    return False


def profession_command(game, raw, at_workpost):
    save = game.s
    f = save['foundation']
    career = f['career']
    minute = now(save)
    active = f['profession']
    if check_qualification(game):
        game.save()
    if raw == 'beroep':
        print(CONTENT.text('profession_command_print_2', active=active) if career['started'] else
              CONTENT.text('profession_command_print_14'))
        print(CONTENT.text('profession_command_print_9'))
        for profession, info in PROFESSIONS.items():
            points = f['profession_xp'].get(profession, 0)
            rank = 'vakkracht' if points >= BONUS_XP else 'medewerker' if points >= CHOICE_XP else 'starter'
            print(CONTENT.text('profession_command_print_3', profession=profession, points=points, rank=rank, value=info['transfer']))
        placement = career['placements'].get(active)
        if placement:
            print(CONTENT.text('profession_command_print_4', value=CONTENT.text('paid') if placement['paid'] else CONTENT.text('unpaid'), value_2=len(placement['tasks']), TRAINING_JOBS=TRAINING_JOBS, value_4=remaining(placement['until'], minute)))
        if career['started'] and minute < career['switch_at']:
            print(CONTENT.text('profession_command_print_5', value=remaining(career['switch_at'], minute)))
        print(CONTENT.text('profession_command_print', CHOICE_XP=CHOICE_XP, BONUS_XP=BONUS_XP, SKILLED_PAY=SKILLED_PAY))
        print(CONTENT.text('profession_command_print_10'))
        print(CONTENT.text('profession_command_print_11'))
        print(CONTENT.text('profession_command_print_12'))
        return True

    argument = raw.removeprefix('beroep ')
    confirmed = argument.startswith('wissel ')
    choice = argument.removeprefix('wissel ')
    if choice not in PROFESSIONS:
        print(CONTENT.text('profession_command_print_13'))
    elif not at_workpost:
        print(CONTENT.text('profession_command_print_15'))
    elif career['started'] and choice == active:
        print(CONTENT.text('profession_command_print_6', active=active))
    elif career['started'] and minute < career['switch_at']:
        print(CONTENT.text('profession_command_print_7', value=remaining(career['switch_at'], minute)))
    elif career['started'] and not confirmed:
        details = CONTENT.text('profession_command_details_2') if choice in career['qualified'] else (
            CONTENT.text('profession_command_details', TRAINING_HOURS=TRAINING_HOURS, TRAINING_JOBS=TRAINING_JOBS))
        print(CONTENT.text('profession_command_print_8', details=details, choice=choice))
    else:
        enrol(game, choice)
    return True


def repeat_pay(save, maximum):
    f = save['foundation']
    return min(maximum, max(0, TRAVEL_FUND - purse.purse_value(f))) if now(save) >= f['career']['repeat_at'] else 0


def board_jobs(foundation):
    profession = foundation['profession']
    career = foundation['career']
    if profession not in career['qualified'] or profession in career['placements']:
        return []
    experience = foundation['profession_xp'].get(profession, 0)
    return [job for job in GUILD_BOARD[profession] if experience >= job['rank']
            and job['id'] not in career['paid_jobs']]


def work_rate(save, job, selected=False):
    f = save['foundation']
    placement = f['career']['placements'].get(f['profession'])
    if placement and not placement['paid']:
        return 'training', 0
    if job['id'] not in f['career']['paid_jobs']:
        points = f['profession_xp'].get(f['profession'], 0)
        return 'new', SKILLED_PAY if selected and points >= BONUS_XP else BASE_PAY
    return 'repeat', repeat_pay(save, REPEAT_PAY)


def show_recovery_limit(save):
    f = save['foundation']
    if purse.purse_value(f) >= TRAVEL_FUND:
        print(CONTENT.text('show_recovery_limit_print', TRAVEL_FUND=TRAVEL_FUND))
    else:
        print(CONTENT.text('show_recovery_limit_print_2', value=remaining(f['career']['repeat_at'], now(save))))


def present_job(game, job, *, mode, pay, selected=False):
    f = game.s['foundation']
    f.update(job_pending=True, job_info=job['id'], job_selected=selected, job_mode=mode)
    game.save()
    heading = CONTENT.text('present_job_heading') if mode == 'recovery' else CONTENT.text('present_job_heading_2') + f['profession'].upper()
    print(CONTENT.text('present_job_print', heading=heading, value=job['cefr'], pay=pay, SHIFT_HOURS=SHIFT_HOURS))
    if 'title' in job:
        print(job['title'])
    if mode == 'training':
        print(CONTENT.text('present_job_print_3'))
    elif mode == 'repeat':
        print(CONTENT.text('present_job_print_4'))
    print(job['text'])
    print(CONTENT.text('present_job_print_2'))


def remainder_line(mode, pay):
    """The line after the answer echo: what the answer earned, per mode."""
    if mode == 'new':
        return CONTENT.text('accept_answer_print_echo', pay=copper(pay))
    if mode == 'training':
        return CONTENT.text('accept_answer_print_7_echo')
    return CONTENT.text('accept_answer_print_2_echo', pay=copper(pay))


def accept_answer(game, answer, at_workpost, at_recovery_site):
    save = game.s
    f = save['foundation']
    career = f['career']
    recovery = f.get('job_mode') == 'recovery'
    if not f['job_pending']:
        print(CONTENT.text('accept_answer_print_3'))
        return
    if not (at_recovery_site if recovery else at_workpost):
        print(CONTENT.text('accept_answer_print_4'))
        return
    profession = f['profession']
    # k1-k3 stay resolvable: a save made before the n-pool may hold a pending recovery job from the courier list
    eligible = (*NOOD_JOBS, *JOBS['koerier']) if recovery else (*JOBS[profession], *board_jobs(f))
    job = next((job for job in eligible if job['id'] == f.get('job_info')), None)
    if job is None:
        clear_job(f)
        game.save()
        print(CONTENT.text('accept_answer_print_5'))
        return
    if answer not in job['answers']:
        print(CONTENT.text('accept_answer_print_6_message', value=job['hint']))
        return
    if recovery:
        mode, pay = 'recovery', repeat_pay(save, RECOVERY_PAY)
    else:
        mode, pay = work_rate(save, job, f.get('job_selected', False))
    if mode in {'repeat', 'recovery'} and not pay:
        show_recovery_limit(save)
        return

    if mode in {'repeat', 'recovery'}:
        career['repeat_at'] = now(save) + RECOVERY_HOURS * 60
        if recovery:
            career['recovery_count'] += 1
    elif mode == 'new':
        career['paid_jobs'].append(job['id'])
        f['profession_xp'][profession] = f['profession_xp'].get(profession, 0) + 1
    placement = career['placements'].get(profession)
    if placement and not recovery and job['id'] not in placement['tasks']:
        placement['tasks'].append(job['id'])

    # Record the first verified reading even if its first paid shift comes later.
    task = 'job:' + job['id']
    if mode in {'new', 'training'} and not any(entry.get('task') == task for entry in f['learning_evidence']
                                                if isinstance(entry, dict)):
        f['learning_evidence'].append({'task': task, 'profession': profession,
                                       'skill': job['skill'], 'result': CONTENT.feedback('accept_answer_result'),
                                       'mode': mode})
    purse.receive(f, pay)
    clear_job(f)
    advance_clock(save, SHIFT_HOURS * 60)
    check_qualification(game)
    game.save()
    # The answer echo says what the correct answer means; the remainder line says what it earned (spec 02, 10.1 B3).
    # Without echo content (or a remainder text) the old line stays.
    remainder = remainder_line(mode, pay)
    if remainder and echo.answer(game, echo_variants(job)):
        print(remainder)
    elif mode == 'new':
        print(CONTENT.text('accept_answer_print', pay=pay))
    elif mode == 'training':
        print(CONTENT.text('accept_answer_print_7'))
    else:
        print(CONTENT.text('accept_answer_print_2', pay=pay))


def work_command(game, raw, at_workpost, at_recovery_site):
    save = game.s
    f = save['foundation']
    career = f['career']
    if raw.startswith('werk antwoord '):
        accept_answer(game, raw.removeprefix('werk antwoord ').strip(' .!?'), at_workpost, at_recovery_site)
        return True

    recovery = raw == 'werk nood' or (raw == 'werk' and f['job_pending'] and f.get('job_mode') == 'recovery')
    if recovery:
        if not at_recovery_site:
            print(CONTENT.text('work_command_print_6'))
        elif raw == 'werk' and f['job_pending']:
            # CR1-1: bare `werk` re-reads the pending job (also an old k1-k3) whatever the pay; the answer path checks pay and limit
            job = next((j for j in (*NOOD_JOBS, *JOBS['koerier']) if j['id'] == f.get('job_info')),
                       NOOD_JOBS[career['recovery_count'] % len(NOOD_JOBS)])
            pay = repeat_pay(save, RECOVERY_PAY)
            if pay:
                present_job(game, job, mode='recovery', pay=pay)
            else:  # no pay now: the text only (the heading template carries the pay), then the limit; the job stays pending
                if 'title' in job:
                    print(job['title'])
                print(job['text'])
                show_recovery_limit(save)
        elif pay := repeat_pay(save, RECOVERY_PAY):
            present_job(game, NOOD_JOBS[career['recovery_count'] % len(NOOD_JOBS)], mode='recovery', pay=pay)
        else:
            show_recovery_limit(save)
        return True

    choosing = raw == 'werk kies' or raw.startswith('werk kies ')
    if raw != 'werk' and not choosing:
        print(CONTENT.text('work_command_print_4'))
        return True
    if not at_workpost:
        print(CONTENT.text('work_command_print_5'))
        return True
    if not career['started']:
        if choosing:
            print(CONTENT.text('work_command_print_7'))
            return True
        enrol(game, f['profession'])
    if check_qualification(game):
        game.save()
    profession = f['profession']
    jobs = JOBS[profession]
    points = f['profession_xp'].get(profession, 0)
    if choosing and points < CHOICE_XP:
        print(CONTENT.text('work_command_print', CHOICE_XP=CHOICE_XP))
        return True

    placement = career['placements'].get(profession)
    if placement and len(placement['tasks']) >= TRAINING_JOBS:
        print(CONTENT.text('work_command_print_2', value=remaining(placement['until'], now(save))))
        return True
    if placement:
        jobs = [job for job in jobs if job['id'] not in placement['tasks']]
    guild_jobs = board_jobs(f)
    if choosing:
        jobs = [*jobs, *guild_jobs]
    elif f['job_pending']:
        jobs = [*jobs, *(job for job in guild_jobs if job['id'] == f.get('job_info'))]
    available = [job for job in jobs if work_rate(save, job)[0] != 'repeat' or repeat_pay(save, REPEAT_PAY)]
    if not available:
        show_recovery_limit(save)
        if guild_jobs:
            print(CONTENT.text('work_command_print_8'))
        return True
    if choosing:
        job = next((job for job in available if job['id'] == raw.removeprefix('werk kies ')), None)
        if job is None:
            print(CONTENT.text('work_command_print_9'))
            for job in available:
                title = CONTENT.text('work_command_title', value=job['title']) if 'title' in job else ''
                print(CONTENT.text('work_command_print_3', value=job['id'], value_2=job['cefr'], title=title))
            print(CONTENT.text('work_command_print_10'))
            return True
    else:
        pending = f.get('job_info') if f['job_pending'] else None
        pending_job = next((item for item in available if item['id'] == pending), None)
        choosing = pending_job is not None and f.get('job_selected', False)
        job = pending_job or next((item for item in available if work_rate(save, item)[0] != 'repeat'), available[0])
    mode, pay = work_rate(save, job, choosing)
    present_job(game, job, mode=mode, pay=pay, selected=choosing)
    return True
