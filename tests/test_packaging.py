"""pyproject.toml: version agrees with the world manifest, entry point resolves, __main__ exists."""
import importlib
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']
assert project['name'] == 'taalreiziger'
assert project.get('dependencies') == []
assert 'version' in project and 'version' not in project.get('dynamic', [])

release = json.loads((ROOT / 'resources/data/world_manifest.json').read_text(encoding='utf-8'))['game_release']
assert re.split(r'[-]', release, maxsplit=1)[0] == project['version'], (release, project['version'])

module_name, _, attribute = project['scripts']['taalreiziger'].partition(':')
assert module_name == 'taalreiziger.launcher' and attribute == 'main'     # dispatches `zijkolom` before importing the game
assert callable(getattr(importlib.import_module(module_name), attribute))

main_py = ROOT / 'src/taalreiziger/__main__.py'
assert main_py.is_file() and 'taalreiziger.launcher import main' in main_py.read_text(encoding='utf-8')

paths = importlib.import_module('taalreiziger.paths')
assert paths.PROJECT_ROOT == ROOT and paths.SAVES_DIR == ROOT / 'saves' and paths.REPORTS_DIR == ROOT / 'meldingen' and paths.SIDE_DIR == ROOT / 'zijkolom' and paths.CONTENT_DIR.is_dir()
print('PASS packaging: version, entry point, __main__, paths')
