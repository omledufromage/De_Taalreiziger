"""Personal horses on the established Waterdeep–Leilon riding route."""
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import normalize
from taalreiziger.engine.world_clock import clock_minutes
from taalreiziger.engine.shop_display import show_prices

BUY_PRICE = economy_amount('items', 'owned_mount.buy_price', 'price')
SALE_PRICE = economy_amount('items', 'owned_mount.sale_price', 'buyback')
FEED_PRICE = economy_amount('items', 'owned_mount.feed_price', 'price')
FEED_PRICE_MONEY = economy_money('items', 'owned_mount.feed_price', 'price')   # for the texts: a Money, so a form works
STABLE_FEE = economy_amount('other', 'owned_mount.stable_fee', 'amount')
REST_HOURS = 8
RECORD = 'owned_horse'
VOUCHER_QUEST = 'stable_care:change'


def has_feed_voucher(foundation):
    quest = foundation.get(VOUCHER_QUEST, {})
    return quest.get('complete', False) and not quest.get('feed_voucher_used')


def show_routes(game, stables, links):
    horse = game.s['foundation'].get(RECORD)
    if not horse:
        print(CONTENT.text('show_routes_print_6'))
        return
    current = game.s['room']
    if current != horse['stable']:
        print(CONTENT.text('show_routes_print_2', value=stables[horse['stable']]))
        return
    for target, (_, duration) in links.get(current, {}).items():
        destination = stables[target]
        print(CONTENT.text('show_routes_print_3', destination=destination, duration=duration, STABLE_FEE=STABLE_FEE))
        print(CONTENT.text('show_routes_print_4', destination=destination))
    print(CONTENT.text('show_routes_print', FEED_PRICE=FEED_PRICE_MONEY))
    if has_feed_voucher(game.s['foundation']):
        print(CONTENT.text('show_routes_print_7'))
    minutes = clock_minutes(game.s['worldClock'])
    if horse['rest_until'] > minutes:
        hours, rest = divmod(horse['rest_until'] - minutes, 60)
        print(CONTENT.text('show_routes_print_5', hours=hours, rest=rest))


def handle(game, command, stables, links, finish_journey):
    if command != 'paard' and not command.startswith('paard '):
        return False
    action = command.removeprefix('paard').strip()
    save = game.s
    loc = save['room']
    foundation = save['foundation']
    horse = foundation.get(RECORD)
    if action == 'routes':
        show_routes(game, stables, links)
        return True
    if action == '':
        if horse:
            site = stables[horse['stable']]
            fed = CONTENT.text('handle_fed') if horse['fed'] else CONTENT.text('handle_fed_2')
            print(CONTENT.text('handle_print_3', site=site, fed=fed))
        else:
            print(CONTENT.text('handle_print_13'))
        return True
    if action not in {'prijzen', 'koop', 'verkoop', 'voer'} and not action.startswith('reis '):
        print(CONTENT.text('handle_print_9'))
        return True
    if loc not in stables:
        print(CONTENT.text('handle_print_10'))
        return True
    if action == 'prijzen':
        feed_price, feed_note = (0, CONTENT.text('handle_2')) if has_feed_voucher(foundation) else (FEED_PRICE, CONTENT.text('handle_2_2'))
        show_prices(game.room['npc'], (
            (CONTENT.text('handle_1'), BUY_PRICE, ''),
            (CONTENT.text('handle_2_1'), SALE_PRICE, CONTENT.text('handle_2_3')),
            (CONTENT.text('prices_feed'), feed_price, feed_note),
            (CONTENT.text('prices_stable_fee'), STABLE_FEE, CONTENT.text('handle_4_3')),
        ))
        print(CONTENT.text('handle_print', REST_HOURS=REST_HOURS))
        print(CONTENT.text('handle_print_11'))
        return True
    if action == 'koop':
        if horse:
            print(CONTENT.text('handle_print_14'))
        elif purse.purse_value(foundation) < BUY_PRICE:
            print(CONTENT.text('handle_print_4', BUY_PRICE=BUY_PRICE))
        else:
            paid = purse.pay(foundation, BUY_PRICE)
            foundation[RECORD] = {'stable': loc, 'fed': False, 'rest_until': 0}
            game.save()
            print(CONTENT.text('handle_print_5', BUY_PRICE=BUY_PRICE, value=stables[loc]))
            money_format.announce_change(paid)
        return True
    if not horse or horse['stable'] != loc:
        show_routes(game, stables, links)
        return True
    if action == 'verkoop':
        del foundation[RECORD]
        purse.receive(foundation, SALE_PRICE)
        game.save()
        print(CONTENT.text('handle_print_2', SALE_PRICE=SALE_PRICE))
        return True
    if action == 'voer':
        if horse['fed']:
            print(CONTENT.text('handle_print_15'))
        elif has_feed_voucher(foundation):
            horse['fed'] = True
            foundation[VOUCHER_QUEST]['feed_voucher_used'] = True
            game.save()
            print(CONTENT.text('handle_print_17'))
        elif purse.purse_value(foundation) < FEED_PRICE:
            print(CONTENT.text('handle_print_7', FEED_PRICE=FEED_PRICE_MONEY))
        else:
            horse['fed'] = True
            paid = purse.pay(foundation, FEED_PRICE)
            game.save()
            print(CONTENT.text('handle_print_8', FEED_PRICE=FEED_PRICE_MONEY))
            money_format.announce_change(paid)
        return True
    destination = action.removeprefix('reis ')
    target = next((room for room in links.get(loc, {})
                   if normalize(stables[room]) == normalize(destination)), None)
    if target is None:
        print(CONTENT.text('handle_print_12'))
        return True
    _, duration = links[loc][target]
    time = clock_minutes(save['worldClock'])
    if horse['rest_until'] > time:
        show_routes(game, stables, links)
    elif not horse['fed']:
        print(CONTENT.text('handle_print_16'))
    elif purse.purse_value(foundation) < STABLE_FEE:
        print(CONTENT.text('handle_print_6', STABLE_FEE=STABLE_FEE))
    else:
        change = money_format.change_line(*purse.pay(foundation, STABLE_FEE))
        horse.update(stable=target, fed=False, rest_until=time + (duration + REST_HOURS) * 60)
        finish_journey(game, {'from': loc, 'to': target, 'kind': 'eigenpaard', 'medium': 'riding',
                              'price': STABLE_FEE, 'hours': duration}, duration * 60, change)
    return True
