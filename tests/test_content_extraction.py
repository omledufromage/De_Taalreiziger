"""Check the stored content snapshots, constant fingerprints and amounts, and the validator's rejections."""
from importlib import import_module
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import CONTENT_DIR, DATA_DIR, PACKAGE_REL, PROJECT_ROOT
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)

from taalreiziger.records.economy import amount, coin
from tools.validate_content import validate
from content_value_snapshot import content_hashes


def differences(old, new, path=''):
    """The keys (as a/b/c) where two JSON values differ, first few only."""
    if isinstance(old, dict) and isinstance(new, dict):
        found = []
        for key in sorted(set(old) | set(new)):
            if key not in old or key not in new:
                found.append(f'{path}{key} ({"added" if key in new else "removed"})')
            else:
                found.append(differences(old[key], new[key], f'{path}{key}/'))
        found = [item for item in found if item]
        return ', '.join(found[:5]) + (f' (+{len(found) - 5} more)' if len(found) > 5 else '')
    return '' if old == new else path.rstrip('/') or '(value)'


FIXTURES = ROOT / 'tests' / 'fixtures'
SNAPSHOT = json.loads((FIXTURES / 'content_snapshot.json').read_text(encoding='utf-8'))

for module_path, record in SNAPSHOT.items():
    module = import_module(module_path)
    for constant, old in record['constants'].items():
        current = getattr(module, constant)
        if isinstance(old, str):
            assert current.encode('utf-8') == old.encode('utf-8'), f'{module_path}: constant {constant} differs'
        else:
            assert current == old, f'{module_path}: constant {constant} differs'
    if 'answers' in record:
        assert module.ANSWERS == tuple(record['answers']), f'{module_path}: ANSWERS differ'
    if 'sources' in record:
        assert sorted(module.SOURCES) == record['sources'], f'{module_path}: SOURCES differ'
    current_content = CONTENT_DIR.joinpath(*module_path.split('.')[1:]).with_suffix('.json')
    stored = json.loads(current_content.read_text(encoding='utf-8'))
    assert stored == record['content'], f'{module_path}: content differs at ' + differences(record['content'], stored)


exported = json.loads((FIXTURES / 'exported_content_hashes.json').read_text(encoding='utf-8'))
current = content_hashes(ROOT)
for module, values in exported.items():
    for key, value in values.items():
        assert current[module][key] == value, f'{module}: exported hash of {key} differs'
amounts = json.loads((FIXTURES / 'economy_snapshot.json').read_text(encoding='utf-8'))
for reference, expected in amounts.items():
    category, identifier = reference.split(':', 1)
    key, field = identifier.rsplit(':', 1)
    if field == 'coin':        # the coin type of an entry (spec 03, section 7.1); amounts are values in copper
        entry_field = 'amount'
        if category == 'quests' and key.endswith(':reward'):     # quests:<id>:reward:coin
            key, entry_field = key.removesuffix(':reward'), 'reward'
        assert coin(category, key, entry_field) == expected, reference
    else:
        assert amount(category, key, field) == expected, reference


# The replay of a version-6 save made by the pre-extraction museum module
# (fixtures/museum_visit_before.py.txt) now lives in test_museum_visit_save_compat.py:
# the museum quest's behaviour changed on purpose (playtest 2026-12-01), so old and new
# output are no longer identical.


def rejects(root, message):
    try:
        validate(root)
    except ValueError as error:
        assert message in str(error), error
    else:
        raise AssertionError(f'Validator accepted {message}')


with TemporaryDirectory() as folder:
    root = Path(folder)
    paths = (PACKAGE_REL / 'quests/museum_visit.py', CONTENT_REL / 'quests/museum_visit.json', DATA_REL / 'economy.json')
    for name in paths:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    # Exercise isolated validation with the museum pilot's original single entry.
    money = root / DATA_REL / 'economy.json'
    data = json.loads(money.read_text(encoding='utf-8'))
    data = {key: {} for key in data} | {'quests': {'quest.museum_visit': data['quests']['quest.museum_visit']}}
    money.write_text(json.dumps(data), encoding='utf-8')
    assert validate(root) == 1
    py, content, money = (root / name for name in paths)
    original_data = content.read_text(encoding='utf-8')
    content.unlink()
    rejects(root, 'missing or unknown content files')
    for key in ('notice', 'unexpected'):
        data = json.loads(original_data)
        if key in data['texts']:
            del data['texts'][key]
        else:
            data['texts'][key] = 'Ongebruikte tekst.'
        content.write_text(json.dumps(data), encoding='utf-8')
        rejects(root, 'missing or unused keys')
    data = json.loads(original_data)
    data['feedback']['paid'] = '{other}'
    content.write_text(json.dumps(data), encoding='utf-8')
    rejects(root, 'template field mismatch')
    content.write_text(original_data, encoding='utf-8')
    amounts = json.loads(money.read_text(encoding='utf-8'))
    empty = {**amounts, 'quests': {}}
    money.write_text(json.dumps(empty), encoding='utf-8')
    rejects(root, 'missing or mismatched reward')
    money.write_text(json.dumps(amounts), encoding='utf-8')
    with py.open('a', encoding='utf-8') as file:
        file.write("\nprint('Deze tekst staat in Python.')\n")
    rejects(root, 'outside the allow-list')

print('PASS: identical UTF-8 content, answer lists, constant fingerprints and amounts, plus validator rejections')
