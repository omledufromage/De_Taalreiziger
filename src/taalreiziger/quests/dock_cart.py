"""Compare two cart offers and record a Dock Ward dispatch decision."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import Money, amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import normalize, strip_article
from taalreiziger.engine import answer_fields, foundation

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

PLANS = {
    'afhalen': (economy_amount('other', 'dock_cart.quote.afhalen', 'amount'), '12', CONTENT.text('plans_afhalen_3')),
    'bezorgen': (economy_amount('other', 'dock_cart.quote.bezorgen', 'amount'), '11.30', CONTENT.text('plans_bezorgen_3')),
}
# The puzzle's other two amounts (spec 03, section 7.3): the work order's ceiling and the rush quote above it. Read here
# so that the registry is their single source.
BUDGET = economy_amount('other', 'dock_cart.budget', 'amount')
RUSH_QUOTE = economy_amount('other', 'dock_cart.quote.haast', 'amount')
# Each accepted proposal names its plan with the first word, so the plan ID (stored in saves as 'draft' and 'issued')
# follows from the answer itself, not from its position in the content file. The stem is the part all spellings share
# (`bezorgen`, `bezorger`). An answer that names no plan is never accepted; tools/validate_content.py reports it.
PLAN_STEMS = {'afhalen': 'afhal', 'bezorgen': 'bezorg'}


def plan_of(answer):
    words = answer.split()
    return next((plan for plan, stem in PLAN_STEMS.items() if words and words[0].startswith(stem)), None)


# The amounts the texts and answers name as fields (spec 03, 3.6): `{price_afhalen}`, `{price_bezorgen}`, `{budget}` and
# `{price_haast}`, as the registry's typed values. The hours ("12", "11.30") stay typed.
PRICE_AFHALEN = economy_money('other', 'dock_cart.quote.afhalen', 'amount')
PRICE_BEZORGEN = economy_money('other', 'dock_cart.quote.bezorgen', 'amount')
BUDGET_MONEY = economy_money('other', 'dock_cart.budget', 'amount')
PRICE_HAAST = economy_money('other', 'dock_cart.quote.haast', 'amount')
# The remainders of the two affordable plans, derived (spec 03, 3.5): the budget minus the quote, in copper. TODO 7: they become
# the field {left} of plans_afhalen_3 / plans_bezorgen_3 once the writer's texts have it (TODO 33 reworks this quest).
LEFT = {plan: Money(BUDGET_MONEY.amount - price.amount, BUDGET_MONEY.coin) for plan, price in (('afhalen', PRICE_AFHALEN), ('bezorgen', PRICE_BEZORGEN))}
ANSWER_FIELDS = dict(price_afhalen=PRICE_AFHALEN, price_bezorgen=PRICE_BEZORGEN, budget=BUDGET_MONEY, price_haast=PRICE_HAAST)
TEXTS = {
    REQUEST: ('werkbrief', CONTENT.text('texts_2', budget=BUDGET_MONEY)),
    OFFERS: ('offertes', CONTENT.text('texts_2_2', price_afhalen=PRICE_AFHALEN, price_bezorgen=PRICE_BEZORGEN,
                                           price_haast=PRICE_HAAST)),
}
TEMPLATES = CONTENT.answers('main')
ANSWERS = {}
for _template in TEMPLATES:
    _plan = plan_of(normalize(_template))
    if _plan:
        for _answer in answer_fields.expand((_template,), **ANSWER_FIELDS):
            ANSWERS[_answer] = _plan
# What perform() looks up: the normalised spelling, so `afhalen 12 12.00` reads like the other spellings.
READABLE = {normalize(answer): plan for answer, plan in ANSWERS.items()}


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
        proposal = action.removeprefix('voorstel ')
        slip = answer_fields.find_slip(proposal, TEMPLATES, **ANSWER_FIELDS)
        if refusal := answer_fields.form_refusal(slip):
            print(refusal)   # a form slip, not a misreading: no attempt counted
            return True
        task['attempts'] = task.get('attempts', 0) + 1
        choice = READABLE.get(normalize(proposal))
        if choice:
            task['draft'] = choice
            print(CONTENT.text('perform_print_11_message', value=PLANS[choice][2]))
            print(CONTENT.text('perform_print_8'))
        else:
            print(CONTENT.text('perform_print_9'))
            if pointer := answer_fields.coin_pointer(slip):
                print(pointer)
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
