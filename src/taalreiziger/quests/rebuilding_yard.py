"""Prioritize a local repair using a notice, a request and a shared inventory."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine import foundation
from taalreiziger.records.economy import amount as economy_amount, money as economy_money
from taalreiziger.language.answer_quality import strip_article

KEY = 'rebuilding_yard:priorities'
REWARD = economy_amount('quests', 'rebuilding_yard:priorities', 'reward')
REWARD_MONEY = economy_money('quests', 'rebuilding_yard:priorities', 'reward')
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_nw_works_office'
STORE = 'fd_nw_board_store'
REQUESTS = 'fd_nw_residents_desk'
SCHEDULE = 'fd_nw_works_terrace'

SOURCES = {
    STORE: ('voorraadkaart', CONTENT.text('sources_2')),
    REQUESTS: ('bewonersbrief', CONTENT.text('sources_2_2')),
    SCHEDULE: ('werkrooster', CONTENT.text('sources_2_3')),
}

PLANS = {
    'trap': (3, 'toegang', CONTENT.text('plans_trap_3')),
    'luik': (2, 'voorraad', CONTENT.text('plans_luik_3')),
}
# Plan ID kept in code (stored in saves as 'draft' and 'committed') -> accepted answers.
ANSWERS = {'trap': CONTENT.answers('answers_trap'), 'luik': CONTENT.answers('answers_luik')}


def state(save):
    return foundation.initialize(save).setdefault(KEY, {})


def progress(save):
    task = state(save)
    if task.get('draft'):
        return CONTENT.text('progress_return_2')
    return CONTENT.text('progress_return', value=len(task.get('seen', [])))


def observe(game, command):
    room = game.s['room']
    verb, _, target = command.partition(' ')
    if verb not in {'onderzoek', 'bekijk'}:
        return False
    fixture = strip_article(target)
    if room == START and fixture == 'werkbon':
        choice = state(game.s).get('committed')
        print(PLANS[choice][2] if choice else CONTENT.text('observe_print_2'))
        return True

    source = SOURCES.get(room)
    if source is None or source[0] != fixture:
        return False
    print(source[1])
    task = state(game.s)
    if room == STORE and task.get('committed'):
        free = 3 - PLANS[task['committed']][0]
        print(CONTENT.text('observe_print', free=free))
    if KEY in game.s.get('acceptedQuests', []):
        seen = task.setdefault('seen', [])
        if room not in seen:
            seen.append(room)
            game.save()
    return True


def perform(game, action):
    task = state(game.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print'))
        return True
    if action in {'start', 'lees'}:
        print(CONTENT.text('perform_print_2'))
        print(CONTENT.text('perform_print_3'))
        print(CONTENT.text('perform_print_4'))
        return True
    if game.s['room'] != START:
        print(CONTENT.text('perform_print_5'))
        return True

    if action.startswith('kies '):
        if set(task.get('seen', ())) != set(SOURCES):
            print(CONTENT.text('perform_print_6'))
            return True
        answer = action.removeprefix('kies ').rstrip('.!?')
        task['attempts'] = task.get('attempts', 0) + 1
        choice = next((name for name, variants in ANSWERS.items() if answer in variants), None)
        if choice is None:
            print(CONTENT.text('perform_print_7'))
        else:
            task['draft'] = choice
            print(CONTENT.text('perform_print_11_message', value=PLANS[choice][2]))
            print(CONTENT.text('perform_print_8'))
        game.save()
    elif action == 'inleveren':
        choice = task.get('draft')
        if not choice:
            print(CONTENT.text('perform_print_12'))
            return True
        boards, reason, result = PLANS[choice]
        task.update(committed=choice, complete=True)
        foundation.finish_paid_quest(game.s, 'geleerde', REWARD, {
            'task': KEY, 'attempts': task['attempts'], 'uitkomst': choice,
            'planken': boards, 'reden': reason,
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        game.save()
        print(CONTENT.text('perform_print_13_message', result=result))
        print(CONTENT.text('perform_print_9', REWARD=REWARD_MONEY))
    else:
        print(CONTENT.text('perform_print_10'))
    return True
