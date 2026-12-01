"""Compare two cart offers and record a Dock Ward dispatch decision."""

from game.content import load_content
from game.data.economy import amount as economy_amount

CONTENT = load_content(__name__)

from game.language.answer_quality import normalize, strip_article
from game.engine import foundation

CITY = CONTENT.text('city')
KEY = 'dock_cart:dispatch'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_cart_desk'
REQUEST = 'fd_wd_cart_foreman'
OFFERS = 'fd_wd_cart_offers'
STOCK = 'fd_wd_cart_queue'
ALLEY = 'fd_wd_cart_alley'
RETURN = 'fd_wd_cart_return'
REWARD = CONTENT.quest_reward()

TEXTS = {
    REQUEST: ('werkbrief', CONTENT.text('texts_2')),
    OFFERS: ('offertes', CONTENT.text('texts_2_2')),
}

PLANS = {
    'afhalen': (economy_amount('other', 'dock_cart.quote.afhalen', 'amount'), '12', CONTENT.text('plans_afhalen_3')),
    'bezorgen': (economy_amount('other', 'dock_cart.quote.bezorgen', 'amount'), '11.30', CONTENT.text('plans_bezorgen_3')),
}
# Accepted proposals in content order -> plan ID kept in code (stored in saves as 'draft' and 'issued').
ANSWERS = dict(zip(CONTENT.answers('main'), ('afhalen',) * 4 + ('bezorgen',) * 5, strict=True))


def state(save):
    return foundation.initialize(save).setdefault(KEY, {})


def progress(save):
    task = state(save)
    return CONTENT.text('progress_return_2') if task.get('draft') else CONTENT.text('progress_return', value=len(task.get('read', [])))


def observe(game, command):
    verb, _, target = command.partition(' ')
    if verb not in {'onderzoek', 'bekijk'}:
        return False
    room = game.s['room']
    term = strip_article(target)
    if room == START and term == 'verhuurbon':
        selected = state(game.s).get('issued')
        print(PLANS[selected][2] if selected else CONTENT.text('observe_print'))
        return True
    text = TEXTS.get(room)
    if not text or term != text[0]:
        return False
    print(text[1])
    if KEY in game.s.get('acceptedQuests', []):
        seen = state(game.s).setdefault('read', [])
        if room not in seen:
            seen.append(room)
            game.save()
    return True


def perform(game, action):
    task = state(game.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_2'))
    elif action in {'start', 'lees'}:
        print(CONTENT.text('perform_print_3'))
        print(CONTENT.text('perform_print_4'))
        print(CONTENT.text('perform_print_5'))
    elif game.s['room'] != START:
        print(CONTENT.text('perform_print_6'))
    elif action.startswith('voorstel '):
        if set(task.get('read', [])) != set(TEXTS):
            print(CONTENT.text('perform_print_7'))
            return True
        task['attempts'] = task.get('attempts', 0) + 1
        choice = ANSWERS.get(normalize(action.removeprefix('voorstel ')))
        if choice:
            task['draft'] = choice
            print(CONTENT.text('perform_print_11_message', value=PLANS[choice][2]))
            print(CONTENT.text('perform_print_8'))
        else:
            print(CONTENT.text('perform_print_9'))
        game.save()
    elif action == 'inleveren':
        choice = task.get('draft')
        if not choice:
            print(CONTENT.text('perform_print_12'))
            return True
        task.update(issued=choice, complete=True)
        amount, hour = PLANS[choice][:2]
        foundation.finish_paid_quest(game.s, 'handelaar', REWARD, {
            'task': KEY, 'attempts': task['attempts'], 'uitkomst': choice,
            'price': amount, 'hour': hour, 'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        game.save()
        print(PLANS[choice][2])
        print(CONTENT.text('perform_print', REWARD=REWARD))
    else:
        print(CONTENT.text('perform_print_10'))
    return True
