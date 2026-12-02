"""Account for earned long-arc benefits without creating new payout claims."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.records import objects
from taalreiziger.engine.world_clock import clock_minutes

CLERKS_SEAL = 'witness:resolution'
TRAVEL_PACK = 'housing:finish'
CARAVAN_PASS = 'routebook:publish'
SHOP_CARD = 'exhibition_loan:handover'
MOUNTAIN_BOOTS = 'felbarr_memory:inscription'

EXTENSION_HOURS = 24
PACK_CAPACITY = objects.item('travel_backpack')['capacity']
BAG_CAPACITY = objects.item('rugzak')['capacity']
CARAVAN_DISCOUNT = economy_amount('other', 'reward_perks.caravan_discount', 'amount')
SHOP_DISCOUNT = economy_amount('other', 'reward_perks.shop_discount', 'amount')
MOUNTAIN_DISCOUNT = 40
# The example in the shop-card text: bread, at the registry price and at the card price.
BREAD_PRICE = economy_amount('items', 'brood', 'price')
BREAD_BUYBACK = economy_amount('items', 'brood', 'buyback')


def discounted_price(price, buyback):
    # An item can never be sold back for as much as the discounted price.
    return max(buyback + 1, (price * (100 - SHOP_DISCOUNT)) // 100)

PERKS = {
    'marches:decision': (objects.item('opvangkaart')['nl'], CONTENT.text('perks_marches_decision_2')),
    CLERKS_SEAL: (objects.item('clerk_seal')['nl'],
                  CONTENT.text('perks_2', EXTENSION_HOURS=EXTENSION_HOURS)),
    TRAVEL_PACK: (objects.item('travel_backpack')['nl'],
                  CONTENT.text('perks_2_2', PACK_CAPACITY=PACK_CAPACITY)),
    CARAVAN_PASS: (objects.item('caravan_pass')['nl'],
                   CONTENT.text('perks_2_3', CARAVAN_DISCOUNT=CARAVAN_DISCOUNT)),
    SHOP_CARD: (objects.item('merchant_card')['nl'],
               CONTENT.text('perks_2_5', price=BREAD_PRICE, discounted=discounted_price(BREAD_PRICE, BREAD_BUYBACK))),
    MOUNTAIN_BOOTS: (objects.item('mountain_boots')['nl'],
                     CONTENT.text('perks_2_4', MOUNTAIN_DISCOUNT=MOUNTAIN_DISCOUNT)),
}


def earned(save, quest_id):
    return bool(save and save['foundation'].get(quest_id, {}).get('complete'))


def pack_capacity(save):
    return PACK_CAPACITY if earned(save, TRAVEL_PACK) else BAG_CAPACITY


def caravan_fare(save, kind, fare):
    if kind == 'gewone' and earned(save, CARAVAN_PASS):
        return (fare * (100 - CARAVAN_DISCOUNT) + 99) // 100
    return fare


def shop_price(save, item):
    price = item['price']
    if earned(save, SHOP_CARD):
        return discounted_price(price, item['buyback'])
    return price


def mountain_minutes(save, room, direction, minutes):
    trail = ('walk_pass_', 'walk_felbarr_')
    if (direction in room.get('walk_minutes', {})
            and (room['id'].startswith(trail) or room['exits'][direction].startswith(trail))
            and earned(save, MOUNTAIN_BOOTS)):
        return (minutes * (100 - MOUNTAIN_DISCOUNT) + 99) // 100
    return minutes


def show_delivery_due(save, state, due):
    if due is None or not earned(save, CLERKS_SEAL):
        return
    remaining = due - clock_minutes(save['worldClock'])
    if remaining < 0:
        print(CONTENT.text('show_delivery_due_print_3'))
        return
    hours, minutes = divmod(remaining, 60)
    print(CONTENT.text('show_delivery_due_print', hours=hours, minutes=minutes))
    if not state.get('extension_used'):
        print(CONTENT.text('show_delivery_due_print_2', EXTENSION_HOURS=EXTENSION_HOURS))


def extend_delivery(game, state, due):
    """Extend a confirmed, unexpired delivery without moving its departure time."""
    now = clock_minutes(game.s['worldClock'])
    if not earned(game.s, CLERKS_SEAL):
        print(CONTENT.text('extend_delivery_print_2'))
    elif due is None or now > due:
        print(CONTENT.text('extend_delivery_print_3'))
    elif state.get('extension_used'):
        print(CONTENT.text('extend_delivery_print_4'))
    else:
        state['extension_used'] = True
        game.save()
        hours, minutes = divmod(due - now + EXTENSION_HOURS * 60, 60)
        print(CONTENT.text('extend_delivery_print', EXTENSION_HOURS=EXTENSION_HOURS, hours=hours, minutes=minutes))
