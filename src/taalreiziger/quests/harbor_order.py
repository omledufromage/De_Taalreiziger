"""Apply a harbor customer's conditions to a genuine market transaction."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

import re

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import foundation

KEY = 'trade:baldurs_gate'
LEVEL = CONTENT.level
TITLE = CONTENT.title
START = 'fd_bg_r13'
QUAY = 'fd_bg_r09'
NOTICE = (CONTENT.text('notice'))
ORDERS = {
    'balie': (CONTENT.text('orders_balie_1'), 2, CONTENT.text('orders_balie_3')),
    'buitenkade': ('zeildoek', 1, CONTENT.text('orders_buitenkade_3')),
}
FEE = economy_amount('other', 'harbor_order.fee', 'amount')
COUNTS = {'een': 1, 'één': 1, '1': 1, 'twee': 2, '2': 2}   # what the count group of `perform_match` may hold


def state(s):
    return foundation.initialize(s).setdefault('harbor_order', {})


def terms(choice):
    item, quantity, _ = ORDERS[choice]
    return item, quantity, quantity * foundation.HARBOR_GOODS[item]['price']


def read_order(action):
    """(choice, item, quantity, total) of a `bestel ...` action, or None. Never raises: an edited `perform_match` that
    does not compile, has another number of groups or names a choice or count the code does not know reads as no match."""
    try:
        match = re.fullmatch(CONTENT.text('perform_match'), action.rstrip('.!?'))
    except re.error:
        return None
    groups = match.groups() if match else ()
    if len(groups) != 4:
        return None
    choice, count, item, total = groups
    quantity = COUNTS.get(count)
    if choice not in ORDERS or quantity is None or item is None or not (total or '').isascii() or not (total or '').isdigit():
        return None
    return choice, (item.removesuffix('en') if item == 'katoenen doeken' else item), quantity, int(total)


def progress(s):
    task = state(s)
    return CONTENT.text('progress_return') if task.get('order') else CONTENT.text('progress_return_2')


def observe(g, command):
    room = g.s['room']
    verb, _, target = command.partition(' ')
    target = target.removeprefix('de ').removeprefix('het ')
    if room == foundation.HARBOR_MARKET and (
        command in {'prijzen', 'winkel'} or (verb in {'bekijk', 'onderzoek'} and target == 'prijslijst')
    ):
        if KEY in g.s.get('acceptedQuests', []) and not state(g.s).get('prices'):
            state(g.s)['prices'] = True
            g.save()
        return foundation.run(g, 'prijzen')
    if room != QUAY:
        return False
    speaking = verb in {'praat', 'spreek'} and target in {
        'liv', 'kadebediende liv', 'liv over bestelling', 'liv over de bestelling',
    }
    if not speaking and not (verb in {'bekijk', 'onderzoek'} and target == 'bestelbriefje'):
        return False
    task = state(g.s)
    if speaking and task.get('complete'):
        print(ORDERS[task['order']][2])
    else:
        print(NOTICE)
        if KEY in g.s.get('acceptedQuests', []) and not task.get('notice'):
            task['notice'] = True
            g.save()
    return True


def perform(g, action):
    task = state(g.s)
    if task.get('complete'):
        print(CONTENT.text('perform_print_4'))
        return True
    if action in {'start', 'lees'}:
        print(spoken_line(CONTENT.text('perform_print_spoken_line')))
        print(CONTENT.text('perform_print_5'))
        print(CONTENT.text('perform_print_6'))
        print(CONTENT.text('perform_print', FEE=FEE))
        return True
    if action.startswith('bestel '):
        if g.s['room'] != START:
            print(CONTENT.text('perform_print_8'))
            return True
        if not task.get('prices') or not task.get('notice'):
            print(CONTENT.text('perform_print_9'))
            return True
        order = read_order(action)
        task['attempts'] = task.get('attempts', 0) + 1
        if order:
            choice, *proposed = order
            if tuple(proposed) == terms(choice):
                task['order'] = choice
                g.save()
                print(CONTENT.text('perform_print_12'))
                return True
        g.save()
        print(CONTENT.text('perform_print_7'))
        return True
    if action == 'inleveren':
        if g.s['room'] != QUAY or not task.get('order'):
            print(CONTENT.text('perform_print_10'))
            return True
        item, quantity, total = terms(task['order'])
        f = foundation.initialize(g.s)
        if f['goods'].get(item, 0) < quantity:
            print(CONTENT.text('perform_print_11'))
            return True
        f['goods'][item] -= quantity
        task['complete'] = True
        foundation.finish_paid_quest(g.s, 'handelaar', total + FEE, {
            'task': KEY, 'order': task['order'], 'attempts': task['attempts'],
            'result': CONTENT.feedback('perform_result'),
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(ORDERS[task['order']][2])
        print(CONTENT.text('perform_print_2', value=total + FEE))
        return True
    print(CONTENT.text('perform_print_3'))
    return True
