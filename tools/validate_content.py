#!/usr/bin/env python3
"""Check migrated content against the keys and templates its Python module uses."""
import ast
from pathlib import Path
import re
from string import Formatter
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from game.data.objects import read_records


ALLOW_LITERALS = {
    'quests/museum_visit': {
        'Stable quest and room IDs': ('museum:guided_visit', 'fd_wd_museum', 'fd_wd_memorial_gallery'),
        'Save-state keys, scenario IDs, error codes, evidence keys and profession ID': (
            'notice', 'request', 'museum_visit', 'room', 'complete', 'acceptedQuests', 'attempts',
            'draft', 'interview', 'geleerde', 'task', 'result', 'assessment_limits', 'scenario', 'failed_plan', 'plan',
            'errors', 'previewed', 'format_errors', 'first_try', 'verification', 'verified',
            'answer_mode', 'threshold_tested', 'interview_draft',
            's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 'time', 'threshold_missed', 'exception_missed',
            'threshold_strict', 'unknown_group', 'number', 'hour', 'size',
        ),
        'Content keys selected by the interview': (
            'interview_invalid_size', 'interview_invalid_booking', 'interview_hour_as_size',
            'interview_size_out_of_range', 'interview_same_group',
        ),
        'Commands, interview steps and answer normalization': (
            'onderzoek bezoekbord', 'onderzoek bord', 'praat ivo over groepsbezoek', 'praat ivo over groepsbezoeken',
            'start', 'lees', 'plan', 'antwoord', 'inleveren', 'booking', '', ' ', ',', '.,;:!?', '"\'“”‘’«»()…',
            'quest plan', 'quest antwoord', 'quest inleveren', 'NFC', 'NFD',
        ),
        'Size frame slot and the time words around an hour typed as a size (CR-I1-3)': ('{n}', 'om', 'uur', 'u'),
    },
}
# Content keys the code no longer uses, kept in the content file until the writer deletes them.
# A retired key may be present or absent, but the code must not use it. Remove an entry once
# the writer has deleted its keys. No save stores a content key, so old saves need none of them:
# the museum's free-text parser keys (retired by Ada's interview, docs/museum_interview_flow.md)
# can all be deleted. `feedback.result` and `feedback.assessment_limits` are in use again: the
# evidence of an old free-text draft handed in now (CR-I1-1).
RETIRED_KEYS = {
    'quests/museum_visit': {
        'texts': ('request', 'plan', 'plan_instructions'),
        'feedback': ('wrong_answer', 'format_unknown_group', 'proposal', 'need_draft', 'usage', 'format_general', 'format_unknown_number', 'format_unknown_time',
                     'format_unclear_time', 'format_unclear_evening', 'format_missing_time',
                     'format_missing_decision', 'format_same_group', 'format_conflict'),
        'answers': ('main', 'yes', 'yes_unless_no', 'yes_with', 'no', 'booking', 'also', 'both', 'morning',
                    'afternoon', 'unclear_time', 'unclear_evening', 'other_numbers', 'separators'),
    },
}
GROUPS = {'text': 'texts', 'feedback': 'feedback', 'answers': 'answers'}
REQUIRED = {'module', *GROUPS.values()}
OPTIONAL = {'quest_id', 'title', 'level', 'reward'}
# One piece of a format spec such as '<', '>5', '02d' or '.2f'. Python 3.12 splits a nested spec
# like f'{name:<{width}}' into constants '<' and '' around the nested field.
FORMAT_SPEC_PART = re.compile(r'(?:.?[<>=^])?[+\- ]?z?#?0?\d*[_,]?(?:\.\d*)?[bcdeEfFgGnosxX%]?', re.DOTALL)
AMOUNT_FIELDS = {'items': ('price', 'buyback'), 'transport': ('fare',), 'quests': ('reward',),
                 'wages': ('pay',), 'other': ('amount',)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def content_fields(entry):
    if isinstance(entry, dict):
        require(entry.keys() == {'text', 'register'} and entry['register'] == 'informeel',
                'expected text and register=informeel')
        entry = entry['text']
    require(isinstance(entry, str) and entry, 'expected nonempty text')
    fields = {field for _, field, _, _ in Formatter().parse(entry) if field is not None}
    require(all(field.isidentifier() for field in fields), 'template fields must be named')
    return fields


def content_uses(tree, allowed, economy, used):
    uses = {group: {} for group in GROUPS.values()}
    allowed_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                allowed_nodes.add(first.value)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {'amount', 'economy_amount'}:
            require(len(node.args) == 3 and not node.keywords
                    and all(isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args),
                    f'line {node.lineno}: use a literal economy section, key and field')
            section, key, field = (arg.value for arg in node.args)
            require(field in economy.get(section, {}).get(key, {}),
                    f'line {node.lineno}: missing economy entry {section}:{key}:{field}')
            used.add((section, key, field))
            allowed_nodes.update(node.args)
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'CONTENT'
                and node.func.attr in GROUPS):
            continue
        require(len(node.args) == 1 and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str), f'line {node.lineno}: use a literal content key')
        key = node.args[0]
        allowed_nodes.add(key)
        group = uses[GROUPS[node.func.attr]]
        fields = {kw.arg for kw in node.keywords}
        require(None not in fields and (key.value not in group or group[key.value] == fields),
                f'line {node.lineno}: inconsistent template arguments for {key.value}')
        group[key.value] = fields
    for node in ast.walk(tree):
        if isinstance(node, ast.FormattedValue) and node.format_spec is not None:
            allowed_nodes.update(part for part in ast.walk(node.format_spec)
                                 if isinstance(part, ast.Constant) and isinstance(part.value, str)
                                 and FORMAT_SPEC_PART.fullmatch(part.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value:
            require(node in allowed_nodes or node.value in allowed,
                    f'line {node.lineno}: inline string {node.value!r} is outside the allow-list')
    return uses


def validate_economy(economy):
    require(economy.keys() == AMOUNT_FIELDS.keys(), 'economy.json: invalid categories')
    for section, entries in economy.items():
        require(isinstance(entries, dict), f'{section}: expected economy entries')
        for key, entry in entries.items():
            context = f'{section}.{key}'
            require(isinstance(entry, dict), f'{context}: expected an object')
            require(entry.get('flow') in ('source', 'sink', 'both', 'parameter') and type(entry.get('repeatable')) is bool
                    and isinstance(entry.get('used_in'), str) and entry['used_in'],
                    f'{context}: missing flow, repeatable, or usage metadata')
            amounts = set(entry) & set(AMOUNT_FIELDS[section])
            require(bool(amounts) and all(type(entry[field]) is int and entry[field] >= 0 for field in amounts),
                    f'{context}: invalid or missing amount')


def validate_module(file, source, allowed, economy, used, retired=None):
    record = read_records(file) if file.is_file() else {group: {} for group in GROUPS.values()}
    if file.is_file():
        require(REQUIRED <= record.keys() <= REQUIRED | OPTIONAL,
                f'unknown or missing metadata: {sorted((REQUIRED - record.keys()) | (record.keys() - REQUIRED - OPTIONAL))}')
        require(record['module'] == source.stem, 'module name does not match the Python file')
        for key in OPTIONAL & record.keys():
            require(isinstance(record[key], str) and record[key], f'invalid {key}')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body
                   if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    uses_content = 'CONTENT' in assignments
    require(uses_content == file.is_file(), 'missing or unknown content file')
    if uses_content:
        require(ast.unparse(assignments['CONTENT']) == 'load_content(__name__)',
                'load content by module name in CONTENT')
    if 'quest_id' in record:
        require(isinstance(assignments.get('KEY'), ast.Constant) and assignments['KEY'].value == record['quest_id'],
                'quest_id does not match the code')
    for name in ('TITLE', 'LEVEL', 'REWARD'):
        binding = name.lower() if name != 'REWARD' else 'quest_reward()'
        uses_entry = ast.unparse(assignments.get(name, ast.Constant(None))) == f'CONTENT.{binding}'
        require(uses_entry == (name.lower() in record), f'{name} content has a missing or unused binding')
    uses = content_uses(tree, allowed, economy, used)
    for group, entries in uses.items():
        data = record[group]
        require(isinstance(data, dict), f'{group}: expected an object')
        old = set((retired or {}).get(group, ()))
        require(not old & entries.keys(), f'{group}: retired keys used by the code {sorted(old & entries.keys())}')
        data = {key: value for key, value in data.items() if key not in old}
        require(entries.keys() == data.keys(), f'{group}: missing or unused keys {sorted(entries.keys() ^ data.keys())}')
        for key, fields in entries.items():
            value = data[key]
            if group == 'answers':
                require(not fields and isinstance(value, list) and value
                        and (all(isinstance(answer, str) and answer for answer in value)
                             or all(type(answer) is int and answer >= 1 for answer in value)),
                        f'answers.{key}: expected a nonempty answer list')
            else:
                # Some exercises expose a literal cloze marker later filled by their own grader.
                if fields:
                    require(content_fields(value) == fields, f'{group}.{key}: template field mismatch')
                else:
                    require(isinstance(value, str) or isinstance(value, dict)
                            and value.keys() == {'text', 'register'} and isinstance(value['text'], str)
                            and value['register'] == 'informeel', f'{group}.{key}: invalid text')
    if ref := record.get('reward'):
        require(ref.startswith('economy:'), 'invalid reward reference')
        id_ = ref.removeprefix('economy:')
        reward = economy['quests'].get(id_)
        require(reward and reward.get('quest_stage') == record.get('quest_id'), f'missing or mismatched reward {ref}')
        used.add(('quests', id_, 'reward'))


def validate_data_amounts(game, economy, used):
    data = game / 'data'

    def check(value, group, field, location):
        require(isinstance(value, str) and value.startswith('economy:'),
                f'{location}: use an economy reference for {field}')
        key = value.removeprefix('economy:')
        require(field in economy[group].get(key, {}), f'{location}: missing {group}:{key}:{field}')
        used.add((group, key, field))

    for file in sorted((data / 'items').glob('*.json')):
        for key, item in read_records(file).items():
            for field in ('price', 'buyback'):
                if field in item:
                    check(item[field], 'items', field, f'{file.name}:{key}')
    for file, collection, field in (
        ('caravans.json', 'legs', 'price'),
        ('horses.json', 'legs', 'fare'),
        ('coastal_services.json', 'lines', 'fare'),
    ):
        path = data / 'transport' / file
        if path.is_file():
            for index, leg in enumerate(read_records(path)[collection], 1):
                check(leg.get(field), 'transport', 'fare', f'{file}:{index}')
    for filename, group, field, record_field in (
        ('narrative_cases.json', 'quests', 'reward', 'reward'),
        ('placements/loans.json', 'other', 'amount', 'deposit'),
    ):
        path = data / filename
        if path.is_file():
            for key, record in read_records(path).items():
                check(record.get(record_field), group, field, f'{filename}:{key}')


def validate(root=ROOT):
    game = root / 'game'
    content = game / 'content'
    exceptions = root / 'tools/content_exceptions.json'
    modules = {**ALLOW_LITERALS, **(read_records(exceptions) if exceptions.is_file() else {})}
    required_modules = {f'{folder}/{source.stem}' for folder in ('quests', 'story', 'language')
                        for source in (game / folder).glob('*.py') if source.stem != '__init__'}
    require(required_modules <= modules.keys(),
            f'Python modules missing from validation: {sorted(required_modules - modules.keys())}')
    expected = {content / (name + '.json') for name in modules
                if 'CONTENT = load_content(__name__)' in (game / (name + '.py')).read_text(encoding='utf-8')}
    actual = set(content.rglob('*.json'))
    require(actual == expected, 'missing or unknown content files: ' +
            ', '.join(str(path.relative_to(root)) for path in sorted(actual ^ expected)))
    economy = read_records(game / 'data/economy.json')
    validate_economy(economy)
    used = set()
    for name, reasons in modules.items():
        try:
            validate_module(content / (name + '.json'), game / (name + '.py'),
                            {value for group in reasons.values() for value in group}, economy, used,
                            RETIRED_KEYS.get(name))
        except (OSError, ValueError, SyntaxError) as error:
            raise ValueError(f'{name}: {error}') from error
    validate_data_amounts(game, economy, used)
    declared = {(section, key, field) for section, entries in economy.items()
                for key, entry in entries.items() for field in AMOUNT_FIELDS[section] if field in entry}
    require(used == declared, f'economy.json: unused amounts {sorted(declared - used)}')
    return len(expected)


if __name__ == '__main__':
    try:
        count = validate()
    except (ValueError, OSError) as exc:
        sys.exit(f'Content validation failed: {exc}')
    print(f'PASS: {count} migrated content module(s), templates, inline literals, and economy references.')
