"""Audit regional links and settlement maps, then navigate through the terminal."""
from collections import deque
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal as t
from taalreiziger.engine import journey_planner, world_maps


rooms, legacy = t.ROOMS, t.LEGACY_AREAS
stops = set(t.foundation.STOP_NAMES)
sheets = {name: {key for row in rows for key in row if key}
          for name, (_, rows) in world_maps.SHEETS.items()}
assert set.union(*sheets.values()) & stops == stops
assert sheets['kust'] & sheets['binnenland'] == {'fd_wd_stop'}
assert sheets['binnenland'] & sheets['zilvermarsen'] == {'fd_yt_stop'}
for sheet, landmarks in sheets.items():
    assert landmarks - stops <= world_maps.WAYPOINT_LABELS.keys()
    for key, targets in world_maps.HANDOFFS[sheet].items():
        assert key in landmarks and all(key in sheets[other] for other in targets)
    _, rows = world_maps.SHEETS[sheet]
    paths = world_maps.walk_links(rooms, legacy, landmarks)
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if not key:
                continue
            adjacent = (
                row[x + 1] if x + 1 < len(row) else None,
                rows[y + 1][x] if y + 1 < len(rows) else None,
            )
            for target in filter(None, adjacent):
                assert target in paths[key] and key in paths[target], (sheet, key, target)

links = world_maps.walk_links(rooms, legacy)
assert links['fd_wd_stop'] == {'fd_ll_stop', 'fd_am_stop', 'fd_df_stop'}
assert 'fd_sm_r00' in links['fd_ev_r00']
assert 'fd_fe_stop' in links['fd_su_stop']

for stop in stops:
    area = t.AREAS[rooms[stop]['area']]
    positions, occupied = world_maps.compass_panel(rooms, legacy, stop, area['rooms'])
    assert stop in positions and set(positions) == set(occupied.values())
    assert positions.keys() <= set(area['rooms'])

# All rooms are connected on the route map once their ordinary access gates are met.
save = t.fresh()
save['foundation']['opened_doors'] = [door.id for door in t.doors.DOORS]
seen = {save['room']}
pending = deque(seen)
while pending:
    origin = pending.popleft()
    for step in journey_planner._steps(origin, rooms, legacy, lambda a, b: False, True, False, save, True):
        if step.destination not in seen:
            seen.add(step.destination)
            pending.append(step.destination)
assert seen == rooms.keys()
scene_room, = [key for key, room in rooms.items()
               if room['name'] == 'Het dek van de kustboot']
steps = journey_planner.find_route('fd_wd_gate', scene_room, rooms, legacy,
                                  lambda a, b: False, save=save, map_view=True)
assert any(step.command.endswith('boot verken') for step in steps)

with TemporaryDirectory() as tmp:
    saves = Path(tmp)
    with patch.multiple(t, SAVES=saves, BACKUPS=saves / 'backups'):
        t.persist('atlas', t.fresh())
        game = t.Game('atlas')

        def command(raw):
            out = StringIO()
            with redirect_stdout(out):
                assert game.run(raw)
            return out.getvalue()

        regional = command('atlas binnenland')
        assert 'Pomp · Lange Weg' in regional and 'Oeverbocht -- Yartar →' in regional
        assert 'Vanaf Yartar verder op atlas zilvermarsen.' in regional
        coast = command('atlas kust')
        assert 'Schuilhok · Hoge Weg' in coast and 'Hoogte aan de Chionthar' in coast
        marches = command('atlas zilvermarsen')
        assert re.search(r'Bermbank +-+ +Silver Road', marches)
        assert 'Bij de Rauvin' in marches and 'Langs de Redrun' in marches
        for output in (regional, coast, marches):
            drawing = output.split('Schematische wandelkaart', 1)[0]
            assert max(map(len, drawing.splitlines())) <= 80
        assert 'Betaalde verbindingen' in regional and 'karavaan' in regional
        city = command('kaart waterdeep')
        assert all(name in city for name in ('De stadspoort', 'De markt', 'Het Kennisplein', 'Museum', 'Wijken'))
        assert 'De schoolbalie' not in city and 'De kade van het Dokkwartier' not in city
        assert 'De Kenniswijk' in command('kaart wijk fd_wd_knowledge')
        assert 'Onbekende wijk' in command('kaart wijk nergens')
        assert 'kaart naar fd_wd_school_desk' in command('kaart zoek schoolbalie')
        before = deepcopy(game.s)
        route = command('kaart naar fd_wd_school_desk')
        assert 'ROUTEKAART — Het dorpsplein → De schoolbalie' in route
        assert 'Leerdoorgang: oost' in route and '0 koperstukken' in route
        assert game.s == before
        for walk in ('oost', 'zuid', 'zuid', 'zuid', 'zuid'):
            command(walk)
        assert game.s['room'] == 'fd_wd_school_desk'
        local = command('kaart')
        assert 'De schoolbalie [hier]' in local and 'Noord ↑' in local and 'Uitgangen:' in local
        game.s['room'] = 'r0_1_0'
        closed = command('kaart naar r0_1_1')
        assert 'open binnendeur, oost' in closed and 'binnendeur' not in game.s['foundation'].get('opened_doors', ())
        command('open binnendeur')
        command('oost')
        assert game.s['room'] == 'r0_1_1'
        game.s['room'] = 'r0_0_15'
        route = command('kaart naar r0_1_3')
        assert 'ontgrendel zijdeur' not in route
        game.s['inventory'].append('buurthuis_side_key')
        route = command('kaart naar r0_1_3')
        assert 'ontgrendel zijdeur, open zijdeur, zuid' in route, route

print(f'PASS: {len(stops)} settlements, {len(seen)} reachable route destinations, paid and walking links, and door-aware terminal routes')
