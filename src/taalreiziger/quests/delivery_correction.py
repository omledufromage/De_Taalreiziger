"""Correct a report by distinguishing observation from hearsay and matching records."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'civic:delivery_correction'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_watch_desk'
OFFICE = 'fd_wd_receiving_office'
REWARD = CONTENT.quest_reward()   # the value in copper
REWARD_MONEY = CONTENT.quest_reward_money()   # the same reward in its registry coin

REPORT = (
    CONTENT.text('report')
)
ACCOUNT = (
    CONTENT.text('account')
)
REGISTER = (
    CONTENT.text('register')
)
RULING = (
    CONTENT.text('ruling')
)
EVIDENCE_WORDS = {'handkar', CONTENT.text('evidence_words_2'), CONTENT.text('evidence_words_3')}
CONCLUSIONS = {CONTENT.text('conclusions_1'), CONTENT.text('conclusions_2')}
READ_VERBS = {'onderzoek', 'bekijk'}


def state(s):
    return foundation.initialize(s).setdefault('delivery_correction', {})


def progress(s):
    task = state(s)
    if task.get('proposal'):
        return CONTENT.text('progress_return_2')
    if task.get('witness_checked'):
        return CONTENT.text('progress_return_3')
    return CONTENT.text('progress_return')


def observe(g, command):
    room = g.s['room']
    verb, _, target = command.partition(' ')
    target = target.removeprefix('de ').removeprefix('het ')
    if room == START and verb in READ_VERBS and target == 'meldingsblad':
        key, text = 'report', REPORT
        if state(g.s).get('complete'):
            text = CONTENT.text('observe_text') + RULING
    elif room == OFFICE and command in {'praat roel over melding', 'praat roel over de melding'}:
        key, text = 'account', ACCOUNT
        if state(g.s).get('complete'):
            text = CONTENT.text('observe_text_2')
    elif room == OFFICE and verb in READ_VERBS and target == 'ontvangstregister':
        key, text = 'register', REGISTER
    else:
        return False

    print(text)
    if KEY in g.s.get('acceptedQuests', []):
        task = state(g.s)
        if key and key not in task and not task.get('complete'):
            task[key] = True
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_2'))
        return True
    if action in {'start', 'lees'}:
        print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        print(CONTENT.text('perform_print_3'))
        print(CONTENT.text('perform_print_4'))
        return True
    if g.s['room'] != START:
        print(CONTENT.text('perform_print_5'))
        return True

    verb, _, response = action.rstrip('.!?').partition(' ')
    if verb == 'vraag':
        if not task.get('report') or not task.get('account'):
            print(CONTENT.text('perform_print_6'))
            return True
        task['witness_attempts'] = task.get('witness_attempts', 0) + 1
        if response in EVIDENCE_WORDS:
            task['witness_checked'] = True
            print(CONTENT.text('perform_print_7'))
        else:
            print(CONTENT.text('perform_print_8'))
        g.save()
    elif verb == 'besluit':
        if not task.get('witness_checked') or not task.get('register'):
            print(CONTENT.text('perform_print_9'))
            return True
        task['conclusion_attempts'] = task.get('conclusion_attempts', 0) + 1
        if response in CONCLUSIONS:
            task['proposal'] = True
            print(CONTENT.text('perform_print_13_message', RULING=RULING))
            print(CONTENT.text('perform_print_10'))
        else:
            print(CONTENT.text('perform_print_11'))
        g.save()
    elif action == 'inleveren':
        if not task.get('proposal'):
            print(CONTENT.text('perform_print_14'))
            return True
        task['complete'] = True
        foundation.finish_paid_quest(g.s, 'geleerde', REWARD_MONEY, {
            'task': KEY, 'attempts': task['witness_attempts'] + task['conclusion_attempts'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', REWARD=REWARD_MONEY))
    else:
        print(CONTENT.text('perform_print_12'))
    return True
