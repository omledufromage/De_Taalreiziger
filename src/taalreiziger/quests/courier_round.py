"""Waterdeep delivery instructions and a real receipt in the quest log."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import advancement
from taalreiziger.engine import foundation

KEY = 'work:waterdeep_courier'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_guild'
DESK = 'fd_wd_ext05'
LABELS = {
    'brief': (CONTENT.text('labels_brief_1'), CONTENT.text('labels_brief_2')),
    'folders': ('bak', CONTENT.text('labels_folders_2')),
}
POLICY = CONTENT.text('policy')
RESULTS = {'brief': CONTENT.text('results_brief'),
           'folders': CONTENT.text('results_folders')}
REWARD = CONTENT.quest_reward()


def state(s):
    return foundation.initialize(s).setdefault('courier_round', {})


def progress(s):
    task = state(s)
    if task.get('delivered'):
        return CONTENT.text('progress_return_2')
    if task.get('cargo'):
        return CONTENT.text('progress_return_3')
    return CONTENT.text('progress_return')


def observe(g, command):
    if g.s['room'] != DESK or command not in {'praat lotte over bezorgen', 'praat lotte over bezorging'}:
        return False
    task = state(g.s)
    if task.get('delivered'):
        print(RESULTS[task['cargo']])
    else:
        print(spoken_line(CONTENT.text('observe_print_spoken_line_2')+POLICY+CONTENT.text('observe_print_spoken_line')))
        if KEY in g.s.get('acceptedQuests', []) and not task.get('policy'):
            task['policy'] = True
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    loc = g.s['room']
    if task.get('complete'):
        print(CONTENT.text('perform_print_4'))
        return True
    if action in {'start', 'lees'}:
        if loc == START and 'bemiddelaar' in advancement.active_classes(g.s):
            print(CONTENT.text('perform_print_8'))
        print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        for name, (_, text) in LABELS.items():
            print(CONTENT.text('perform_print_2', name=name, text=text))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        return True
    if action.startswith('kies '):
        choice = action.split(' ', 1)[1]
        if loc != START or choice not in LABELS or task.get('delivered'):
            print(CONTENT.text('perform_print_9'))
            return True
        task['cargo'] = choice
        g.save()
        print(CONTENT.text('perform_print_7'))
        return True
    if action.startswith('bezorg '):
        if loc != DESK or not task.get('cargo') or not task.get('policy') or task.get('delivered'):
            print(CONTENT.text('perform_print_10'))
            return True
        task['attempts'] = task.get('attempts', 0) + 1
        method = action.split(' ', 1)[1].rstrip('.!?')
        if method == LABELS[task['cargo']][0]:
            task['delivered'] = True
            print(RESULTS[task['cargo']])
        else:
            print(CONTENT.text('perform_print_11'))
        g.save()
        return True
    if action == 'inleveren':
        if loc != START or not task.get('delivered'):
            print(CONTENT.text('perform_print_12'))
            return True
        task['complete'] = True
        foundation.finish_paid_quest(g.s, 'koerier', REWARD, {
            'task': KEY, 'attempts': task['attempts'], 'zending': task['cargo'],
            'result': CONTENT.feedback('perform_result'), 'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', REWARD=REWARD))
        return True
    print(CONTENT.text('perform_print_3'))
    return True
