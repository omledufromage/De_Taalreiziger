"""Compare travel itineraries using the live walking and service graphs."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from heapq import heappop, heappush
from itertools import groupby
from typing import NamedTuple

from taalreiziger.engine import doors, foundation, transit
from taalreiziger.terminal_colors import named_entrance
from taalreiziger.quests import river_ferry
from taalreiziger.engine.geography import exit_medium, local_learning_transition, walking_minutes


class Step(NamedTuple):
    destination: str
    command: str
    price: int
    minutes: int
    walking: bool
    curated: bool = False
    preparations: tuple[str, ...] = ()


def _steps(origin, rooms, legacy_areas, blocked, allow_learning, avoid_stairs, save, map_view):
    room = rooms[origin]
    for direction, target in room['exits'].items():
        if avoid_stairs and direction in room.get('stairs_exits', ()):
            continue
        kind = exit_medium(origin, direction, target, legacy_areas, rooms)
        learning = kind == 'curated' and (
            map_view or allow_learning and local_learning_transition(rooms[origin], rooms[target])
        )
        if (kind != 'walk' and not learning) or blocked(origin, target):
            continue
        preparations = ()
        status = doors.status(save or {}, origin, target)
        if status in ('dicht', 'op slot'):
            if not map_view:
                continue
            door = doors.BY_EDGE[frozenset((origin, target))]
            preparations = (CONTENT.text('_steps_preparations_1', name=door.name),)
            if status == 'op slot':
                if not doors.has_key(save or {}, door.key):
                    continue
                preparations = (CONTENT.text('_steps_preparations_1_2', name=door.name), *preparations)
        command = direction if direction in {'noord', 'oost', 'zuid', 'west'} else f'ga {direction}'
        minutes = (0 if local_learning_transition(room, rooms[target])
                   else walking_minutes(room, direction, save=save))
        yield Step(target, command, 0, minutes, not learning, learning, preparations)
    for target, kind, medium, fare, hours in foundation.travel_services(origin, save=save):
        command = f'reis {foundation.destination_name(target)} {kind}'
        yield Step(target, command, fare, hours * 60, False)
        if map_view and (scene := transit.scene_for(origin, target, medium)):
            yield Step(transit.entry_room(scene), command + ' verken', fare, hours * 30, False)
    if map_view and (trip := (save or {}).get('foundation', {}).get('transit')):
        if origin.startswith(f'transit_{trip["scene"]}_'):
            yield Step(trip['journey']['to'], 'verder', 0, trip['remaining'], False)
    if crossing := river_ferry.service(origin, save):
        target, bank, fare, minutes = crossing
        yield Step(target, CONTENT.text('_steps', bank=bank), fare, minutes, False)


def find_route(origin, destination, rooms, legacy_areas, blocked, *, fastest=False,
               avoid_stairs=False, save=None, known_only=False, map_view=False):
    """Find a route ordered by fare then time, or time then fare."""
    visited = set((save or {}).get('visited', ())) if known_only else None
    allow_learning = bool(rooms[origin].get("learning_context") or rooms[destination].get("learning_context"))
    best = {origin: (0, 0)}
    previous = {}
    queue = [(0, 0, origin)]

    while queue:
        first, second, current = heappop(queue)
        if (first, second) != best[current]:
            continue
        if current == destination:
            route = []
            while current != origin:
                current, step = previous[current]
                route.append(step)
            return tuple(reversed(route))

        for step in _steps(current, rooms, legacy_areas, blocked, allow_learning, avoid_stairs, save, map_view):
            if visited is not None and (not step.walking or step.destination not in visited):
                continue
            major, minor = (step.minutes, step.price) if fastest else (step.price, step.minutes)
            candidate = (first + major, second + minor)
            if step.destination in best and best[step.destination] <= candidate:
                continue
            best[step.destination] = candidate
            previous[step.destination] = (current, step)
            heappush(queue, (*candidate, step.destination))
    return None


def show(origin, destination, rooms, legacy_areas, blocked, *, avoid_stairs=False, save=None, map_view=False):
    if origin == destination:
        print(CONTENT.text('show_print_8') if map_view else CONTENT.text('show_print_9'))
        return
    if not map_view and rooms[origin]['area'] in legacy_areas and rooms[destination]['area'] != rooms[origin]['area']:
        print(CONTENT.text('show_print_5'))
        return

    if avoid_stairs:
        print(CONTENT.text('show_print_6'))
    cheapest = find_route(origin, destination, rooms, legacy_areas, blocked, avoid_stairs=avoid_stairs, save=save, map_view=map_view)
    if cheapest is None:
        print(CONTENT.text('show_print_7'))
        return
    fastest = find_route(origin, destination, rooms, legacy_areas, blocked, fastest=True, avoid_stairs=avoid_stairs, save=save, map_view=map_view)
    options = [(CONTENT.text('show_options_1'), cheapest), (CONTENT.text('show_options_2_1'), fastest)] if cheapest != fastest else [
        (CONTENT.text('show_options_1_2'), cheapest)
    ]
    for label, route in options:
        price = sum(step.price for step in route)
        hours, minutes = divmod(sum(step.minutes for step in route), 60)
        print(CONTENT.text('show_print', label=label, price=price, hours=hours, minutes=minutes))
        if map_view:
            current = origin
            for step in route:
                target = step.destination
                if (rooms[current]['district'] != rooms[target]['district'] or target == destination
                        or not step.walking):
                    command = named_entrance(step.command) if step.command.startswith('ga ') else step.command
                    print(CONTENT.text('show_print_2', command=command, value=rooms[target]['name']))
                current = target
        for kind, steps in groupby(route, key=lambda step: 'learning' if step.curated else 'walk' if step.walking else 'paid'):
            if kind == 'learning':
                print(CONTENT.text('show_print_10_message', value=CONTENT.text('show_print_11').join((named_entrance(step.command) if step.command.startswith('ga ') else step.command for step in steps))))
            elif kind == 'walk':
                commands = [command for step in steps for command in (*step.preparations, step.command)]
                shown = [named_entrance(command) if command.startswith(('ga ', 'open ', 'ontgrendel ')) else command
                         for command in commands]
                stride = 6 if map_view else len(shown)
                for i in range(0, len(shown), stride):
                    print((CONTENT.text('show_print_12') if not i else CONTENT.text('show_print_13')) + CONTENT.text('show_print_14').join(shown[i:i + stride]))
            else:
                for step in steps:
                    hours, minutes = divmod(step.minutes, 60)
                    duration = CONTENT.text('show_duration', hours=hours) if not minutes else CONTENT.text('show_duration_2', minutes=minutes) if not hours else CONTENT.text('show_duration_3', hours=hours, minutes=minutes)
                    print(CONTENT.text('show_print_3', command=step.command, price=step.price, duration=duration))
    print(CONTENT.text('show_print_4'))
