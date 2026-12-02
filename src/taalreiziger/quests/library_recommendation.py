"""Recommend a story using plot information and a reader’s preferences."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine import foundation

KEY = 'library:reading_advice'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_library'
GALLERY = 'fd_wd_fiction_gallery'
REWARD = CONTENT.quest_reward()
BRIEF = (
    CONTENT.text('brief')
)
SUMMARIES = (
    CONTENT.text('summaries')
)
MODEL = (
    CONTENT.text('model')
)
ANSWERS = CONTENT.answers('main')
SOURCES = frozenset({'brief', 'summaries'})


def state(s):
    return foundation.initialize(s).setdefault('library_recommendation', {})


def progress(s):
    task = state(s)
    return CONTENT.text('progress_return') if task.get('draft') else CONTENT.text('progress_return_2')


def observe(g, command):
    room = g.s['room']
    if room == START and command == 'praat noor over leeskring':
        key, message = 'brief', BRIEF
    elif room == GALLERY and command in {'onderzoek leesfragmenten', 'onderzoek de leesfragmenten'}:
        key, message = 'summaries', SUMMARIES
    elif room == START and command in {'onderzoek leesadvies', 'onderzoek het leesadvies'}:
        print(MODEL if state(g.s).get('complete') else CONTENT.text('observe_print'))
        return True
    else:
        return False
    print(message)
    task = state(g.s)
    if KEY in g.s.get('acceptedQuests', []) and key not in task:
        task[key] = True
        g.save()
    return True


def perform(g, action):
    task = state(g.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_2'))
    elif action in {'start', 'lees'}:
        print(CONTENT.text('perform_print_3'))
        print(CONTENT.text('perform_print_4'))
    elif g.s['room'] != START:
        print(CONTENT.text('perform_print_5'))
    elif action.startswith('raad '):
        if not SOURCES.issubset(task):
            print(CONTENT.text('perform_print_6'))
        else:
            task['attempts'] = task.get('attempts', 0) + 1
            answer = ' '.join(action[5:].rstrip('.!?').split())
            if answer in ANSWERS:
                task['draft'] = True
                print(CONTENT.text('perform_print_8'))
                print(CONTENT.text('perform_print_12_message', MODEL=MODEL))
            else:
                print(CONTENT.text('perform_print_9'))
            g.save()
    elif action == 'inleveren':
        if not task.get('draft'):
            print(CONTENT.text('perform_print_10'))
        else:
            task['complete'] = True
            foundation.finish_paid_quest(g.s, 'geleerde', REWARD, {
                'task': KEY, 'attempts': task['attempts'],
                'result': CONTENT.feedback('perform_result'),
                'assessment_limits': CONTENT.text('perform_assessment_limits'),
            })
            g.save()
            print(CONTENT.text('perform_print', REWARD=REWARD))
    else:
        print(CONTENT.text('perform_print_7'))
    return True
