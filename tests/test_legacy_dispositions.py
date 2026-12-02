"""Check room-level legacy accounting and the player's visible context."""
from collections import deque
import contextlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import DATA_DIR
from taalreiziger import terminal

registry = terminal.LEGACY_REGISTRY
wilderness = registry['wilderness']
groups = {group['legacy_area_id']: group for group in [*registry['entries'], wilderness]}
records = json.loads((DATA_DIR / 'legacy_room_dispositions.json').read_text())['rooms']
by_id = {record['room_id']: record for record in records}
expected = {room['id'] for room in terminal.ROOMS.values() if room['area'] in groups}
assert len(records) == len(by_id)
assert set(by_id) == expected
for room_id, record in by_id.items():
    room = terminal.ROOMS[room_id]
    assert record['baseline_area'] == room['area']
    assert record['access_mode'] == groups[room['area']]['access_mode']
    assert record['target_room'] == room_id
    assert record['validation'] == 'NOT_ASSESSED'
    assert record['reason']

with TemporaryDirectory() as tmp:
    saves = Path(tmp)
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        state = terminal.fresh()
        state['room'] = wilderness['entry_room']
        terminal.persist('legacy', state)
        game = terminal.Game('legacy')

        def command(raw):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                assert game.run(raw)
            return out.getvalue()

        assert 'Hedendaagse oefensituatie' in command('kijk')
        assert 'Originele oefenwereld' in command(wilderness['entry_exit'])
        assert game.s['room'] == wilderness['legacy_hub']
        assert 'Originele oefenwereld' in command('kaart')
        assert terminal.load('legacy')['room'] == wilderness['legacy_hub']
        assert 'Hedendaagse oefensituatie' in command(wilderness['return_exit'])
        assert game.s['room'] == wilderness['entry_room']

        command(groups[0]['return_exit'])
        assert game.s['room'] == groups[0]['entry_room']
        for entry in sorted(registry['entries'], key=lambda record: record['legacy_area_id']):
            host = entry['entry_room']
            queue = deque([(game.s['room'], ())])
            seen = {game.s['room']}
            while queue:
                room, path = queue.popleft()
                if room == host:
                    break
                for direction, neighbor in terminal.ROOMS[room]['exits'].items():
                    if (direction in terminal.DIRS.values() and neighbor not in seen
                            and terminal.ROOMS[neighbor]['area'] == terminal.ROOMS[host]['area']):
                        seen.add(neighbor)
                        queue.append((neighbor, (*path, direction)))
            else:
                raise AssertionError(f'No public walking route to {host}')
            for direction in path:
                command(direction)
            assert game.s['room'] == host
            portal = entry.get('entry_exit', f'leerwereld {entry["legacy_area_id"] + 1}')
            output = command('ga ' + portal)
            assert terminal.LEARNING_CONTEXTS[entry['access_mode']] in output
            assert game.s['room'] == entry['legacy_hub']
            assert terminal.load('legacy')['room'] == entry['legacy_hub']
            assert 'fysieke wereld' in command('reisplan Waterdeep')
            command('ga ' + entry.get('return_exit', 'terug naar de instelling'))
            assert game.s['room'] == host
            assert terminal.load('legacy')['room'] == host

print(f'PASS: {len(records)} legacy dispositions, all 33 terminal gateway round trips and wilderness return')
