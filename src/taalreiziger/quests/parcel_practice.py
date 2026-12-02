"""Parcel collection and a follow-up about changed opening hours."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

import re

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'practice:parcel'
LEVEL = CONTENT.level
TITLE = CONTENT.title
START = 'fd_wd_language_hall'
STUDIO = 'fd_wd_modern_studio'
MESSAGE = (
    CONTENT.text('message')
)
HOURS = (
    CONTENT.text('hours')
)
FORMS = {
    'afhalen': CONTENT.text('forms_afhalen'),
    'bezorgen': CONTENT.text('forms_bezorgen'),
    'terugsturen': CONTENT.text('forms_terugsturen'),
}


FOLLOWUP = (
    CONTENT.text('followup')
)
NEXT_STEPS = (
    CONTENT.text('next_steps_1'),
    CONTENT.text('next_steps_2'),
    CONTENT.text('next_steps_3'),
)
REASONS = (
    CONTENT.text('reasons_1'),
    CONTENT.text('reasons_2'),
    CONTENT.text('reasons_3'),
)
FOLLOWUP_USAGE = CONTENT.text('followup_usage')
WRITING_PROMPT = (
    CONTENT.text('writing_prompt')
)
WRITING_MODEL = (
    CONTENT.text('writing_model')
)


def state(s):
    return foundation.initialize(s).setdefault('parcel_practice', {})


def progress(s):
    task = state(s)
    if task.get('collected'):
        return CONTENT.text('progress_return_2')
    if task.get('slot'):
        return CONTENT.text('progress_return_3')
    return CONTENT.text('progress_return')


def observe(g, command):
    room = g.s['room']
    fixtures = {
        START: ('folderkast', CONTENT.text('observe_fixtures_2'), MESSAGE, 'message'),
        STUDIO: ('informatiebord', CONTENT.text('observe_fixtures_2_2'), HOURS, 'hours'),
    }
    if room not in fixtures:
        return False
    verb, _, target = command.partition(' ')
    short, long, content, key = fixtures[room]
    if verb not in {'bekijk', 'onderzoek'} or target not in {short, long}:
        return False
    print(content)
    if KEY in g.s.get('acceptedQuests', []):
        task = state(g.s)
        if not task.get(key):
            task[key] = True
            g.save()
    return True


def followup(g, task, action):
    if g.s['room'] != START or not task.get('complete'):
        print(CONTENT.text('followup_print_3'))
        return True

    practice = task.get('followup', {})
    if action == 'vervolg':
        print(CONTENT.text('followup_print_4'))
        print(FOLLOWUP)
        if practice.get('checked'):
            print(WRITING_PROMPT)
            return True
        print(CONTENT.text('followup_print_5'))
        for index, choice in enumerate(NEXT_STEPS, 1):
            print(CONTENT.text('followup_print', index=index, choice=choice))
        print(CONTENT.text('followup_print_6'))
        for index, reason in enumerate(REASONS, 1):
            print(CONTENT.text('followup_print_2', index=index, reason=reason))
        print(FOLLOWUP_USAGE)
        if not practice.get('opened'):
            task['followup'] = {'opened': True, 'attempts': 0}
            g.save()
        return True

    if action == 'vervolg voorbeeld':
        if not practice.get('checked'):
            print(CONTENT.text('followup_print_10'))
            return True
        print(CONTENT.text('followup_print_7'))
        print(CONTENT.text('followup_print_11_message', WRITING_MODEL=WRITING_MODEL))
        print(CONTENT.text('followup_print_8'))
        return True

    answer = re.fullmatch(CONTENT.text('followup_answer'), action)
    if not practice.get('opened'):
        print(CONTENT.text('followup_print_9'))
    elif practice.get('checked'):
        print(CONTENT.text('followup_print_12'))
    elif not answer:
        print(FOLLOWUP_USAGE)
    else:
        choice_ok = answer[1] == '2'
        reason_ok = answer[2] == '3'
        practice['attempts'] += 1
        if not choice_ok:
            print(CONTENT.text('followup_print_13'))
        if not reason_ok:
            print(CONTENT.text('followup_print_14'))
        if choice_ok and reason_ok:
            practice['checked'] = True
            foundation.initialize(g.s)['learning_evidence'].append({
                'task': KEY + ':gewijzigde-openingsuren',
                'skill': CONTENT.text('followup_skill'),
                'attempts': practice['attempts'],
                'result': CONTENT.feedback('followup_result'),
                'assessment_limits': CONTENT.text('followup_assessment_limits'),
            })
            print(spoken_line(CONTENT.text('followup_print_spoken_line')))
            print(WRITING_PROMPT)
        else:
            print(CONTENT.text('followup_print_15'))
        g.save()
    return True


def perform(g, action):
    task = state(g.s)
    loc = g.s['room']
    if action == 'vervolg' or action.startswith('vervolg '):
        return followup(g, task, action)
    if task.get('complete'):
        print(CONTENT.text('perform_print_4'))
        return True
    if action in {'start', 'lees'}:
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        print(CONTENT.text('perform_print_7'))
        if task.get('slot'):
            print(CONTENT.text('perform_print_11'))
            for key, sentence in FORMS.items():
                print(CONTENT.text('perform_print_2', key=key, sentence=sentence))
        return True
    if action.startswith('plan '):
        if loc != START or not (task.get('message') and task.get('hours')):
            print(CONTENT.text('perform_print_12'))
            return True
        if task.get('collected'):
            print(CONTENT.text('perform_print_13'))
            return True
        match = re.fullmatch(CONTENT.text('perform_match'), action.rstrip('!?'))
        task['attempts'] = task.get('attempts', 0) + 1
        if match and match[1] == 'vrijdag' and match[2] == '17' and '30' <= match[3] <= '59':
            task['slot'] = f'17:{match[3]}'
            g.save()
            print(CONTENT.text('perform_print_14'))
        else:
            g.save()
            print(CONTENT.text('perform_print_15'))
        return True
    if action == 'verzoeken':
        if loc != STUDIO or not task.get('slot'):
            print(CONTENT.text('perform_print_16'))
            return True
        for key, sentence in FORMS.items():
            print(CONTENT.text('perform_print', key=key, sentence=sentence))
        print(CONTENT.text('perform_print_8'))
        return True
    if action.startswith('vraag '):
        if loc != STUDIO or not task.get('slot'):
            print(CONTENT.text('perform_print_17'))
            return True
        if task.get('collected'):
            print(CONTENT.text('perform_print_18'))
            return True
        task['attempts'] += 1
        match = re.fullmatch(r'vraag afhalen (p42) (?:(?:mijn|de|een) )?(identiteitskaart|e-id|eid)',
                             action.rstrip('.!?'))
        if match:
            task['collected'] = True
            print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        else:
            print(CONTENT.text('perform_print_19'))
        g.save()
        return True
    if action == 'inleveren':
        if loc != START or not task.get('collected'):
            print(CONTENT.text('perform_print_20'))
            return True
        task['complete'] = True
        foundation.initialize(g.s)['learning_evidence'].append({
            'task': KEY, 'attempts': task['attempts'], 'slot': task['slot'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print_9'))
        print(CONTENT.text('perform_print_10'))
        return True
    print(CONTENT.text('perform_print_3'))
    return True
