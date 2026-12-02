"""Named NPCs whose positions follow elapsed game time."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate

from taalreiziger.records import objects
from taalreiziger.engine.world_clock import clock_minutes

DIRECTIONS = {'noord': 'noorden', 'oost': 'oosten', 'zuid': 'zuiden', 'west': 'westen'}


@dataclass(frozen=True)
class Route:
    person: dict
    rooms: tuple[str, ...]
    ends: tuple[int, ...]
    departures: tuple[str, ...]
    arrivals: tuple[str, ...]

    def index(self, minute):
        return bisect_right(self.ends, minute % self.ends[-1])


def compass_exit(room, target):
    return next((direction for direction in DIRECTIONS if room['exits'].get(direction) == target), '')


def load_routes(directory, rooms, blocked_edges):
    routes = {}
    for path in sorted(directory.glob(CONTENT.text('load_routes_6'))):
        for key, person in objects.read_records(path).items():
            location = CONTENT.text('load_routes_location', name=path.name, key=f'{key!r}')
            if key in routes:
                raise ValueError(CONTENT.text('load_routes', location=location))
            if not isinstance(person, dict) or any(
                not isinstance(person.get(field), str) or not person[field].strip()
                for field in ('npc', 'npc_description', 'dialogue', 'level')
            ):
                raise ValueError(CONTENT.text('load_routes_2', location=location))
            stops = person.get('stops')
            if not isinstance(stops, list) or len(stops) < 2:
                raise ValueError(CONTENT.text('load_routes_3', location=location))

            room_ids, minutes, departures, arrivals = [], [], [], []
            for stop in stops:
                if (not isinstance(stop, dict) or not isinstance(stop.get('room'), str)
                        or stop['room'] not in rooms or type(stop.get('minutes')) is not int
                        or stop['minutes'] <= 0):
                    raise ValueError(CONTENT.text('load_routes_4', location=location))
                room_ids.append(stop['room'])
                minutes.append(stop['minutes'])
            region = rooms[room_ids[0]]['area']
            for start, finish in zip(room_ids, room_ids[1:] + room_ids[:1]):
                outgoing = compass_exit(rooms[start], finish)
                incoming = compass_exit(rooms[finish], start)
                if (not outgoing or not incoming or start == finish or rooms[finish]['area'] != region
                        or frozenset((start, finish)) in blocked_edges):
                    raise ValueError(CONTENT.text('load_routes_5', location=location, start=f'{start!r}', finish=f'{finish!r}'))
                departures.append(DIRECTIONS[outgoing])
                arrivals.append(DIRECTIONS[incoming])
            routes[key] = Route(person, tuple(room_ids), tuple(accumulate(minutes)),
                                tuple(departures), tuple(arrivals))
    return routes


def present(routes, room, clock):
    minute = clock_minutes(clock)
    return [route.person for route in routes.values() if route.rooms[route.index(minute)] == room]


def movement(route, room, previous, current):
    name = route.person['npc']
    if route.rooms[previous] == room and route.rooms[current] != room:
        return CONTENT.text('movement_return', name=name, value=route.departures[previous])
    if route.rooms[previous] != room and route.rooms[current] == room:
        return CONTENT.text('movement_return_2', name=name, value=route.arrivals[current - 1])


def notices(routes, room, before, now):
    start, finish = clock_minutes(before), clock_minutes(now)
    if finish <= start:
        return
    events = []
    for route in routes.values():
        if room not in route.rooms:
            continue
        previous = route.index(start)
        if finish - start > 60:
            # Summarize a long wait by the change in who is present.
            if line := movement(route, room, previous, route.index(finish)):
                events.append((finish, line))
            continue
        cycle = route.ends[-1]
        change = start - start % cycle + route.ends[previous]
        while change <= finish:
            current = (previous + 1) % len(route.rooms)
            if line := movement(route, room, previous, current):
                events.append((change, line))
            previous = current
            change = change - change % cycle + route.ends[current]
    for _, line in sorted(events):
        yield line
