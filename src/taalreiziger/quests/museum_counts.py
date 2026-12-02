"""Research Atelier task about drawing a supported conclusion from a tally."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine import advancement
from taalreiziger.engine import foundation

KEY = 'research:waterdeep_counts'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_study'
GALLERY = 'fd_wd_memorial_gallery'
FIGURE = CONTENT.text('figure')
METHOD = (CONTENT.text('method'))
CHOICES = {
    'bezoeken': ('20', CONTENT.text('choices_bezoeken_2')),
    'personen': ('onbekend', CONTENT.text('choices_personen_2')),
}
REWARD = CONTENT.quest_reward()


def state(s):
    return foundation.initialize(s).setdefault('museum_counts', {})


def progress(s):
    return CONTENT.text('progress_return') if state(s).get('draft') else CONTENT.text('progress_return_2')


def observe(g, command):
    loc = g.s['room']
    if loc == START and command in {'onderzoek grafiek', 'onderzoek de grafiek', 'bekijk grafiek', 'bekijk de grafiek'}:
        key, text = 'figure', FIGURE
        published = state(g.s).get('published')
        if published:
            text += '\nBijschrift: ' + CHOICES[published][1]
    elif loc == GALLERY and command == 'praat ivo over telling':
        key, text = 'method', METHOD
    else:
        return False
    print(text)
    if KEY in g.s.get('acceptedQuests', []) and not state(g.s).get(key):
        state(g.s)[key] = True
        g.save()
    return True


def perform(g, action):
    task = state(g.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_3'))
        return True
    if action in {'start', 'lees'}:
        if g.s['room'] == START and 'onderzoeker' in advancement.active_classes(g.s):
            print(CONTENT.text('perform_print_8'))
        print(CONTENT.text('perform_print_4'))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        return True
    if g.s['room'] != START:
        print(CONTENT.text('perform_print_7'))
        return True
    if action.startswith('duid '):
        if not (task.get('figure') and task.get('method')):
            print(CONTENT.text('perform_print_9'))
            return True
        words = action.rstrip('.!?').split()
        task['attempts'] = task.get('attempts', 0) + 1
        if len(words) == 3 and words[1] in CHOICES and (
            words[2] == CHOICES[words[1]][0] or (words[1:] == ['bezoeken', 'twintig'])
        ):
            task['draft'] = words[1]
            print(CONTENT.text('perform_print_12_message', value=CHOICES[task['draft']][1]))
        else:
            print(CONTENT.text('perform_print_10'))
        g.save()
        return True
    if action == 'inleveren':
        if not task.get('draft'):
            print(CONTENT.text('perform_print_11'))
            return True
        task['published'] = task['draft']
        task['complete'] = True
        foundation.finish_paid_quest(g.s, 'geleerde', REWARD, {
            'task': KEY, 'attempts': task['attempts'], 'bijschrift': task['published'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', REWARD=REWARD))
        return True
    print(CONTENT.text('perform_print_2'))
    return True
