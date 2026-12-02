"""Exercise the regional source workflow without overwriting the shipped world."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from tools.build_world import DATA_DIR, WorldBuildError, export_world


def expect_error(data, *fragments, check=False):
    export = data / 'world_export.json'
    before = export.read_bytes()
    try:
        export_world(data, check=check)
    except WorldBuildError as error:
        assert all(fragment in str(error) for fragment in fragments), str(error)
    else:
        raise AssertionError('Expected the world build to fail')
    assert export.read_bytes() == before


baseline = export_world(DATA_DIR, check=True)
with TemporaryDirectory() as folder:
    data = Path(folder) / 'data'
    shutil.copytree(DATA_DIR, data)
    waterdeep = data / 'regions' / 'waterdeep.json'
    original = json.loads(waterdeep.read_text(encoding='utf-8'))

    def save_region(region):
        waterdeep.write_text(json.dumps(region, ensure_ascii=False), encoding='utf-8')

    edited = deepcopy(original)
    room = next(room for room in edited['rooms'] if room['id'] == 'fd_wd_gate')
    room['intro'] += ' Vandaag hangt er een nieuw bericht.'
    save_region(edited)
    expect_error(data, 'out of date', check=True)
    rebuilt = export_world(data)
    expected = deepcopy(baseline)
    next(room for room in expected['rooms'] if room['id'] == 'fd_wd_gate')['intro'] = room['intro']
    assert rebuilt == expected
    export_world(data, check=True)

    room['exits']['fout portaal'] = 'missing_destination'
    save_region(edited)
    expect_error(data, 'waterdeep.json', 'fd_wd_gate', 'fout portaal', 'missing_destination')

    del room['exits']['fout portaal']
    room['id'] = 'fd_nw_stop'
    save_region(edited)
    expect_error(data, 'waterdeep.json', 'neverwinter.json', 'duplicate room ID', 'fd_nw_stop')

    room['id'] = 'fd_wd_gate'
    room['district'] = 'missing_district'
    save_region(edited)
    expect_error(data, 'waterdeep.json', 'fd_wd_gate', 'unknown district', 'missing_district')

    waterdeep.write_text('{\n  broken json', encoding='utf-8')
    expect_error(data, 'waterdeep.json', 'line 2')
    save_region(original)

    corridor = data / 'regions' / 'onderweg' / 'highroad_walk.json'
    draft = json.loads(corridor.read_text(encoding='utf-8'))
    road = draft['rooms'][0]
    road['exits']['oost'] = 'missing_road_room'
    corridor.write_text(json.dumps(draft), encoding='utf-8')
    expect_error(data, 'highroad_walk.json', road['id'], 'missing_road_room')
    shutil.copy2(DATA_DIR / 'regions' / 'onderweg' / corridor.name, corridor)

    caravans = data / 'transport' / 'caravans.json'
    routes = json.loads(caravans.read_text(encoding='utf-8'))
    original_endpoint = routes['legs'][0]['endpoints'][1]
    routes['legs'][0]['endpoints'][1] = 'unknown_stop'
    caravans.write_text(json.dumps(routes), encoding='utf-8')
    expect_error(data, 'caravans.json', 'unknown_stop')
    routes['legs'][0]['endpoints'][1] = original_endpoint
    routes['legs'].append(deepcopy(routes['legs'][0]))
    caravans.write_text(json.dumps(routes), encoding='utf-8')
    expect_error(data, 'caravans.json', 'duplicate service')
    shutil.copy2(DATA_DIR / 'transport' / caravans.name, caravans)

    scenes = data / 'transport' / 'transit_scenes.json'
    draft_scenes = json.loads(scenes.read_text(encoding='utf-8'))
    draft_scenes['trade']['endpoints'][1] = 'fd_ls_stop'
    scenes.write_text(json.dumps(draft_scenes), encoding='utf-8')
    expect_error(data, 'transit_scenes.json', 'trade', 'no', 'service')

print('PASS: reproducible regional export, corridor and transport validation, and file-specific diagnostics')
