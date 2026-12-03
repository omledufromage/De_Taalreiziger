"""Personal horses on the established Waterdeep–Leilon riding route."""
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format
from taalreiziger.engine import echo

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
BUY_PRICE_MONEY = economy_money('items', 'owned_mount.buy_price', 'price')
SALE_PRICE_MONEY = economy_money('items', 'owned_mount.sale_price', 'buyback')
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


def act(game, action, price=None, *, paid=None, event=None, free=False):
    """The echo of a stable action (`koop`, `verkoop`, `voer`), after the state change and the save: the horse is the item, the
    stable resident the person. The money tail is the action table's (price line unless `{price}` is in the echo, the change
    line when change was given, the money left); `free` (a feed voucher) prints no price line and no balance. True when the echo
    printed, False when the caller prints the old line (and the change line)."""
    person = echo.seller(game)
    foundation = game.s['foundation']
    fields = {}
    if not free:
        fields = {'change_text': money_format.change_line(*paid) if paid else '',
                  'price': money_format.money(price.amount, price.coin),      # the typed value of the money module (a form works)
                  # purse.purse_of(foundation) is the player's coins as stored in the save (f['purse']); not the same as
                  # money.purse_of(counts), which builds a purse value from a coin count.
                  'left': money_format.purse.of(purse.purse_of(foundation)),
                  'left_empty': purse.purse_value(foundation) == 0}
    return echo.act(game, action, item=echo.horse_record(), person=person, event=event,
                    known=echo.known(game, person), status=False if free else None, **fields)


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
            remainder = CONTENT.text('handle_print_5_echo', value=stables[loc])
            if act(game, 'koop', BUY_PRICE_MONEY, paid=paid, event='verkoopt'):
                print(remainder)       # where the horse stands, after the echo and the money lines
            else:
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
        if not act(game, 'verkoop', SALE_PRICE_MONEY, event='koopt_in'):
            print(CONTENT.text('handle_print_2', SALE_PRICE=SALE_PRICE))
        return True
    if action == 'voer':
        if horse['fed']:
            print(CONTENT.text('handle_print_15'))
        elif has_feed_voucher(foundation):
            horse['fed'] = True
            foundation[VOUCHER_QUEST]['feed_voucher_used'] = True
            game.save()
            remainder = CONTENT.text('handle_print_17_echo')
            if act(game, 'voer', free=True):
                print(remainder)
            else:
                print(CONTENT.text('handle_print_17'))
        elif purse.purse_value(foundation) < FEED_PRICE:
            print(CONTENT.text('handle_print_7', FEED_PRICE=FEED_PRICE_MONEY))
        else:
            horse['fed'] = True
            paid = purse.pay(foundation, FEED_PRICE)
            game.save()
            if not act(game, 'voer', FEED_PRICE_MONEY, paid=paid):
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
