"""Publish a supported delivery schedule for a Waterdeep residential court."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

import re
from taalreiziger.engine import purse

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'civic:waterdeep_access'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_civic_court'
RESIDENTS = 'fd_wd_civic_entry'
LOADING = 'fd_wd_civic_loading'
RESIDENT_NOTICE = (
    CONTENT.text('resident_notice')
)
OFFERS = (
    CONTENT.text('offers')
)
CONDITIONS = (
    CONTENT.text('conditions')
)
PLANS = {
    'westpoort': {
        'start': '10', 'end': '11', 'priority': 'snelheid',
        'notice': CONTENT.text('plans_westpoort_notice'),
        'reaction': CONTENT.text('plans_westpoort_reaction'),
    },
    'oostpoort': {
        'start': '14', 'end': '15', 'priority': 'doorgang',
        'notice': CONTENT.text('plans_oostpoort_notice'),
        'reaction': CONTENT.text('plans_oostpoort_reaction'),
    },
}
REWARD = CONTENT.quest_reward()


def state(s):
    return foundation.initialize(s).setdefault('civic_access', {})


def progress(s):
    task = state(s)
    if task.get('draft'):
        return CONTENT.text('progress_return_2')
    return CONTENT.text('progress_return', value=len(task.get('sources', [])))


def observe(g, command):
    location = g.s['room']
    verb, _, target = command.partition(' ')
    target = target.removeprefix('de ').removeprefix('het ')
    reading = verb in {'onderzoek', 'bekijk'}
    if location == START and reading and target == 'buurtbord':
        decision = state(g.s).get('published')
        print(PLANS[decision]['notice'] if decision else CONTENT.text('observe_print'))
        return True
    if location == RESIDENTS and command == 'praat nadia over doorgang':
        decision = state(g.s).get('published')
        print(spoken_line(PLANS[decision]['reaction'] if decision else CONTENT.text('observe_print_spoken_line')))
        return True
    if location == RESIDENTS and reading and target == 'bewonersbrief':
        key, text = 'residents', RESIDENT_NOTICE
    elif location == LOADING and reading and target == 'werkrooster':
        key, text = 'offers', OFFERS
    elif location == LOADING and command == 'praat jasmin over lossen':
        key, text = 'conditions', CONDITIONS
    else:
        return False
    print(spoken_line(text) if verb == 'praat' else text)
    if KEY in g.s.get('acceptedQuests', []):
        sources = state(g.s).setdefault('sources', [])
        if key not in sources:
            sources.append(key)
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_3'))
        return True
    if action in {'start', 'lees'}:
        print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        print(CONTENT.text('perform_print_4'))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        return True
    if g.s['room'] != START:
        print(CONTENT.text('perform_print_7'))
        return True
    if action.startswith('adviseer '):
        if set(task.get('sources', [])) != {'residents', 'offers', 'conditions'}:
            print(CONTENT.text('perform_print_9'))
            return True
        match = re.fullmatch(
            CONTENT.text('perform_match'),
            action.rstrip('.!?'),
        )
        task['attempts'] = task.get('attempts', 0) + 1
        if match:
            gate, start, end, priority = match.groups()
            plan = PLANS[gate]
            if (start, end, priority) == (plan['start'], plan['end'], plan['priority']):
                task['draft'] = gate
                g.save()
                print(CONTENT.text('perform_print_11_message', value=plan['notice']))
                return True
        g.save()
        print(CONTENT.text('perform_print_8'))
        return True
    if action == 'inleveren':
        if not task.get('draft'):
            print(CONTENT.text('perform_print_10'))
            return True
        task['published'] = task['draft']
        task['complete'] = True
        f = foundation.initialize(g.s)
        purse.receive(f, REWARD)
        f['learning_evidence'].append({
            'task': KEY, 'attempts': task['attempts'], 'poort': task['published'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', REWARD=REWARD))
        return True
    print(CONTENT.text('perform_print_2'))
    return True
