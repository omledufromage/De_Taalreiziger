"""Current campaign priorities and movement layers match the revised handoff."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import foundation
from taalreiziger.engine import geography
from taalreiziger import terminal

places = {place['name']: place for place in terminal.GEOGRAPHY_REGISTRY}
assert set(places) == set(foundation.STOP_NAMES.values())
assert {name for name, p in places.items() if p['priority'] == 'P0'} == {
    'Waterdeep', "Baldur's Gate", 'Neverwinter', 'Silverymoon', 'Citadel Adbar'
}
assert {name for name, p in places.items() if p['priority'] == 'P1'} == {
    'Luskan', 'Mirabar', 'Everlund', 'Citadel Felbarr'
}
for name in {'Longsaddle', 'Triboar', 'Amphail', 'Daggerford', 'Leilon', 'Yartar', 'Auvandell', 'Sundabar'}:
    assert places[name]['priority'] == 'P2'
rooms, legacy = terminal.ROOMS, terminal.LEGACY_AREAS
for group in terminal.LEGACY_REGISTRY['entries']:
    entrance, hub = group['entry_room'], group['legacy_hub']
    assert geography.exit_medium(entrance, group.get('entry_exit', f'leerwereld {group["legacy_area_id"]+1}'), hub, legacy, rooms) == 'curated'
    assert geography.exit_medium(hub, group.get('return_exit', 'terug naar de instelling'), entrance, legacy, rooms) == 'curated'
assert geography.exit_medium('r0_0_0', 'noord', 'wild_3_7', legacy, rooms) == 'curated'
coastal = [service for port in foundation.PORTS for service in foundation.travel_services(port)]
assert len(coastal) == 4 and all(service[2] == 'coastal' for service in coastal)
walk = geography.reachable('fd_wd_gate', rooms, legacy, foundation.travel_services)
assert all(rooms[room]['area'] not in legacy for room in walk)
assert set(foundation.STOP_NAMES) | set(foundation.PORTS) <= walk
full = geography.reachable('r0_0_0', rooms, legacy, foundation.travel_services, True, True)
assert full == rooms.keys()
print(f'PASS: revised west/northwest priorities, {len(walk)} physical walk-only rooms from Waterdeep, {len(full)} multimodal rooms')
