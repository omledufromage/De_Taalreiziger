"""Let the earned refuge card cover a reserved seat on existing road services."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import normalize
from taalreiziger.engine import foundation
from taalreiziger.story import marches_council as council
from taalreiziger.engine.world_clock import clock_minutes

AVAILABLE_AT = 'refuge_ride_available_at'
REST_DAYS = 7
RIDE = CONTENT.text('ride')
BASE_ROADS = (('fd_ev_r00', 'fd_sm_r00'),)
PACT_ROADS = (('fd_sm_r00', 'fd_ca_r00'), ('fd_su_stop', 'fd_fe_stop'))
ASSOCIATE_ROADS = (('fd_av_stop', 'fd_su_stop'),)


def edges(save):
    outcome = council.outcome(save)
    if outcome == council.RENEWED:
        return BASE_ROADS + PACT_ROADS + ASSOCIATE_ROADS
    if outcome == council.LIMITED:
        return BASE_ROADS + PACT_ROADS
    if outcome == council.LOCAL:
        return BASE_ROADS
    return ()


def destinations(save):
    origin = save['room']
    roads = edges(save)
    return {
        target: base['hours']
        for target, base in foundation.travel_options(origin).items()
        if (origin, target) in roads or (target, origin) in roads
    }


def local_scene(save):
    if destinations(save):
        return CONTENT.text('local_scene_return')
    return ''


def show(save):
    print(CONTENT.text('show_print_2'))
    for origin, target in edges(save):
        print(CONTENT.text('show_print', value=foundation.destination_name(origin), value_2=foundation.destination_name(target)))
    print(CONTENT.text('show_print_3'))


def handle(game, destination):
    save = game.s
    state = save['foundation']
    if not council.outcome(save):
        print(CONTENT.text('handle_print_3'))
        return True
    if state.get('transit'):
        print(CONTENT.text('handle_print_4'))
        return True
    offers = destinations(save)
    if not offers:
        print(CONTENT.text('handle_print_5'))
        return True
    now = clock_minutes(save['worldClock'])
    remaining = state.get(AVAILABLE_AT, 0) - now
    if remaining > 0:
        hours = (remaining + 59) // 60
        unit = 'speluur' if hours == 1 else 'speluren'
        print(CONTENT.text('handle_print', hours=hours, unit=unit))
        return True
    if not destination:
        for target, hours in offers.items():
            print(CONTENT.text('handle_print_2', value=foundation.destination_name(target), hours=hours))
        print(CONTENT.text('handle_print_6'))
        return True
    target = next((room for room in offers if normalize(foundation.destination_name(room)) == normalize(destination)), None)
    if target is None:
        print(CONTENT.text('handle_print_7'))
        return True
    hours = offers[target]
    state[AVAILABLE_AT] = now + hours * 60 + REST_DAYS * 1440
    journey = {
        'from': save['room'], 'to': target, 'kind': 'opvangrit', 'medium': 'road',
        'price': economy_amount('transport', 'marches_ride.journey.price', 'fare'), 'hours': hours, 'contract_delivery': False,
        'departure_clock': dict(save['worldClock']),
    }
    foundation.finish_journey(game, journey, hours * 60)
    return True
