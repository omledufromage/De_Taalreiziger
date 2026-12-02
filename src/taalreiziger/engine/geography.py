"""Named transition types for the live terminal room graph."""

from taalreiziger.engine import reward_perks


def local_learning_transition(origin, destination):
    """A simulation doorway within one regional institution."""
    return (
        origin['area'] == destination['area']
        and origin.get('learning_context') != destination.get('learning_context')
    )


def exit_medium(source, name, destination, legacy_areas, rooms):
    if (local_learning_transition(rooms[source], rooms[destination])
            or name.startswith(('leerwereld ', 'leerportaal ')) or name == 'terug naar de instelling'
            or (rooms[source]['area'] in legacy_areas) != (rooms[destination]['area'] in legacy_areas)
            or (rooms[source]['area'] == 33) != (rooms[destination]['area'] == 33)):
        return 'curated'
    return 'walk'


def walking_minutes(room, direction, *, save=None):
    base = room.get('walk_minutes', {}).get(direction, 10)
    return reward_perks.mountain_minutes(save, room, direction, base)


def reachable(start, rooms, legacy_areas, services, include_curated=False, include_paid=False):
    transit_entries = {}
    if include_paid:
        for room, data in rooms.items():
            stop = data.get('transit_service')
            if stop:
                first, second = stop['endpoints']
                transit_entries[first, second, stop['medium']] = room
                transit_entries[second, first, stop['medium']] = room
    visited = {start}
    pending = [start]
    while pending:
        source = pending.pop()
        targets = {dest for name, dest in rooms[source]['exits'].items()
                   if include_curated or exit_medium(source, name, dest, legacy_areas, rooms) == 'walk'}
        if include_paid:
            for destination, _, medium, _, _ in services(source):
                targets.add(destination)
                entry = transit_entries.get((source, destination, medium))
                if entry:
                    targets.add(entry)
        new = targets - visited
        visited.update(new)
        pending.extend(new)
    return visited
