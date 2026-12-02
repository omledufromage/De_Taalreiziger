"""A Silverymoon editorial task about attributing a historical claim."""
from taalreiziger.engine import purse

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'archive:silverymoon'
LEVEL = CONTENT.level
TITLE = CONTENT.title
START = 'fd_sm_r12'
WORKSHOP = 'fd_sm_r13'
POSTER = 'fd_sm_r15'
SOURCES = {
    WORKSHOP: ('plan', CONTENT.text('sources_2'),
               CONTENT.text('sources_3')),
    POSTER: ('verslag', CONTENT.text('sources_2_2'),
             CONTENT.text('sources_3_2')),
}
EDITIONS = {
    'kaart': ('verslag', 'juli',
              CONTENT.text('editions_kaart_3')),
    'catalogus': ('plan', 'juni',
                  CONTENT.text('editions_catalogus_3')),
}
REWARD = CONTENT.quest_reward()   # the value in copper
REWARD_MONEY = CONTENT.quest_reward_money()   # the same reward in its registry coin


def state(s):
    return foundation.initialize(s).setdefault('silverymoon_archive', {})


def progress(s):
    task = state(s)
    if task.get('edition'):
        return CONTENT.text('progress_return_2')
    return CONTENT.text('progress_return', value=len(task.get('sources', [])))


def observe(g, command):
    location = g.s['room']
    if location == START and command in {'onderzoek de samenvattingskaart', 'bekijk de samenvattingskaart',
                                          'onderzoek samenvattingskaart', 'bekijk samenvattingskaart'}:
        edition = state(g.s).get('published')
        if edition:
            print(EDITIONS[edition][2])
        else:
            print(CONTENT.text('observe_print'))
        return True
    source = SOURCES.get(location)
    if not source:
        return False
    key, label, text = source
    names = {label, label.split(' ', 1)[1]}
    verb, _, target = command.partition(' ')
    if verb not in {'onderzoek', 'bekijk'} or target not in names:
        return False
    print(text)
    if KEY in g.s.get('acceptedQuests', []):
        read = state(g.s).setdefault('sources', [])
        if key not in read:
            read.append(key)
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    local = g.s['room'] == START
    if task.get('complete'):
        print(CONTENT.text('perform_print_3'))
        return True
    if action in {'start', 'lees'}:
        print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        print(CONTENT.text('perform_print_4'))
        for key, _, text in SOURCES.values():
            if key in task.get('sources', []):
                print(CONTENT.text('perform_print_14_message', text=text))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        print(CONTENT.text('perform_print_7'))
        return True
    if not local:
        print(CONTENT.text('perform_print_8'))
        return True
    if action.startswith('redigeer '):
        if set(task.get('sources', [])) != {'plan', 'verslag'}:
            print(CONTENT.text('perform_print_9'))
            return True
        words = action.rstrip('.!?').split()
        if len(words) != 4 or words[1] not in EDITIONS:
            print(CONTENT.text('perform_print_10'))
            return True
        _, edition, source, month = words
        expected_source, expected_month, preview = EDITIONS[edition]
        task['attempts'] = task.get('attempts', 0) + 1
        if (source, month) == (expected_source, expected_month):
            task['edition'] = edition
            print(CONTENT.text('perform_print_13_message', preview=preview))
        else:
            print(CONTENT.text('perform_print_11'))
        g.save()
        return True
    if action == 'inleveren':
        if not task.get('edition'):
            print(CONTENT.text('perform_print_12'))
            return True
        task['published'] = task['edition']
        task['complete'] = True
        f = foundation.initialize(g.s)
        purse.receive(f, REWARD_MONEY)
        f['learning_evidence'].append({
            'task': KEY, 'edition': task['published'], 'attempts': task['attempts'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', REWARD=REWARD_MONEY))
        return True
    print(CONTENT.text('perform_print_2'))
    return True
