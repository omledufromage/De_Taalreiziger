"""Waterdeep neighbourhood lost property, with public or private notification."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine import foundation
from taalreiziger.records.economy import amount as economy_amount, money as economy_money
from taalreiziger.language.answer_quality import strip_article

KEY = 'dock_neighbourhood:scarf'
REWARD = economy_amount('quests', 'dock_neighbourhood:scarf', 'reward')
REWARD_MONEY = economy_money('quests', 'dock_neighbourhood:scarf', 'reward')
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_dock_lost_property'
CUPBOARD = 'fd_wd_dock_cupboard'
LANDING = 'fd_wd_dock_landing'
BOARD = 'fd_wd_dock_noticeboard'

SOURCES = {
    CUPBOARD: ('beschrijving', CONTENT.text('sources_2')),
    LANDING: ('afhaalkaart', CONTENT.text('sources_2_2')),
    BOARD: ('huisregel', CONTENT.text('sources_2_3')),
}

NOTICES = {
    'openbaar': CONTENT.text('notices_openbaar'),
    'gesloten': CONTENT.text('notices_gesloten'),
}
# Notice ID kept in code (stored in saves as 'draft' and 'published') -> accepted answers.
ANSWERS = {'openbaar': CONTENT.answers('answers_openbaar'), 'gesloten': CONTENT.answers('answers_gesloten')}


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
    item = strip_article(target)
    if verb not in {'bekijk', 'onderzoek'}:
        return False
    if (room, item) == (START, 'ontvangstboek'):
        if state(game.s).get('complete'):
            print(CONTENT.text('observe_print'))
        else:
            print(CONTENT.text('observe_print_2'))
        return True
    if (room, item) == (BOARD, 'buurtbord'):
        published = state(game.s).get('published')
        print(NOTICES['openbaar'] if published == 'openbaar' else CONTENT.text('observe_print_3'))
        return True
    if (room, item) == (LANDING, 'brievenvak'):
        published = state(game.s).get('published')
        print(CONTENT.text('observe_print_4') if published == 'gesloten'
              else CONTENT.text('observe_print_5'))
        return True
    evidence = SOURCES.get(room)
    if evidence is None or item != evidence[0]:
        return False
    print(evidence[1])
    if KEY in game.s.get('acceptedQuests', []):
        seen = state(game.s).setdefault('seen', [])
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
        print(CONTENT.text('perform_print_5'))
        return True
    if game.s['room'] != START:
        print(CONTENT.text('perform_print_6'))
        return True

    verb, _, answer = action.rstrip('.!?').partition(' ')
    if verb == 'herken':
        if set(task.get('seen', ())) != set(SOURCES):
            print(CONTENT.text('perform_print_7'))
            return True
        task['attempts'] = task.get('attempts', 0) + 1
        if answer in {'donkerblauw gele steek', 'donkerblauw een gele steek', 'donkerblauw met een gele steek'}:
            task['matched'] = True
            print(CONTENT.text('perform_print_8'))
        else:
            print(CONTENT.text('perform_print_9'))
        game.save()
    elif verb == 'kies':
        if not task.get('matched'):
            print(CONTENT.text('perform_print_10'))
            return True
        task['attempts'] += 1
        choice = next((name for name, variants in ANSWERS.items() if answer in variants), None)
        if choice is None:
            print(CONTENT.text('perform_print_11'))
        else:
            task['draft'] = choice
            print(CONTENT.text('perform_print_15_message', value=NOTICES[choice]))
            print(CONTENT.text('perform_print_12'))
        game.save()
    elif action == 'inleveren':
        choice = task.get('draft')
        if not choice:
            print(CONTENT.text('perform_print_16'))
            return True
        task.update(published=choice, complete=True)
        foundation.finish_paid_quest(game.s, 'koerier', REWARD, {
            'task': KEY, 'attempts': task['attempts'], 'uitkomst': choice,
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        game.save()
        print(CONTENT.text('perform_print_17') if choice == 'openbaar'
              else CONTENT.text('perform_print_18'))
        print(CONTENT.text('perform_print_13', REWARD=REWARD_MONEY))
    else:
        print(CONTENT.text('perform_print_14'))
    return True
