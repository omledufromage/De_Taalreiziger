"""Schematic maps of the playable room graph."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from collections import deque

from taalreiziger.engine import doors, foundation, geography, local_maps
from taalreiziger.quests import quest_system
from taalreiziger.terminal_colors import named_entrance


COMPASS = {'noord': (0, -1), 'oost': (1, 0), 'zuid': (0, 1), 'west': (-1, 0)}
REVERSE = dict(zip(COMPASS, ('zuid', 'west', 'noord', 'oost')))

# Map positions are schematic. Room IDs determine what the lines connect.
SHEETS = {
    'kust': (CONTENT.text('sheets_kust_1'), (
        ('fd_ls_stop',),
        ('walk_north_wind',),
        ('fd_nw_stop',),
        ('walk_hoge_edge',),
        ('fd_ll_stop',),
        ('walk_hoge_shed',),
        ('fd_wd_stop',),
        ('walk_trade_vijver',),
        ('fd_df_stop',),
        ('walk_south_oever',),
        ('fd_bg_r00',),
    )),
    'binnenland': (CONTENT.text('sheets_binnenland_1'), (
        ('fd_mi_stop', None, None),
        ('walk_ore_rest', None, None),
        ('fd_lo_stop', None, None),
        ('walk_fields_tree', None, None),
        ('fd_tr_stop', 'walk_river_bank', 'fd_yt_stop'),
        ('fd_am_stop', None, None),
        ('walk_am_put', None, None),
        ('fd_wd_stop', None, None),
    )),
    'zilvermarsen': (CONTENT.text('sheets_zilvermarsen_1'), (
        (None, None, None, None, 'fd_fe_stop'),
        (None, None, 'fd_ca_r00', None, 'walk_felbarr_redrun'),
        (None, None, 'walk_pass_rise', None, 'fd_su_stop'),
        (None, None, 'walk_pass_bank', 'walk_felbarr_pass', 'fd_av_stop'),
        (None, None, 'fd_sm_r00', None, None),
        (None, None, 'walk_rauvin_lodge', None, None),
        ('fd_yt_stop', 'walk_moor_rail', 'fd_ev_r00', None, None),
    )),
}

WAYPOINT_LABELS = {
    'walk_north_wind': CONTENT.text('waypoint_labels_walk_north_wind'),
    'walk_hoge_edge': CONTENT.text('waypoint_labels_walk_hoge_edge'),
    'walk_hoge_shed': CONTENT.text('waypoint_labels_walk_hoge_shed'),
    'walk_trade_vijver': CONTENT.text('waypoint_labels_walk_trade_vijver'),
    'walk_south_oever': CONTENT.text('waypoint_labels_walk_south_oever'),
    'walk_ore_rest': CONTENT.text('waypoint_labels_walk_ore_rest'),
    'walk_fields_tree': CONTENT.text('waypoint_labels_walk_fields_tree'),
    'walk_am_put': CONTENT.text('waypoint_labels_walk_am_put'),
    'walk_river_bank': CONTENT.text('waypoint_labels_walk_river_bank'),
    'walk_felbarr_redrun': CONTENT.text('waypoint_labels_walk_felbarr_redrun'),
    'walk_pass_rise': CONTENT.text('waypoint_labels_walk_pass_rise'),
    'walk_pass_bank': CONTENT.text('waypoint_labels_walk_pass_bank'),
    'walk_felbarr_pass': CONTENT.text('waypoint_labels_walk_felbarr_pass'),
    'walk_rauvin_lodge': CONTENT.text('waypoint_labels_walk_rauvin_lodge'),
    'walk_moor_rail': CONTENT.text('waypoint_labels_walk_moor_rail'),
}

# An arrow at a town points to a sheet with a different road out of that town.
HANDOFFS = {
    'kust': {'fd_wd_stop': ('binnenland',)},
    'binnenland': {'fd_wd_stop': ('kust',), 'fd_yt_stop': ('zilvermarsen',)},
    'zilvermarsen': {'fd_yt_stop': ('binnenland',)},
}

SETTLEMENT_LAYOUTS = {
    34: {
        'map_rows': (
            (None, 'fd_wd_stop', 'fd_wd_quay', None),
            (None, 'fd_wd_gate', 'fd_wd_market', 'fd_wd_guild'),
            ('fd_wd_museum', 'fd_wd_knowledge_court', 'fd_wd_library', None),
            (None, 'fd_wd_language_hall', 'fd_wd_study', None),
            (None, 'fd_wd_modern_studio', None, None),
        ),
        'map_labels': {
            'fd_wd_museum': CONTENT.text('settlement_layouts_34_map_labels_fd_wd_museum'),
            'fd_wd_library': CONTENT.text('settlement_layouts_34_map_labels_fd_wd_library'),
            'fd_wd_study': CONTENT.text('settlement_layouts_34_map_labels_fd_wd_study'),
            'fd_wd_modern_studio': CONTENT.text('settlement_layouts_34_map_labels_fd_wd_modern_studio'),
        },
    },
}


def walk_links(rooms, legacy_areas, landmarks=None):
    """Find footpaths with no other marked landmark in between."""
    stops = set(foundation.STOP_NAMES)
    landmarks = stops if landmarks is None else set(landmarks)
    boundaries = stops | landmarks
    links = {}
    for start in landmarks:
        pending = deque([start])
        seen = {start}
        destinations = set()
        while pending:
            origin = pending.popleft()
            for direction, target in rooms[origin]['exits'].items():
                if target in seen or geography.exit_medium(origin, direction, target, legacy_areas, rooms) != 'walk':
                    continue
                seen.add(target)
                if target in boundaries:
                    if target in landmarks:
                        destinations.add(target)
                elif rooms[target]['area'] in (rooms[start]['area'], 48):
                    pending.append(target)
        links[start] = destinations
    return links


def regional(sheet, rooms, legacy_areas, current):
    title, rows = SHEETS[sheet]
    stops = foundation.STOP_NAMES
    included = {key for row in rows for key in row if key}
    handoffs = HANDOFFS[sheet]
    links = walk_links(rooms, legacy_areas, included)

    def label(key):
        name = stops.get(key) or WAYPOINT_LABELS[key]
        if key == current or (key in stops and rooms[key]['area'] == rooms[current]['area']):
            name += ' *'
        return name + ' →' if key in handoffs else name

    def joined(first, second, *_):
        return second in links[first] and first in links[second]

    labels = {key: label(key) for key in included}
    drawn = set()
    for y, row in enumerate(rows):
        for x, origin in enumerate(row):
            if not origin:
                continue
            neighbors = (row[x + 1] if x + 1 < len(row) else None,
                         rows[y + 1][x] if y + 1 < len(rows) else None)
            drawn.update(frozenset((origin, dest)) for dest in neighbors if dest and joined(origin, dest))

    print(title.upper())
    print(local_maps.grid(rows, labels, joined))
    print()
    print(CONTENT.text('regional_print_3'))
    for stop, sheets in handoffs.items():
        print(CONTENT.text('regional_print_4_message', value=CONTENT.text('regional_print', value=stops[stop]), value_2=CONTENT.text('regional_print_6').join((CONTENT.text('regional_print_2', name=name) for name in sheets))))
    missing = set()
    for origin in sorted(included, key=labels.get):
        for dest in sorted(links[origin], key=labels.get):
            pair = frozenset((origin, dest)) if origin in links[dest] else (origin, dest)
            if pair in drawn or pair in missing:
                continue
            if not missing:
                print(CONTENT.text('regional_print_5'))
            missing.add(pair)
            arrow = '↔' if origin in links[dest] else '→'
            print(f'  {labels[origin]} {arrow} {labels[dest]}')
    print()


def services(sheet, rooms, save):
    _, rows = SHEETS[sheet]
    areas = {rooms[key]['area'] for row in rows for key in row if key in foundation.STOP_NAMES}
    labels = {'coastal': 'kustboot', 'road': 'karavaan', 'riding': 'huurpaard'}
    connections = {}
    for origin in sorted(set(foundation.ROAD_LINKS) | set(foundation.PORTS) | set(foundation.RIDE_STABLES)):
        if rooms[origin]['area'] not in areas:
            continue
        for target, _, medium, _, _ in foundation.travel_services(origin, save=save):
            if rooms[target]['area'] in areas:
                pair = tuple(sorted((foundation.destination_name(origin), foundation.destination_name(target))))
                connections.setdefault(pair, set()).add(labels[medium])
    if connections:
        print(CONTENT.text('services_print_2'))
        for (origin, target), modes in sorted(connections.items()):
            print(CONTENT.text('services_print', origin=origin, target=target, value=', '.join(sorted(modes))))


def compass_panel(rooms, legacy_areas, anchor, allowed):
    """Place rooms around an anchor on a compact compass grid."""
    positions = {anchor: (0, 0)}
    occupied = {(0, 0): anchor}
    pending = deque([anchor])
    while pending:
        origin = pending.popleft()
        x, y = positions[origin]
        for direction, (dx, dy) in COMPASS.items():
            target = rooms[origin]['exits'].get(direction)
            cell = (x + dx, y + dy)
            if target is None or target in positions or cell in occupied:
                continue
            if max(map(abs, cell)) > 2 or target not in allowed:
                continue
            if geography.exit_medium(origin, direction, target, legacy_areas, rooms) != 'walk':
                continue
            positions[target] = cell
            occupied[cell] = target
            pending.append(target)
    return positions, occupied


def passage_status(save, first, second):
    if quest_system.blocked_entry(save, first, second):
        return CONTENT.text('passage_status_return')
    return doors.status(save, first, second)


def neighborhood(rooms, legacy_areas, panel, save, *, show_current_exits=True):
    positions, occupied = panel
    current = save['room']

    def joined(first, second, forward, reverse):
        return (rooms[first]['exits'].get(forward) == second
                and rooms[second]['exits'].get(reverse) == first
                and geography.exit_medium(first, forward, second, legacy_areas, rooms) == 'walk'
                and geography.exit_medium(second, reverse, first, legacy_areas, rooms) == 'walk'
                and passage_status(save, first, second) in ('', 'open')
                and passage_status(save, second, first) in ('', 'open'))

    xs, ys = zip(*occupied)
    rows = [[occupied.get((x, y)) for x in range(min(xs), max(xs) + 1)]
            for y in range(min(ys), max(ys) + 1)]
    ordered = [key for row in rows for key in row if key]
    numbers = {key: str(i) for i, key in enumerate(ordered, 1)}
    labels = {key: CONTENT.text('neighborhood_labels', number=number) if key == current else f' {number} '
              for key, number in numbers.items()}
    print(CONTENT.text('neighborhood_print_3'))
    print(local_maps.grid(rows, labels, joined))
    print()
    for key in ordered:
        place = rooms[key]
        name = place['name'] + (' [hier]' if key == current else '')
        print(CONTENT.text('neighborhood_print', value=numbers[key], name=name))
        if key == current and not show_current_exits:
            continue
        for direction, target in place['exits'].items():
            if direction in COMPASS and target in positions:
                dx, dy = COMPASS[direction]
                x, y = positions[key]
                if occupied.get((x + dx, y + dy)) == target and joined(key, target, direction, REVERSE[direction]):
                    continue
            command = direction if direction in COMPASS else named_entrance(f'ga {direction}')
            description = numbers.get(target, rooms[target]['name'])
            if geography.exit_medium(key, direction, target, legacy_areas, rooms) == 'curated':
                description += ' [leerdoorgang]'
            if status := passage_status(save, key, target):
                description += CONTENT.text('neighborhood', status=status)
            print(CONTENT.text('neighborhood_print_2', command=command, description=description))


def district_connections(rooms, area, districts, legacy_areas, save):
    """Point to passages between district sheets in the same settlement."""
    for key in area['districts']:
        for origin in districts[key]['rooms']:
            place = rooms[origin]
            for direction, target in place['exits'].items():
                other = rooms[target]
                if other['area'] != area['id'] or other['district'] == key:
                    continue
                command = direction if direction in COMPASS else named_entrance(f'ga {direction}')
                marker = ' [leerdoorgang]' if geography.exit_medium(
                    origin, direction, target, legacy_areas, rooms
                ) == 'curated' else ''
                if status := passage_status(save, origin, target):
                    marker += CONTENT.text('district_connections', status=status)
                print(CONTENT.text('district_connections_print', value=place['name'], command=command, value_3=other['name'], marker=marker))
