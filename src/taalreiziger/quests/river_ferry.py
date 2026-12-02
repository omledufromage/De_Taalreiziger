"""The local, on-demand passenger ferry across Silverymoon's Rauvin."""
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import normalize
from taalreiziger.engine.world_clock import advance_clock

NORTH = 'fd_sm_ferry_north'
SOUTH = 'fd_sm_ferry_south'
LANDINGS = {NORTH: CONTENT.text('landings'), SOUTH: CONTENT.text('landings_2')}
FARE = economy_amount('transport', 'river_ferry.fare', 'fare')
MINUTES = 15
VOUCHER_QUEST = 'river_ferry:notice'


def service(origin, save=None):
    if origin not in LANDINGS:
        return None
    destination = SOUTH if origin == NORTH else NORTH
    free = False
    if save:
        record = save['foundation'].get(VOUCHER_QUEST, {})
        free = record.get('complete') and not record.get('voucher_used')
    return destination, LANDINGS[destination], 0 if free else FARE, MINUTES


def handle(game, command):
    origin = game.s['room']
    trip = service(origin, game.s)
    if command == 'routes' and trip:
        _, name, fare, minutes = trip
        print(CONTENT.text('handle_print_2', name=name, fare=fare, minutes=minutes))
        print(CONTENT.text('handle_print_5'))
        print(CONTENT.text('handle_print_3', name=name))
        return True
    if command != 'vaar' and not command.startswith('vaar '):
        return False
    if trip is None:
        print(CONTENT.text('handle_print_6'))
        return True
    target, name, fare, minutes = trip
    destination = command.removeprefix('vaar').strip().removeprefix('de ')
    if normalize(name) != normalize(destination):
        print(CONTENT.text('handle_print_4', name=name, name_2=name))
        return True
    state = game.s['foundation']
    if purse.purse_value(state) < fare:
        print(CONTENT.text('handle_print_7'))
        return True
    change = money_format.change_line(*purse.pay(state, fare))
    if fare == 0:
        state[VOUCHER_QUEST]['voucher_used'] = True
        print(CONTENT.text('handle_print_8'))
    advance_clock(game.s, minutes)
    game.s['room'] = target
    if target not in game.s['visited']:
        game.s['visited'].append(target)
    game.save()
    print(CONTENT.text('handle_print', minutes=minutes, name=name, fare=fare))
    if change:
        print(change)
    game.look(arriving=True)
    return True
