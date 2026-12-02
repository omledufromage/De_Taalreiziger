#!/usr/bin/env python3
"""Validate regional source files and assemble the terminal's world export."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.records import objects
from taalreiziger.paths import DATA_DIR
from taalreiziger.records.transport import read_definition
from taalreiziger.engine import roaming_npcs
from taalreiziger.quests.quest_system import ENTRY_REQUIREMENTS
from taalreiziger.engine.lighting import ROOM_LIGHT

GROUPS = ('areas', 'districts', 'rooms')
COMMON_FIELDS = {'name': str, 'level': str, 'grammar': str}
AREA_FIELDS = {**COMMON_FIELDS, 'id': int, 'theme': str, 'hub': str}
DISTRICT_FIELDS = {**COMMON_FIELDS, 'id': str, 'area': int, 'hub': str}
ROOM_FIELDS = {
    **COMMON_FIELDS, 'id': str, 'area': int, 'district': str, 'pos': int,
    'theme': str, 'intro': str, 'npc': str, 'dialogue': str, 'exits': dict,
    'verb': dict, 'focus': list, 'words': list, 'quests': list,
}


class WorldBuildError(ValueError):
    """A source entry cannot be used in the playable world."""


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise WorldBuildError(f'{path.name}: {error}') from error


def check_fields(record, fields, location):
    if not isinstance(record, dict):
        raise WorldBuildError(f'{location}: expected an object')
    for key, kind in fields.items():
        if type(record.get(key)) is not kind:
            raise WorldBuildError(f'{location}: {key!r} must be {kind.__name__}')


def add_record(entries, record, fields, path, group, index=None):
    location = f'{path.name}: {group}'
    if index is not None:
        location += f' entry {index}'
    if isinstance(record, dict) and 'id' in record:
        location += f' {record["id"]!r}'
    check_fields(record, fields, location)
    key = record['id']
    if key in entries:
        _, original = entries[key]
        raise WorldBuildError(f'{location}: duplicate {group} ID {key!r}, first defined at {original}')
    entries[key] = record, location
    return record


def check_membership(owner, location, field, expected):
    actual = owner.get(field)
    if not isinstance(actual, list) or any(not isinstance(key, str) for key in actual):
        raise WorldBuildError(f'{location}: {field!r} must be a list of IDs')
    listed = set(actual)
    if len(listed) != len(actual):
        raise WorldBuildError(f'{location}: duplicate IDs in {field!r}')
    if listed != expected:
        missing = ', '.join(sorted(expected - listed)) or 'none'
        extra = ', '.join(sorted(listed - expected)) or 'none'
        raise WorldBuildError(f'{location}: incorrect {field!r} membership (missing: {missing}; extra: {extra})')


def region_parts(path, source):
    directory = path.with_suffix('')
    if not directory.is_dir():
        check_fields(source, {'districts': list, 'rooms': list}, path.name)
        yield path, source['districts'], source['rooms']
        return
    if 'districts' in source or 'rooms' in source:
        raise WorldBuildError(f'{path.name}: put districts and rooms in the regional subdirectory')
    for part in sorted(directory.glob('*.json')):
        content = read_json(part)
        check_fields(content, {'district': dict, 'rooms': list}, part.name)
        yield part, [content['district']], content['rooms']


def collect_regions(directory):
    areas, districts, rooms = {}, {}, {}
    paths = sorted(directory.glob('*.json'))
    if not paths:
        raise WorldBuildError(f'{directory}: no region files found')
    for path in paths:
        source = read_json(path)
        check_fields(source, {'area': dict}, path.name)
        area = add_record(areas, source['area'], AREA_FIELDS, path, 'region')
        for part, local_districts, local_rooms in region_parts(path, source):
            for group, records, fields, entries in (
                ('district', local_districts, DISTRICT_FIELDS, districts),
                ('room', local_rooms, ROOM_FIELDS, rooms),
            ):
                for index, entry in enumerate(records, start=1):
                    record = add_record(entries, entry, fields, part, group, index)
                    _, location = entries[record['id']]
                    if record['area'] != area['id']:
                        raise WorldBuildError(
                            f'{location}: area {record["area"]!r} must match this file\'s region {area["id"]!r}'
                        )
                    if group == 'room' and part != path and record['district'] != local_districts[0]['id']:
                        raise WorldBuildError(f'{location}: room belongs in the {record["district"]!r} district file')
    return dict(zip(GROUPS, (areas, districts, rooms), strict=True))


def validate_regions(entries, settings):
    areas, districts, rooms = (entries[group] for group in GROUPS)
    district_rooms, area_rooms, area_districts = (defaultdict(set) for _ in range(3))
    for room_id, (room, location) in rooms.items():
        area_id, district_id = room['area'], room['district']
        if district_id not in districts:
            raise WorldBuildError(f'{location}: unknown district {district_id!r}')
        district, district_location = districts[district_id]
        if district['area'] != area_id:
            raise WorldBuildError(f'{location}: district {district_id!r} belongs to another region ({district_location})')
        district_rooms[district_id].add(room_id)
        area_rooms[area_id].add(room_id)

        for name, target in room['exits'].items():
            if not isinstance(target, str) or target not in rooms:
                raise WorldBuildError(f'{location}: exit {name!r} points to missing room {target!r}')
        if room['npc'].strip() and not room.get('npc_description', '').strip():
            raise WorldBuildError(f'{location}: NPC needs a short description')
        if 'lighting' in room and room['lighting'] not in ROOM_LIGHT:
            raise WorldBuildError(f'{location}: invalid lighting mode {room["lighting"]!r}')
        if 'bank' in room and not isinstance(room['bank'], bool):
            raise WorldBuildError(f'{location}: bank must be true or false')
        aliases = room.get('exit_aliases', {})
        if not isinstance(aliases, dict):
            raise WorldBuildError(f'{location}: exit_aliases must be an object')
        for name, target in aliases.items():
            if not isinstance(target, str) or target not in room['exits']:
                raise WorldBuildError(f'{location}: exit alias {name!r} points to missing exit {target!r}')
        if room_id not in settings:
            raise WorldBuildError(f'{location}: missing room classification in room_settings.json')
        for index, word in enumerate(room['words'], start=1):
            check_fields(word, {'en': str, 'nl': str}, f'{location}, word {index}')
    for district_id, (district, location) in districts.items():
        area_districts[district['area']].add(district_id)
        check_membership(district, location, 'rooms', district_rooms[district_id])
    for area_id, (area, location) in areas.items():
        check_membership(area, location, 'districts', area_districts[area_id])
        check_membership(area, location, 'rooms', area_rooms[area_id])

    extra = settings.keys() - rooms.keys()
    if extra:
        raise WorldBuildError('room_settings.json: unknown rooms ' + ', '.join(sorted(extra)))


def service_endpoints(record, field, stops, location):
    check_fields(record, {field: list}, location)
    endpoints = record[field]
    if len(endpoints) != 2 or any(not isinstance(stop, str) for stop in endpoints):
        raise WorldBuildError(f'{location}: expected two stop IDs')
    first, second = endpoints
    if first == second:
        raise WorldBuildError(f'{location}: a service needs distinct endpoints')
    for stop in endpoints:
        if stop not in stops:
            raise WorldBuildError(f'{location}: unknown stop {stop!r}')
    return frozenset(endpoints)


def validate_transport(directory, rooms):
    services = {}
    for medium, filename, stops_key, legs_key, ends_key, fare_key in (
        ('road', 'caravans.json', 'stops', 'legs', 'endpoints', 'price'),
        ('riding', 'horses.json', 'stables', 'legs', 'endpoints', 'fare'),
        ('coastal', 'coastal_services.json', 'ports', 'lines', 'ports', 'fare'),
    ):
        definition = read_definition(filename, directory.parent)
        check_fields(definition, {stops_key: dict, legs_key: list}, filename)
        stops = definition[stops_key]
        for stop, entry in stops.items():
            location = f'{filename}: stop {stop!r}'
            if stop not in rooms:
                raise WorldBuildError(f'{location}: missing room')
            if medium == 'riding' and not rooms[stop][0]['npc'].strip():
                raise WorldBuildError(f'{location}: a stable needs a seller NPC')
            if medium == 'coastal':
                check_fields(entry, {'city': str, 'workpost': str}, location)
                if entry['workpost'] not in rooms:
                    raise WorldBuildError(f'{location}: unknown workpost {entry["workpost"]!r}')
            elif not isinstance(entry, str) or not entry:
                raise WorldBuildError(f'{location}: expected a destination name')
        edges = set()
        for index, leg in enumerate(definition[legs_key], start=1):
            location = f'{filename}: {legs_key} entry {index}'
            endpoints = service_endpoints(leg, ends_key, stops, location)
            check_fields(leg, {fare_key: int, 'hours': int}, location)
            if leg[fare_key] <= 0 or leg['hours'] <= 0:
                raise WorldBuildError(f'{location}: fare and travel time must be positive')
            if endpoints in edges:
                raise WorldBuildError(f'{location}: duplicate service between {", ".join(sorted(endpoints))}')
            edges.add(endpoints)
        if medium == 'road':
            check_fields(definition, {'default_destinations': dict}, filename)
            for stop, target in definition['default_destinations'].items():
                if not isinstance(target, str) or frozenset((stop, target)) not in edges:
                    raise WorldBuildError(f'{filename}: no service for default destination {stop!r} → {target!r}')
        services[medium] = edges

    scenes = read_json(directory / 'transit_scenes.json')
    if not isinstance(scenes, dict):
        raise WorldBuildError('transit_scenes.json: expected an object')
    entries = {key for key, (room, _) in rooms.items() if 'transit_service' in room}
    seen_services = set()
    for key, scene in scenes.items():
        location = f'transit_scenes.json: scene {key!r}'
        endpoints = service_endpoints(scene, 'endpoints', rooms, location)
        check_fields(scene, {'medium': str}, location)
        medium = scene['medium']
        if endpoints not in services.get(medium, ()):
            raise WorldBuildError(f'{location}: no {medium!r} service between {", ".join(sorted(endpoints))}')
        if (medium, endpoints) in seen_services:
            raise WorldBuildError(f'{location}: duplicate scene for this service')
        seen_services.add((medium, endpoints))
        entry = f'transit_{key}_arrive'
        if entry not in entries:
            raise WorldBuildError(f'{location}: missing transit entry room {entry!r}')
        room, room_location = rooms[entry]
        if room['transit_service'] != {'endpoints': scene['endpoints'], 'medium': medium}:
            raise WorldBuildError(f'{room_location}: transit service disagrees with {location}')
        entries.remove(entry)
    if entries:
        _, room_location = rooms[min(entries)]
        raise WorldBuildError(f'{room_location}: no matching scene in transit_scenes.json')


def resolve_objects(data_dir, rooms):
    catalog = objects.load_catalogs(data_dir)
    items, fixtures = catalog['items'], catalog['fixtures']
    used = {}

    def resolve(reference, location):
        object_id = reference
        if isinstance(reference, dict):
            check_fields(reference, {'ref': str, 'id': str}, f'{location}, item placement')
            object_id = reference['id']
            reference = reference['ref']
        if not isinstance(reference, str) or reference not in items and reference not in fixtures:
            raise WorldBuildError(f'{location}: unknown room object {reference!r}')
        if not object_id or object_id in used:
            raise WorldBuildError(
                f'{location}: duplicate or empty object placement ID {object_id!r} (first placement: {used.get(object_id)})'
            )
        if object_id != reference and (object_id in items or object_id in fixtures):
            raise WorldBuildError(f'{location}: placement ID {object_id!r} is already an object definition')
        used[object_id] = location
        definition = items.get(reference, fixtures.get(reference))
        resolved = {'id': object_id, **definition}
        # Portable definitions such as keys can also be placed as ordinary room items.
        resolved.setdefault('en', '')
        resolved.setdefault('slot', 'voorwerp' if reference in items else 'vast')
        resolved.setdefault('collectible', reference in items)
        check_fields(resolved, {'id': str, 'slot': str, 'collectible': bool, 'en': str, 'nl': str},
                     f'{location}, object {reference!r}')
        if object_id != reference:
            resolved['ref'] = reference
        return resolved

    for room, location in rooms.values():
        room['item'] = resolve(room.get('item'), location)
        if 'items' in room:
            check_fields(room, {'items': list}, location)
            room['items'] = [resolve(reference, location) for reference in room['items']]
            if any(not placement['collectible'] for placement in room['items']):
                raise WorldBuildError(f'{location}: fixed objects belong in fixtures')
        if feature := room.get('feature'):
            if not isinstance(feature, str) or fixtures.get(feature, {}).get('kind') != 'feature':
                raise WorldBuildError(f'{location}: unknown natural fixture {feature!r}')
        extra = room.get('fixtures', [])
        if not isinstance(extra, list) or any(not isinstance(key, str) for key in extra):
            raise WorldBuildError(f'{location}: fixtures must be a list of fixture IDs')
        if len(extra) != len(set(extra)):
            raise WorldBuildError(f'{location}: duplicate fixture placement')
        for key in extra:
            if key not in fixtures:
                raise WorldBuildError(f'{location}: unknown fixed fixture {key!r}')
            if fixtures[key].get('action') == 'local_map':
                validate_local_map(fixtures[key], room['id'], rooms, f'{location}, fixture {key!r}')

    validate_object_placements(data_dir / 'placements', rooms, items, fixtures)


def validate_local_map(fixture, anchor, rooms, location):
    check_fields(fixture, {'map_rows': list}, location)
    rows = fixture['map_rows']
    if not rows or not isinstance(rows[0], list) or not rows[0]:
        raise WorldBuildError(f'{location}: map_rows needs a nonempty room grid')
    if any(not isinstance(row, list) or len(row) != len(rows[0]) for row in rows):
        raise WorldBuildError(f'{location}: map_rows must be rectangular')
    landmarks = [key for row in rows for key in row if key is not None]
    if any(not isinstance(key, str) or key not in rooms for key in landmarks):
        raise WorldBuildError(f'{location}: map_rows contains an unknown room')
    if anchor not in landmarks or len(set(landmarks)) != len(landmarks):
        raise WorldBuildError(f'{location}: map_rows needs the sign room and no duplicate rooms')
    labels = fixture.get('map_labels', {})
    if not isinstance(labels, dict) or any(
        key not in landmarks or not isinstance(label, str) or not label.strip()
        for key, label in labels.items()
    ):
        raise WorldBuildError(f'{location}: map_labels needs names for rooms shown on the map')


def validate_object_placements(directory, rooms, items, fixtures):
    def require_item(key, location, kind=None):
        if not isinstance(key, str) or key not in items:
            raise WorldBuildError(f'{location}: unknown portable item {key!r}')
        item = items[key]
        if kind and item.get('kind') != kind:
            raise WorldBuildError(f'{location}: item {key!r} must be a {kind}')
        return item

    used_edges = set()
    for key, setup in objects.read_records(directory / 'doors.json').items():
        location = f'doors.json: door {key!r}'
        check_fields(setup, {'fixture': str}, location)
        if fixtures.get(setup['fixture'], {}).get('kind') != 'door':
            raise WorldBuildError(f'{location}: unknown door fixture {setup["fixture"]!r}')
        edge = service_endpoints(setup, 'rooms', rooms, location)
        first, second = setup['rooms']
        if second not in rooms[first][0]['exits'].values() or first not in rooms[second][0]['exits'].values():
            raise WorldBuildError(f'{location}: door must connect two rooms with reciprocal exits')
        if edge in used_edges:
            raise WorldBuildError(f'{location}: duplicate door on this passage')
        used_edges.add(edge)
        if 'key' in setup:
            require_item(setup['key'], location, 'key')
            check_fields(setup, {'key_hint': str}, location)

    shop = objects.read_records(directory / 'shops.json')
    check_fields(shop, {'stock': dict, 'markets': dict, 'daily_stock': dict, 'finds': dict}, 'shops.json')
    stocked = set()
    for group, stock in shop['stock'].items():
        if not isinstance(stock, list):
            raise WorldBuildError(f'shops.json: stock {group!r} must be a list')
        for key in stock:
            location = f'shops.json: stock {group!r}'
            record = require_item(key, location)
            if record.get('kind') == 'clothing' and 'profession' in record:
                raise WorldBuildError(f'{location}: profession clothing is earned, not sold ({key!r})')
            check_fields(record, {'price': int, 'buyback': int}, f'{location}, item {key!r}')
            if record['price'] <= 0 or not 0 <= record['buyback'] < record['price']:
                raise WorldBuildError(f'{location}: invalid prices for {key!r}')
            stocked.add(key)
    for room, group in shop['markets'].items():
        if room not in rooms or group not in ('standard', 'harbor', 'kitchen', 'awning'):
            raise WorldBuildError(f'shops.json: invalid market {room!r} or stock group {group!r}')
        if not rooms[room][0]['npc'].strip():
            raise WorldBuildError(f'shops.json: market {room!r} needs a seller NPC')
        if group != 'awning' and group not in shop['stock']:
            raise WorldBuildError(f'shops.json: no stock defined for {group!r}')
    for key, quantity in shop['daily_stock'].items():
        if key not in stocked or type(quantity) is not int or quantity <= 0:
            raise WorldBuildError(f'shops.json: invalid daily stock for {key!r}')
    for key, setup in shop['finds'].items():
        record = require_item(key, 'shops.json: finds')
        location = f'shops.json: find {key!r}'
        check_fields(record, {'buyback': int}, location)
        check_fields(setup, {'rooms': list, 'message': str}, location)
        if any(not isinstance(site, str) or site not in rooms for site in setup['rooms']):
            raise WorldBuildError(f'shops.json: unknown find location for {key!r}')

    for quest, rewards in objects.read_records(directory / 'quest_items.json').items():
        if not quest or not isinstance(rewards, list):
            raise WorldBuildError(f'quest_items.json: invalid rewards for {quest!r}')
        for key in rewards:
            require_item(key, f'quest_items.json: {quest!r}')

    for filename, kind in (('magic_awards.json', 'magic'), ('loans.json', 'loan')):
        for key, setup in objects.load_placements(filename, directory.parent).items():
            location = f'{filename}: {key!r}'
            check_fields(setup, {'room': str}, location)
            if setup['room'] not in rooms:
                raise WorldBuildError(f'{location}: unknown room {setup["room"]!r}')
            if kind == 'magic':
                check_fields(setup, {'quest': str}, location)
                require_item(key, location, kind)
            else:
                check_fields(setup, {'item': str, 'deposit': int}, location)
                require_item(setup['item'], location, kind)
                if setup['deposit'] < 0:
                    raise WorldBuildError(f'{location}: deposit cannot be negative')


def build_world(data_dir):
    shared = read_json(data_dir / 'world_shared.json')
    check_fields(shared, {'world': dict, 'order': dict}, 'world_shared.json')
    metadata = shared['world']
    check_fields(metadata, {'title': str, 'version': str, 'verbs': list, 'rules': list, 'legacyCount': int},
                 'world_shared.json: world')
    settings = read_json(data_dir / 'room_settings.json')
    check_fields(settings, {'rooms': dict}, 'room_settings.json')
    entries = collect_regions(data_dir / 'regions')
    validate_regions(entries, settings['rooms'])
    resolve_objects(data_dir, entries['rooms'])
    validate_transport(data_dir / 'transport', entries['rooms'])
    restricted = {frozenset(edge) for edge in ENTRY_REQUIREMENTS}
    restricted.update(frozenset(door['rooms']) for door in
                      objects.read_records(data_dir / 'placements' / 'doors.json').values())
    rooms = {key: record for key, (record, _) in entries['rooms'].items()}
    try:
        roaming_npcs.load_routes(data_dir / 'npcs', rooms, restricted)
    except ValueError as error:
        raise WorldBuildError(str(error)) from error

    world = {'title': metadata['title'], 'version': metadata['version']}
    for group in GROUPS:
        key_type = int if group == 'areas' else str
        order = shared['order'].get(group)
        if not isinstance(order, list) or any(type(key) is not key_type for key in order):
            raise WorldBuildError(f'world_shared.json: malformed export order for {group}')
        if len(set(order)) != len(order):
            raise WorldBuildError(f'world_shared.json: duplicate ID in export order for {group}')
        records = entries[group]
        known_order = [key for key in order if key in records]
        new_ids = records.keys() - set(order)
        keys = known_order + [key for key in records if key in new_ids]
        world[group] = [records[key][0] for key in keys]
    world.update(metadata)
    return world


def export_world(data_dir, *, check=False):
    world = build_world(data_dir)
    output = data_dir / 'world_export.json'
    rendered = (json.dumps(world, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if check:
        if not output.is_file() or output.read_bytes() != rendered:
            raise WorldBuildError('world_export.json is out of date. Run python3 tools/build_world.py.')
    else:
        with NamedTemporaryFile(dir=data_dir, prefix='.world_export.', delete=False) as file:
            temp = Path(file.name)
            try:
                file.write(rendered)
                file.close()
                temp.replace(output)
            finally:
                temp.unlink(missing_ok=True)
    return world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate sources and check the current export')
    args = parser.parse_args()
    try:
        world = export_world(DATA_DIR, check=args.check)
    except (OSError, ValueError) as error:
        print(f'World build failed: {error}', file=sys.stderr)
        return 1
    verb = 'Checked' if args.check else 'Built'
    print(f'{verb} world_export.json: {len(world["areas"])} regions, {len(world["rooms"])} rooms.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
