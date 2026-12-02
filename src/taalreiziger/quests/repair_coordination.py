"""Neverwinter's tenant, contractor and bridge-closure coordination quest."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

import re
from taalreiziger.engine import purse

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'repair:neverwinter'
LEVEL = CONTENT.level
TITLE = CONTENT.title
START = 'fd_nw_ext03'
WORKSHOP = 'fd_nw_ext07'
HOUSING = 'fd_nw_ext08'
BRIDGE = 'fd_nw_ext09'
NOTICE = (CONTENT.text('notice'))
OFFERS = (CONTENT.text('offers'))
REPORT = (CONTENT.text('report'))
PLANS = {
    'noodherstelling': ('vandaag', '16', 'stadsplein'),
    'definitief': ('morgen', '9', 'voetbrug'),
}
OUTCOMES = {
    'noodherstelling': CONTENT.text('outcomes_noodherstelling'),
    'definitief': CONTENT.text('outcomes_definitief'),
}
SOURCES = {WORKSHOP: OFFERS, HOUSING: REPORT, BRIDGE: NOTICE}
REWARD = CONTENT.quest_reward()


def state(s):
    return foundation.initialize(s).setdefault('neverwinter_repair', {})


def progress(s):
    task = state(s)
    if task.get('confirmed'):
        return CONTENT.text('progress_return_2')
    if task.get('plan'):
        return CONTENT.text('progress_return_3')
    return CONTENT.text('progress_return', value=len(task.get('sources', [])))


def observe(g, command):
    """Read real local evidence through the ordinary world commands."""
    room = g.s['room']
    commands = {
        WORKSHOP: {'praat mira', 'praat mira over herstellingen', 'onderzoek de offerte', 'onderzoek offerte', 'bekijk de offerte', 'bekijk offerte'},
        HOUSING: {'praat noor', 'praat noor over het lek', 'onderzoek het aanvraagformulier', 'onderzoek aanvraagformulier', 'bekijk het aanvraagformulier', 'bekijk aanvraagformulier'},
        BRIDGE: {'onderzoek de brugrichtlijn', 'onderzoek brugrichtlijn', 'bekijk de brugrichtlijn', 'bekijk brugrichtlijn'},
    }
    if command not in commands.get(room, ()):
        return False
    if room == HOUSING and command.startswith('praat ') and state(g.s).get('complete'):
        print(CONTENT.text('observe_print_message', value=OUTCOMES[state(g.s)['plan']]))
        return True
    print(SOURCES[room])
    if KEY in g.s.get('acceptedQuests', []):
        sources = state(g.s).setdefault('sources', [])
        if room not in sources:
            sources.append(room)
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    loc = g.s['room']
    if task.get('complete'):
        print(OUTCOMES[task['plan']])
        return True
    if action in {'start', 'lees'}:
        print(CONTENT.text('perform_print_3'))
        print(CONTENT.text('perform_print_4'))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        for room, source in SOURCES.items():
            if room in task.get('sources', ()):
                print(CONTENT.text('perform_print_18_message', source=source))
        print(CONTENT.text('perform_print_7'))
        print(CONTENT.text('perform_print_8'))
        print(CONTENT.text('perform_print_9'))
        if task.get('plan'):
            print(CONTENT.text('perform_print_10'))
        return True
    if action.startswith('plan '):
        if loc != START:
            print(CONTENT.text('perform_print_11'))
            return True
        if set(task.get('sources', ())) != SOURCES.keys():
            print(CONTENT.text('perform_print_12'))
            return True
        match = re.fullmatch(
            CONTENT.text('perform_match'),
            action.rstrip(' .!?'),
        )
        task['attempts'] = task.get('attempts', 0) + 1
        kind, day, hour, route = match.groups() if match else ('', '', '', '')
        if kind == 'definitieve herstelling':
            kind = 'definitief'
        expected = PLANS.get(kind)
        actual = (day, hour.lstrip('0'), route)
        if expected != actual:
            print(CONTENT.text('perform_print_13'))
        else:
            if task.get('plan') != kind:
                task['confirmed'] = False
            task['plan'] = kind
            print(CONTENT.text('perform_print_14'))
        g.save()
        return True
    if action.startswith('bevestig '):
        if loc != HOUSING or not task.get('plan'):
            print(CONTENT.text('perform_print_15'))
            return True
        day, hour, _ = PLANS[task['plan']]
        match = re.fullmatch(
            r'bevestig (vandaag|morgen) (?:om )?(\d{1,2})(?:[.:]00)?(?: uur)?',
            action.rstrip(' .!?'),
        )
        if not match or (match[1], match[2].lstrip('0')) != (day, hour):
            print(CONTENT.text('perform_print_16'))
            return True
        task['confirmed'] = True
        g.save()
        print(spoken_line(CONTENT.text('perform_print_spoken_line', day=day, hour=hour)))
        return True
    if action == 'inleveren':
        if loc != START or not task.get('confirmed'):
            print(CONTENT.text('perform_print_17'))
            return True
        task['complete'] = True
        f = foundation.initialize(g.s)
        purse.receive(f, REWARD)
        f['learning_evidence'].append({
            'task': KEY, 'outcome': task['plan'], 'attempts': task['attempts'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', value=OUTCOMES[task['plan']], REWARD=REWARD))
        return True
    print(CONTENT.text('perform_print_2'))
    return True
