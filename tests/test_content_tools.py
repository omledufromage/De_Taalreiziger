"""The content validator on nested format specs, and loader errors for broken content files."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, DATA_DIR, PROJECT_ROOT
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)
CODE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)

import taalreiziger.content_loader  # noqa: E402
from taalreiziger.content_loader import ContentError, load_content, read_content  # noqa: E402
from tools.validate_content import RETIRED_KEYS, validate, validate_economy  # noqa: E402


def rejects(root, message):
    try:
        validate(root)
    except ValueError as error:
        assert message in str(error), error
    else:
        raise AssertionError(f'validator accepted: {message}')


# Validator: a migrated module with a nested format spec (shop_display) passes; on Python 3.12
# its AST holds the empty constant and '<' inside the format spec. Real Dutch is still caught.
with TemporaryDirectory() as folder:
    root = Path(folder)
    files = (CODE_REL / 'quests/museum_visit.py', CONTENT_REL / 'quests/museum_visit.json',
             CODE_REL / 'engine/shop_display.py', CONTENT_REL / 'engine/shop_display.json', DATA_REL / 'economy.json')
    for name in files:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, root / name)
    money = root / DATA_REL / 'economy.json'
    data = json.loads(money.read_text(encoding='utf-8'))
    money.write_text(json.dumps({key: {} for key in data} | {
        'quests': {'quest.museum_visit': data['quests']['quest.museum_visit']}}), encoding='utf-8')
    exceptions = json.loads((ROOT / 'tools/content_exceptions.json').read_text(encoding='utf-8'))
    (root / 'tools').mkdir()
    (root / 'tools/content_exceptions.json').write_text(
        json.dumps({'engine/shop_display': exceptions['engine/shop_display']}), encoding='utf-8')
    module = root / CODE_REL / 'engine/shop_display.py'
    original = module.read_text(encoding='utf-8')
    assert "f'{name:<{name_width}}'" in original
    assert validate(root) == 2

    # Positive: more nested and plain format specs, and an empty string, are not text.
    module.write_text(original + "\n\ndef widths(value, width, places):\n"
                      "    return f'{value:>{width}.{places}f}', f'{value:02d}', f'{value:^{width}}', ''\n",
                      encoding='utf-8')
    assert validate(root) == 2

    # Negative: Dutch in a plain string, in the literal part of an f-string, and in a format spec.
    for line in ("print('Deze tekst staat in Python.')",
                 "print(f'{seller} verkoopt vandaag niets.')",
                 "print(f'{seller:<{width}} kost te veel')",
                 "print(f'{moment:%d dagen}')"):
        module.write_text(original + '\n' + line + '\n', encoding='utf-8')
        rejects(root, 'outside the allow-list')
    module.write_text(original, encoding='utf-8')
    assert validate(root) == 2

    # Retired keys (RETIRED_KEYS): the museum's transitional keys may stay in the content file
    # or be deleted (the writer may already have deleted some), but the code may not use them again.
    museum_code = root / CODE_REL / 'quests/museum_visit.py'
    museum_content = root / CONTENT_REL / 'quests/museum_visit.json'
    code, data = museum_code.read_text(encoding='utf-8'), json.loads(museum_content.read_text(encoding='utf-8'))
    retired = RETIRED_KEYS['quests/museum_visit']
    assert retired == {
        'texts': ('request', 'plan', 'plan_instructions'),
        'feedback': ('wrong_answer', 'format_unknown_group', 'proposal', 'need_draft', 'usage', 'format_general',
                     'format_unknown_number', 'format_unknown_time',
                     'format_unclear_time', 'format_unclear_evening', 'format_missing_time', 'format_missing_decision',
                     'format_same_group', 'format_conflict'),
        'answers': ('main', 'yes', 'yes_unless_no', 'yes_with', 'no', 'booking', 'also', 'both', 'morning',
                    'afternoon', 'unclear_time', 'unclear_evening', 'other_numbers', 'separators')}
    full = json.loads(json.dumps(data))  # every retired key present
    trimmed = json.loads(json.dumps(data))  # every retired key absent
    for group, keys in retired.items():
        for key in keys:
            full[group].setdefault(key, [] if group == 'answers' else 'Oude tekst.')
            trimmed[group].pop(key, None)
    for version in (full, trimmed):
        museum_content.write_text(json.dumps(version, ensure_ascii=False), encoding='utf-8')
        assert validate(root) == 2
    museum_content.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    for group, key in (('answers', 'main'), ('feedback', 'format_unknown_group'), ('feedback', 'proposal'),
                       ('answers', 'separators')):
        museum_code.write_text(code + f"\nOLD = CONTENT.{group}('{key}')\n", encoding='utf-8')
        rejects(root, f"retired keys used by the code ['{key}']")
    museum_code.write_text(code, encoding='utf-8')
    data['texts']['unused'] = 'Ongebruikte tekst.'
    museum_content.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    rejects(root, "missing or unused keys ['unused']")


# Loader: a broken content file raises ContentError naming the file and the position.
with TemporaryDirectory() as folder:
    content = Path(folder) / CONTENT_REL
    (content / 'quests').mkdir(parents=True)
    broken = content / 'quests' / 'kapot.json'
    cases = (
        (b'{"module": "kapot",\n  "texts": {,}}', 'invalid JSON at line 2, column 13'),
        ('{"module": "kapot", "texts": {"a": "één"}}'.encode('latin-1'), 'not valid UTF-8 at byte'),
        (b'["geen object"]', 'expected an object'),
        (b'{"texts": {}, "texts": {}}', "duplicate key 'texts'"),
    )
    with patch.object(taalreiziger.content_loader, 'ROOT', content), patch.object(taalreiziger.content_loader, 'PROJECT_ROOT', Path(folder)):
        for raw, detail in cases:
            broken.write_bytes(raw)
            try:
                load_content('taalreiziger.quests.kapot')
            except ContentError as error:
                message = str(error)
                assert message.startswith(f'Content file {CONTENT_REL.as_posix()}/quests/kapot.json: '), message
                assert detail in message, message
                assert isinstance(error, ValueError)
            else:
                raise AssertionError(detail)
        broken.unlink()
        try:
            load_content('taalreiziger.quests.kapot')
        except ContentError as error:
            assert f'{CONTENT_REL.as_posix()}/quests/kapot.json: cannot be read' in str(error), error
        else:
            raise AssertionError('missing file accepted')
    # A file outside the game tree is named by its full path.
    outside = Path(folder) / 'los.json'
    outside.write_bytes(b'{')
    try:
        read_content(outside)
    except ContentError as error:
        assert str(outside) in str(error) and 'line 1, column 2' in str(error), error
    else:
        raise AssertionError('broken file accepted')

# The real content files all load.
for path in sorted((CONTENT_DIR).rglob('*.json')):
    assert isinstance(read_content(path), dict), path

# Economy checks (CR-E-4): rates, dock_cart quotes and the coin field.
import copy  # noqa: E402
real_economy = json.loads((DATA_DIR / 'economy.json').read_text(encoding='utf-8'))
validate_economy(real_economy)


def bad_economy(change, message):
    economy = copy.deepcopy(real_economy)
    change(economy)
    try:
        validate_economy(economy)
    except ValueError as error:
        assert message in str(error), (message, error)
    else:
        raise AssertionError(f'economy accepted: {message}')


bad_economy(lambda e: e['other']['coins.zilverstuk'].update(amount=0), 'coins.zilverstuk must be a positive integer')
bad_economy(lambda e: e['other']['coins.goudstuk'].update(amount=-5), 'invalid or missing amount')
bad_economy(lambda e: e['other']['coins.goudstuk'].update(amount=2.5), 'invalid or missing amount')
bad_economy(lambda e: e['other']['coins.goudstuk'].update(amount=10), 'zilverstuk must be below coins.goudstuk')
bad_economy(lambda e: e['other']['coins.goudstuk'].update(amount=5), 'zilverstuk must be below coins.goudstuk')
bad_economy(lambda e: e['other'].pop('dock_cart.quote.haast'), "missing ['dock_cart.quote.haast']")
bad_economy(lambda e: e['other']['dock_cart.quote.afhalen'].update(coin='zilver'), 'are copper')
bad_economy(lambda e: e['other']['dock_cart.budget'].update(coin='goud'), 'are copper')
bad_economy(lambda e: e['other']['reward_perks.shop_discount'].update(coin='zilver'), 'a percent entry has no coin type')

print('PASS: validator accepts format specs, catches inline Dutch and checks retired keys; loader names broken content files')
