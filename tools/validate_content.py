#!/usr/bin/env python3
"""Check migrated content against the keys and templates its Python module uses."""
import ast
import json
from pathlib import Path
import re
from string import Formatter
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger.paths import CONTENT_DIR, DATA_DIR, PACKAGE_DIR, PROJECT_ROOT
# Folders relative to a project root (the root may be a temporary copy): one place, taken from paths.py.
CODE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)
from taalreiziger.records.objects import read_records
from taalreiziger.engine import echo
from taalreiziger.engine.money import money, number, purse
from taalreiziger.language.numbers import parse_number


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
    'engine/foundation': {'texts': ('coin_label_one', 'coin_label_return')},   # coin_label is the money formatter now (spec 03 E3)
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
OPTIONAL = {'quest_id', 'title', 'level', 'reward', 'literal_numbers'}   # literal_numbers: {"12": "reason"} (spec 03, 9.1)
# One piece of a format spec such as '<', '>5', '02d' or '.2f'. Python 3.12 splits a nested spec
# like f'{name:<{width}}' into constants '<' and '' around the nested field.
FORMAT_SPEC_PART = re.compile(r'(?:.?[<>=^])?[+\- ]?z?#?0?\d*[_,]?(?:\.\d*)?[bcdeEfFgGnosxX%]?', re.DOTALL)
AMOUNT_FIELDS = {'items': ('price', 'buyback'), 'transport': ('fare',), 'quests': ('reward',),
                 'wages': ('pay',), 'other': ('amount',)}


# Keys the code already uses and falls back without, until the writer adds the text. The allowance ends by itself:
# once the key exists in the content file the validator asks for the entry to be removed here.
# Code reads such a key with `optional_text(CONTENT, key, fallback, **fields)` (src/taalreiziger/engine/pending_content.py) and keeps
# printing the old text meanwhile. One entry per key, removed (and the call replaced by CONTENT.text) when the key lands.
PENDING_KEYS = set()  # (module, group, key); empty now: every key the writer was to add has landed
# An existing text that the code already fills with a money amount (a template field) the text still has as a literal.
# `CONTENT.text(key, field=amount)` prints the old text unchanged; the entry is removed when the text uses every field.
PENDING_FIELDS = set()  # (module, group, key); empty now: every text uses the fields the code passes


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


def content_uses(tree, allowed, economy, used, optional=None, plain=None):
    uses = {group: {} for group in GROUPS.values()}
    allowed_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                allowed_nodes.add(first.value)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {'amount', 'economy_amount', 'economy_money'}:
            require(len(node.args) == 3 and not node.keywords
                    and all(isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args),
                    f'line {node.lineno}: use a literal economy section, key and field')
            section, key, field = (arg.value for arg in node.args)
            require(field in economy.get(section, {}).get(key, {}),
                    f'line {node.lineno}: missing economy entry {section}:{key}:{field}')
            used.add((section, key, field))
            allowed_nodes.update(node.args)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'optional_text':
            args = node.args
            require(2 <= len(args) <= 3 and isinstance(args[0], ast.Name) and args[0].id == 'CONTENT'
                    and isinstance(args[1], ast.Constant) and isinstance(args[1].value, str),
                    f'line {node.lineno}: use optional_text(CONTENT, "literal key", fallback)')
            allowed_nodes.update(arg for arg in args[1:] if isinstance(arg, ast.Constant) and isinstance(arg.value, str))
            fields = {kw.arg for kw in node.keywords}
            group = uses['texts']
            require(None not in fields and (args[1].value not in group or group[args[1].value] == fields),
                    f'line {node.lineno}: inconsistent template arguments for {args[1].value}')
            group[args[1].value] = fields
            if optional is not None:
                optional.add(args[1].value)
            continue
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'CONTENT'
                and node.func.attr in GROUPS):
            continue
        require(len(node.args) == 1 and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str), f'line {node.lineno}: use a literal content key')
        key = node.args[0]
        allowed_nodes.add(key)
        if plain is not None and GROUPS[node.func.attr] == 'texts':
            plain.add(key.value)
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
            require(entry.get('coin', 'koper') in ('koper', 'zilver', 'goud'), f'{context}: unknown coin type')
            require('coin' not in entry or entry.get('unit') != 'percent', f'{context}: a percent entry has no coin type')
    other = economy['other']
    rates = [other.get(f'coins.{name}', {}).get('amount') for name in ('zilverstuk', 'goudstuk')]
    for name, rate in zip(('zilverstuk', 'goudstuk'), rates):
        require(rate is None or (type(rate) is int and rate > 0), f'economy.json: coins.{name} must be a positive integer')
    require(None in rates or rates[0] < rates[1], 'economy.json: coins.zilverstuk must be below coins.goudstuk')
    if 'dock_cart.budget' in other:       # the puzzle's constraints (spec 03, section 7.3)
        names = ('afhalen', 'bezorgen', 'haast')
        missing = [f'dock_cart.quote.{n}' for n in names if f'dock_cart.quote.{n}' not in other]
        require(not missing, f'economy.json: dock_cart.budget needs the quotes, missing {missing}')
        require(all(other[key].get('coin', 'koper') == 'koper'
                    for key in ['dock_cart.budget'] + [f'dock_cart.quote.{n}' for n in names]),
                'economy.json: dock_cart quotes and budget are copper (no coin field)')
        quote = lambda name: other[f'dock_cart.quote.{name}']['amount']
        budget = other['dock_cart.budget']['amount']
        require(quote('afhalen') <= budget and quote('bezorgen') <= budget and quote('haast') > budget,
                'economy.json: dock_cart quote and budget constraints')


def validate_module(file, source, allowed, economy, used, retired=None):
    record = read_records(file) if file.is_file() else {group: {} for group in GROUPS.values()}
    if file.is_file():
        require(REQUIRED <= record.keys() <= REQUIRED | OPTIONAL,
                f'unknown or missing metadata: {sorted((REQUIRED - record.keys()) | (record.keys() - REQUIRED - OPTIONAL))}')
        require(record['module'] == source.stem, 'module name does not match the Python file')
        for key in (OPTIONAL - {'literal_numbers'}) & record.keys():
            require(isinstance(record[key], str) and record[key], f'invalid {key}')
        if 'literal_numbers' in record:
            numbers = record['literal_numbers']
            require(isinstance(numbers, dict) and numbers and all(isinstance(number, str) and number
                                                                  and isinstance(why, str) and why.strip()
                                                                  for number, why in numbers.items()),
                    'literal_numbers: expected {"number": "reason"} with a reason for every number')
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
    optional, plain = set(), set()
    uses = content_uses(tree, allowed, economy, used, optional, plain)
    for key in sorted(optional):
        require((source.stem, 'texts', key) in PENDING_KEYS,
                f'texts.{key}: optional_text is only for a key in PENDING_KEYS; the key is in the content file: use CONTENT.text')
    for module, group, key in sorted(PENDING_KEYS | PENDING_FIELDS):
        require(module != source.stem or key in uses[group],
                f'{group}.{key}: stale entry in PENDING_KEYS or PENDING_FIELDS: the code no longer uses the key')
    for group, entries in uses.items():
        data = record[group]
        require(isinstance(data, dict), f'{group}: expected an object')
        old = set((retired or {}).get(group, ()))
        require(not old & entries.keys(), f'{group}: retired keys used by the code {sorted(old & entries.keys())}')
        data = {key: value for key, value in data.items() if key not in old}
        listed = {key for key in entries if (source.stem, group, key) in PENDING_KEYS}
        # Only optional_text may reach an absent key; a plain lookup of it raises at runtime.
        pending = {key for key in listed if group == 'texts' and key not in plain}
        require(not listed & data.keys(), f'{group}: {sorted(listed & data.keys())} now exist: remove from PENDING_KEYS')
        require(entries.keys() - pending == data.keys(),
                f'{group}: missing or unused keys {sorted((entries.keys() - pending) ^ data.keys())}')
        for key, fields in entries.items():
            if key in pending:
                continue
            value = data[key]
            if group == 'answers':
                require(not fields and isinstance(value, list) and value
                        and (all(isinstance(answer, str) and answer for answer in value)
                             or all(type(answer) is int and answer >= 1 for answer in value)),
                        f'answers.{key}: expected a nonempty answer list')
            else:
                # Some exercises expose a literal cloze marker later filled by their own grader.
                if fields:
                    used_fields = content_fields(value)
                    if (source.stem, group, key) in PENDING_FIELDS:
                        require(used_fields < fields, f'{group}.{key}: the text now uses every field the code passes '
                                f'{sorted(fields)}: remove it from PENDING_FIELDS' if used_fields == fields
                                else f'{group}.{key}: template field mismatch')
                    else:
                        require(used_fields == fields, f'{group}.{key}: template field mismatch')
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


def validate_data_amounts(data, economy, used):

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


# --- narrated echo (docs/design/02-narrated-echo.md, 9.3) -------------------------------------------------------

# [R3] An item name that breaks the article rule (a capital `De`/`Het`, no article) is a report while
# resources/data/items/equipment.json still held the old names. The writer has lowered them: it is True now (set it back
# to False to see them as reports only; `--strict-names` forces it on).
ECHO_NAMES_ARE_ERRORS = True
ECHO_ITEM_FILES = ('trade.json', 'clothing.json', 'room_items.json', 'equipment.json')
ECHO_SECTIONS = {'_comment', 'person_titles', 'echo', 'item', 'item_group', 'reaction', 'status', 'messages'}
NUMBERS, PRONOUNS = ('sg', 'pl'), ('hem', 'ze', 'het')
NPC_PRONOUNS, NPC_REGISTERS = ('zij', 'hij'), ('je', 'u')
STATUS_KEYS = {'betaald': 'koop', 'ontvangen': 'verkoop'}
OPTIONAL_STATUS = {'over': 'left', 'leeg': None}      # printed after koop and verkoop when present: the money left
MESSAGE_KEYS = ('status', 'set', 'usage')
PERSON_PRONOUN_FIELDS = {'p_subj', 'P_subj', 'p_obj', 'p_poss'}
# Address forms in what a person says: je-forms must come from `{p:...|...}`, never typed (R5).
JE_FORMS = ('je', 'jij', 'jou', 'jouw', 'alsjeblieft')
U_FORMS = ('u', 'uw', 'alstublieft')
SPOKEN = re.compile(r'“[^”]*”')
# Typed values in the echo: the field name -> sample (the same as tools/echo_samples.py) and kind (spec 03, 3.3).
ECHO_TYPED = {'price': lambda: money(12, 'koper'), 'left': lambda: purse(0, 2, 15), 'count': lambda: number(2)}
ECHO_KINDS = {'price': ('money', 12, 'koper'), 'left': ('purse', None, None), 'count': ('number', None, None)}
COIN_WORDS = re.compile(r'\b(?:koperstuk|koperstukken|goudstuk|goudstukken|zilverstuk|zilverstukken|koper|goud|zilver|euro)\b|\d\s*(?:k|g|z)p?\b', re.IGNORECASE)
SENTENCE_BREAK = re.compile(r'[.!?][”"]?\s+\S')
PREPOSITION_HEAD = echo.head_noun


def bare_forms(text, forms):
    """The address forms in `forms` that appear as whole words (also `dank je`, `dank u`) in the spoken part."""
    spoken = ' '.join(SPOKEN.findall(echo.FIELD.sub(' ', text)))
    words = re.findall(r"[a-zA-ZÀ-ÿ]+", spoken.casefold())
    return sorted({word for word in words if word in forms})


def check_template(where, template, allowed, errors):
    """The field rules shared by every echo and reaction text; returns the set of field names used."""
    names = set()
    for name, argument in echo.parse_fields(template):
        names.add(name)
        if name not in echo.FIELDS:
            errors.append(f'{where}: unknown field {{{name}}}')
        elif name not in allowed:
            errors.append(f'{where}: field {{{name}}} is not available here')
        elif name in echo.AGREEMENT_FIELDS and echo.pair(argument) is None:
            errors.append(f'{where}: {{{name}:...}} needs exactly two forms ({{{name}:one|two}})')
        elif name in ECHO_TYPED and argument is not None:
            sample = ECHO_TYPED[name]()
            if '|' in argument:
                if echo.pair(argument) is None:
                    errors.append(f'{where}: {{{name}:...}} needs exactly two forms ({{{name}:one|two}})')
            elif argument not in FORM_SPECS:
                errors.append(f'{where}: {{{name}:{argument}}}: unknown form (cijfer, woord, beide, kort or an agreement pair)')
            elif echo.typed_value(sample, argument) is None:
                errors.append(f'{where}: {{{name}:{argument}}}: the form cannot print a {type(sample).__name__}')
        elif name not in echo.AGREEMENT_FIELDS and name not in ECHO_TYPED and argument is not None:
            errors.append(f'{where}: field {{{name}}} takes no argument')
    if echo.ambiguous_agreement(names):
        errors.append(f'{where}: {{item_een}} with {{item}}, {{Item}} or {{item_deze}} and {{n:...}} (ambiguous agreement)')
    if '{' in echo.FIELD.sub('', template) or '}' in echo.FIELD.sub('', template):
        errors.append(f'{where}: stray brace in the text')
    if COIN_WORDS.search(echo.FIELD.sub('', template)):
        errors.append(f'{where}: money in the text; use {{price}}')
    errors += [f'{where}: {problem}' for problem in one_form_problems(template, {n: k for n, k in ECHO_KINDS.items()})]
    return names


def lines_of(node):
    """(position, template, tags) of each entry; an unusable entry gives template None."""
    for position, entry in enumerate(node if isinstance(node, list) else (), 1):
        tags = entry.get('tags') if isinstance(entry, dict) else None
        yield position, echo.variant_text(entry), tags


def sample_check(where, templates, with_people, limit, errors):
    """No two variants identical after filling, and the length limit, over the sample set."""
    from tools.echo_samples import SAMPLE_COUNT, SAMPLE_ITEMS, SAMPLE_LEFT, SAMPLE_PEOPLE, SAMPLE_PRICE

    for item_name, item in SAMPLE_ITEMS.items():
        for person_name, person in (SAMPLE_PEOPLE if with_people else {'-': None}).items():
            seen = {}
            for position, template in enumerate(templates, 1):
                text = template and echo.fill(template, item, person, {'price': SAMPLE_PRICE, 'left': SAMPLE_LEFT, 'count': SAMPLE_COUNT})
                if not text:
                    continue
                context = f'{where} #{position} ({item_name}{"/" + person_name if person else ""})'
                if len(text) > limit:
                    errors.append(f'{context}: {len(text)} characters after filling (limit {limit}): {text}')
                if text in seen:
                    errors.append(f'{context}: same text as #{seen[text]} after filling: {text}')
                seen.setdefault(text, position)


def validate_echo_content(data, catalog, errors, reports):
    unknown = set(data) - ECHO_SECTIONS
    if unknown:
        errors.append(f'echo.json: unknown sections {sorted(unknown)}')
    titles = data.get('person_titles', [])
    if not (isinstance(titles, list) and all(isinstance(t, str) and t and t == t.lower() and t.count(' ') <= 1
                                              and all(t.split(' '))
                                              for t in titles)):
        errors.append('echo.json: person_titles must be a list of lower-case words or word pairs (one or two words, one space)')
    sections = {name: data.get(name, {}) for name in ('echo', 'item', 'item_group', 'reaction', 'status', 'messages')}
    for name, node in sections.items():
        if not isinstance(node, dict):
            errors.append(f'echo.json: {name} must be an object')
            sections[name] = {}
    item_fields = echo.ITEM_FIELDS | {'n'}

    def action_fields(action):
        person_action = echo.ACTIONS[action][1]
        allowed = set(item_fields)
        if person_action or action in ('koop', 'verkoop'):
            allowed |= echo.PERSON_FIELDS | {'p'}
        if action in ('koop', 'verkoop'):
            allowed.add('price')
        return allowed

    def check_action(where, action, node, minimum=0, need_safe=False):
        """The rules of one list of echo variants, the same for the generic action, an item's own variants and a
        group's. `minimum` and the safe variant are only asked of the generic list (the others fall back to it)."""
        person_action = echo.ACTIONS[action][1]
        allowed = action_fields(action)
        entries = list(lines_of(node))
        if len(entries) < minimum:
            errors.append(f'{where}: {len(entries)} variants, at least {minimum} needed')
        safe = False
        for position, template, tags in entries:
            if template is None:
                errors.append(f'{where} #{position}: not a usable variant')
                continue
            if tags is not None and not (isinstance(tags, list) and all(isinstance(t, str) for t in tags)):
                errors.append(f'{where} #{position}: tags must be a list of strings')
            names = check_template(f'{where} #{position}', template, allowed, errors)
            if names <= echo.SAFE_FIELDS and (not person_action or template.lstrip().startswith('{Person}')):
                safe = True
            if not re.search(r'[.]$', template.strip()):
                errors.append(f'{where} #{position}: an echo ends with a period')
            if SENTENCE_BREAK.search(template):
                errors.append(f'{where} #{position}: an echo is one sentence')
        if need_safe and entries and not safe:
            errors.append(f'{where}: no safe variant (only {{item}}, {{Item}}, {{price}}'
                          + (' and {Person}' if person_action else '') + ' as fields)')
        sample_check(where, [t for _, t, _ in entries], person_action or action in ('koop', 'verkoop'),
                     echo.MAX_ECHO_CHARS, errors)

    for action, node in sections['echo'].items():
        if action not in echo.ACTIONS:
            errors.append(f'echo.{action}: unknown action (known: {", ".join(echo.ACTIONS)})')
            continue
        check_action(f'echo.{action}', action, node, echo.ACTIONS[action][0], True)
    for item_id, actions in sections['item'].items():
        if item_id not in catalog:
            errors.append(f'item.{item_id}: no such item')
        for action, node in (actions.items() if isinstance(actions, dict) else ()):
            if action not in echo.ACTIONS:
                errors.append(f'item.{item_id}.{action}: unknown action')
                continue
            check_action(f'item.{item_id}.{action}', action, node)
    claimed = {}
    for name, group in sections['item_group'].items():
        members = group.get('items') if isinstance(group, dict) else None
        if not (isinstance(members, list) and members and all(isinstance(m, str) for m in members)):
            errors.append(f'item_group.{name}: "items" must be a non-empty list of item ids')
            continue
        for member in members:
            if member not in catalog:
                errors.append(f'item_group.{name}: {member}: no such item')
        for action, node in group.items():
            if action == 'items':
                continue
            if action not in echo.ACTIONS:
                errors.append(f'item_group.{name}.{action}: unknown action')
                continue
            check_action(f'item_group.{name}.{action}', action, node)
            for member in members:
                if (member, action) in claimed and claimed[member, action] != name:
                    errors.append(f'item_group.{name}.{action}: {member} is also in item_group.{claimed[member, action]}')
                claimed.setdefault((member, action), name)
                if sections['item'].get(member, {}).get(action):
                    reports.append(f'item_group.{name}.{action}: {member} has its own item.{member}.{action}, which wins')
    reaction_allowed = set(item_fields) | echo.PERSON_FIELDS | {'p'}
    for event in echo.EVENTS:
        pools = sections['reaction'].get(event, {})
        for manner in echo.MANNERS:
            if manner not in pools and sections['reaction']:  # [R14] a new event needs all four manners
                errors.append(f'reaction.{event}.{manner}: no pool (every event needs a pool for every manner)')
    for event, pools in sections['reaction'].items():
        if event not in echo.EVENTS:
            errors.append(f'reaction.{event}: unknown event (known: {", ".join(echo.EVENTS)})')
        if not isinstance(pools, dict):
            errors.append(f'reaction.{event}: must be an object with one pool per manner')
        for name, node in (pools.items() if isinstance(pools, dict) else ()):
            if name.removesuffix('.bekend') not in echo.MANNERS:
                errors.append(f'reaction.{event}.{name}: unknown manner (known: {", ".join(echo.MANNERS)})')
            where = f'reaction.{event}.{name}'
            entries = list(lines_of(node))
            if len(entries) < echo.REACTION_MIN:
                errors.append(f'{where}: {len(entries)} variants, at least {echo.REACTION_MIN} needed')
            independent = False
            for position, template, tags in entries:
                if template is None:
                    errors.append(f'{where} #{position}: not a usable variant')
                    continue
                if tags is not None and not (isinstance(tags, list) and all(isinstance(t, str) for t in tags)):
                    errors.append(f'{where} #{position}: tags must be a list of strings')
                names = check_template(f'{where} #{position}', template, reaction_allowed, errors)
                if not names & ({'p'} | PERSON_PRONOUN_FIELDS):
                    independent = True
                for form in bare_forms(template, JE_FORMS + U_FORMS):
                    errors.append(f'{where} #{position}: bare address form "{form}"; use {{p:...|...}}')
            if entries and not independent:
                errors.append(f'{where}: no variant without {{p:...}} and the pronoun fields')
            sample_check(where, [t for _, t, _ in entries], True, echo.MAX_REACTION_CHARS, errors)
    for key, action in STATUS_KEYS.items():
        template = sections['status'].get(key)
        if action in sections['echo'] and template is None:
            errors.append(f'status.{key}: missing (echo.{action} needs it for the price line)')
        if template is not None:
            names = check_template(f'status.{key}', template, {'price'}, errors) if isinstance(template, str) else set()
            if 'price' not in names:
                errors.append(f'status.{key}: must contain {{price}}')
    for key, field in OPTIONAL_STATUS.items():
        template = sections['status'].get(key)
        if template is not None:
            names = check_template(f'status.{key}', template, {field or 'left'}, errors) if isinstance(template, str) else set()
            if field and field not in names:
                errors.append(f'status.{key}: must contain {{{field}}}')
    for key in sections['status']:
        if key not in STATUS_KEYS and key not in OPTIONAL_STATUS:
            errors.append(f'status.{key}: unknown status key (known: {", ".join((*STATUS_KEYS, *OPTIONAL_STATUS))})')
    for key in MESSAGE_KEYS:
        if key not in sections['messages'] and sections['messages'] != {}:
            reports.append(f'messages.{key}: missing (the vertelling command prints nothing for it)')
    for key, text in sections['messages'].items():
        if key not in MESSAGE_KEYS:
            errors.append(f'messages.{key}: unknown message key (known: {", ".join(MESSAGE_KEYS)})')
        elif not isinstance(text, str):
            errors.append(f'messages.{key}: must be a text')
        else:
            for field in re.findall(r'\{[^{}]*\}|[{}]', text):
                if field != '{mode}':
                    errors.append(f'messages.{key}: only {{mode}} is available (found "{field}")')
    if not sections['messages'] and data:
        reports.append('messages: missing (the vertelling command prints nothing)')


def validate_echo_data(root, titles, errors, reports, strict_names):
    """Item and NPC data read by the echo (9.3): values, article and lexicon agreement, [R2]-[R6]."""
    data = root / DATA_REL
    lexicon = read_records(data / 'noun_lexicon.json') if (data / 'noun_lexicon.json').is_file() else {}
    names = errors if strict_names else reports
    missing = {}
    for filename in ECHO_ITEM_FILES:
        path = data / 'items' / filename
        if not path.is_file():
            continue
        equipment = filename == 'equipment.json'
        for key, item in read_records(path).items():
            where, nl = f'{filename}:{key}', item['nl']
            proper = item.get('proper')
            if 'proper' in item and proper is not True:
                errors.append(f'{where}: proper must be true when present')
            article = re.match(r'(de|het) (\S.*)$', nl)
            if not proper and not article:
                names.append(f'{where}: [R3] name "{nl}" needs a lower-case article (de/het) or "proper": true')
            elif proper and re.match(r'(De|Het) ', nl):
                names.append(f'{where}: [R3] proper name "{nl}" must store its article in lower case')
            elif proper and not article and not nl[:1].isupper():
                errors.append(f'{where}: a proper name without an article starts with a capital: "{nl}"')
            if article and not proper:
                bare = article.group(2)
                entry = lexicon.get(echo.head_noun(bare))
                if entry and entry.get('article') not in (article.group(1),) \
                        and entry.get('alternativeArticle') != article.group(1) and not entry.get('contextRequired'):
                    errors.append(f'{where}: article "{article.group(1)}" of "{nl}" disagrees with the lexicon '
                                  f'("{echo.head_noun(bare)}" is {entry.get("article")})')
            number, countable, pronoun = item.get('number'), item.get('countable'), item.get('pronoun')
            if number is not None and number not in NUMBERS:
                errors.append(f'{where}: number must be sg or pl')
            if countable is not None and not isinstance(countable, bool):
                errors.append(f'{where}: countable must be true or false')
            if pronoun is not None and pronoun not in PRONOUNS:
                errors.append(f'{where}: pronoun must be hem, ze or het')
            if pronoun == 'het' and (not article or article.group(1) != 'het' or number == 'pl'):
                errors.append(f'{where}: pronoun het only for a singular het-name')
            if number == 'pl' and pronoun not in (None, 'ze'):
                errors.append(f'{where}: a plural item takes pronoun ze')
            if article and article.group(1) == 'het' and number == 'pl':
                errors.append(f'{where}: a het-name is singular')
            if 'indef' in item and not (isinstance(item['indef'], str) and item['indef'].strip()):
                errors.append(f'{where}: indef must be a non-empty text')
            if 'indef_number' in item:
                if item['indef_number'] not in NUMBERS:
                    errors.append(f'{where}: [R2] indef_number must be sg or pl')
                if 'indef' not in item:
                    errors.append(f'{where}: [R2] indef_number only together with indef')
            if article and article.group(1) == 'het' and 'indef' not in item and not proper and countable is not False:
                words = article.group(2).split()
                if len(words) > 1 and words[0].endswith('e'):
                    text = (f'{where}: [R6] "{nl}" is a het-name with an inflected adjective: add indef '
                            f'(een + the adjective without -e)')
                    if countable is True:
                        errors.append(text)
                    else:        # countable unknown: {item_een} stays off, so no wrong Dutch is possible yet
                        reports.append(text + ' (countable unknown: {item_een} stays off)')
            if not equipment and (number is None or pronoun is None):
                missing.setdefault(filename, []).append(key)
    for filename, keys in missing.items():
        command = 'neem' if filename == 'room_items.json' else 'koop/verkoop/leg in rugzak'
        reports.append(f'{filename}: {len(keys)} item(s) without number or pronoun ({command}); '
                       f'first: {", ".join(keys[:5])}')
    # people
    world = read_records(data / 'world_export.json') if (data / 'world_export.json').is_file() else {}
    people = {r['id']: r for r in world.get('rooms', ()) if r.get('npc')}
    for path in sorted((data / 'npcs').glob('*.json')) if (data / 'npcs').is_dir() else ():
        people.update({f'npcs/{key}': record for key, record in read_records(path).items()})
    shops = data / 'placements/shops.json'
    markets = set(read_records(shops).get('markets', ())) if shops.is_file() else set()
    reachable = markets | {'fd_nw_guild'}
    no_pronoun, unknown_person = [], []
    for ident, record in people.items():
        where = f'{ident} ({record["npc"]})'
        for field, allowed in (('npc_pronoun', NPC_PRONOUNS), ('npc_register', NPC_REGISTERS),
                               ('npc_manner', echo.MANNERS)):
            if field in record and record[field] not in allowed:
                errors.append(f'{where}: {field} must be one of {", ".join(allowed)}')
        short = record.get('npc_short_name')
        if 'npc_short_name' in record:
            if not (isinstance(short, str) and short.strip()):
                errors.append(f'{where}: npc_short_name must be a non-empty text')
            elif short.split()[0].casefold() in titles and short.split()[0][:1].isupper():
                errors.append(f'{where}: npc_short_name "{short}" starts with a capitalised title')
        for event, texts in (record.get('npc_reactions') or {}).items():
            check_npc_reactions(where, record, event, texts, errors, reports)
        if ident in reachable:
            if 'npc_pronoun' not in record:
                no_pronoun.append(record['npc'])
            if echo.Person(record).person() is None:
                unknown_person.append(record['npc'])
    if no_pronoun:
        reports.append(f'NPCs behind an echoing command without npc_pronoun: {len(no_pronoun)}; '
                       f'first: {", ".join(no_pronoun[:5])}')
    if unknown_person:
        reports.append(f'[R4] NPCs behind an echoing command whose {{person}} is unknown (add npc_short_name or a '
                       f'person_titles word): {len(unknown_person)}; first: {", ".join(unknown_person[:5])}')


def check_npc_reactions(where, record, event, texts, errors, reports):
    if event not in echo.EVENTS:
        errors.append(f'{where}: npc_reactions.{event}: unknown event')
        return
    register = record.get('npc_register')
    entries = list(lines_of(texts))
    if len(entries) < echo.REACTION_MIN:  # [R14] the same minimum as a generic pool
        errors.append(f'{where}: npc_reactions.{event}: {len(entries)} variants, at least {echo.REACTION_MIN} needed')
    for position, template, tags in entries:
        context = f'{where}: npc_reactions.{event} #{position}'
        if template is None:
            errors.append(f'{context}: not a usable variant')
            continue
        if tags is not None and not (isinstance(tags, list) and all(isinstance(t, str) for t in tags)):
            errors.append(f'{context}: tags must be a list of strings')
        check_template(context, template, echo.ITEM_FIELDS | echo.PERSON_FIELDS | {'n', 'p'}, errors)
        je_forms, u_forms = bare_forms(template, JE_FORMS), bare_forms(template, U_FORMS)
        if je_forms or u_forms:
            if register is None:
                reports.append(f'{context}: bare address form without npc_register')
            elif (register == 'je' and u_forms) or (register == 'u' and je_forms):
                errors.append(f'{context}: address form does not match npc_register "{register}"')
    sample_check(f'{where}: npc_reactions.{event}', [t for _, t, _ in entries], True, echo.MAX_REACTION_CHARS, errors)


def validate_echo(root=ROOT, *, strict_names=None):
    """Return (errors, reports) for the narrated-echo content and data under `root`."""
    strict_names = ECHO_NAMES_ARE_ERRORS if strict_names is None else strict_names
    errors, reports = [], []
    catalog = {}
    for filename in ECHO_ITEM_FILES:
        path = root / DATA_REL / 'items' / filename
        if path.is_file():
            catalog.update(read_records(path))
    file = root / CONTENT_REL / 'engine/echo.json'
    data = {}
    if file.is_file():
        try:
            data = json.loads(file.read_text(encoding='utf-8'), object_pairs_hook=dict)
        except (OSError, ValueError) as error:
            errors.append(f'echo.json: {error}')
        if not isinstance(data, dict):
            errors.append('echo.json: expected an object')
            data = {}
    else:
        reports.append(f'{CONTENT_REL.as_posix()}/engine/echo.json does not exist yet: the echo is off')
    echo.use_content(data)
    try:
        if data:
            validate_echo_content(data, catalog, errors, reports)
        validate_echo_data(root, {str(t).casefold() for t in data.get('person_titles', ()) if isinstance(t, str)},
                           errors, reports, strict_names)
    finally:
        echo.use_content(None)
    return errors, reports


# --- quests whose content the code parses (TODO 9) ---------------------------------------------------------------------

def quest_content_problems():
    """Content the code reads by pattern or by plan, which the key and template checks cannot see."""
    import re
    from taalreiziger.language.answer_quality import normalize
    from taalreiziger.engine import answer_fields
    from taalreiziger.quests import dock_cart, harbor_order

    problems = []
    try:
        pattern = re.compile(harbor_order.CONTENT.text('perform_match'))
    except re.error as error:
        problems.append(f'harbor_order: perform_match does not compile: {error}')
    else:
        if pattern.groups != 4:
            problems.append(f'harbor_order: perform_match has {pattern.groups} groups; the code reads 4 (choice, count, item, total)')
        else:
            # `katoenen doeken` is the form the order uses (two cloths); a singular or plural spelling of the item may read.
            problems += [f'harbor_order: perform_match does not read an order for {choice} with count {count}'
                         for choice, (item, _, _) in harbor_order.ORDERS.items() for count in harbor_order.COUNTS
                         if not any(harbor_order.read_order(f'bestel {choice} {count} {form} 10')
                                    for form in (item, item + 'en'))]
    answers = [normalize(answer) for answer in dock_cart.CONTENT.answers('main')]
    problems += [f'dock_cart: answer {answer!r} names no plan (it must start with one of {sorted(dock_cart.PLAN_STEMS.values())})'
                 for answer in answers if dock_cart.plan_of(answer) is None]
    expanded = [normalize(answer) for template in dock_cart.CONTENT.answers('main')
                for answer in answer_fields.expand((template,), **dock_cart.ANSWER_FIELDS)]   # the fields as the game fills them
    for plan, (price, hour, _) in dock_cart.PLANS.items():
        own = [answer.split() for answer in expanded if dock_cart.plan_of(answer) == plan]
        problems += [f'dock_cart: no accepted answer for plan {plan!r}'] if not own else []
        problems += ([f'dock_cart: no accepted answer for plan {plan!r} gives its registry price {price}']
                     if own and not any(str(price) in words for words in own) else [])
    return problems


COIN_NOUN = re.compile(r'(?:koperstuk|zilverstuk|goudstuk)(?:ken)?', re.IGNORECASE)
COIN_SYMBOL = re.compile(r'(?:ks|zs|gs)', re.IGNORECASE)
DIGITS_TOKEN = re.compile(r'\d[\d.,]*')
GLUED_SYMBOL = re.compile(r'(\d[\d.,]*)(?:ks|zs|gs)', re.IGNORECASE)
TOKEN_EDGE = '.,;:!?()"\'\u201c\u201d\u2018\u2019'
TIME_BEFORE, TIME_AFTER = ('half', 'kwart'), ('uur', 'u')      # "half twaalf", "twaalf uur": a time, not an amount


def is_count_token(token):
    """True for digits or a number word (anything numbers.parse_number reads), also 'een' and 'één'."""
    return bool(DIGITS_TOKEN.fullmatch(token)) or parse_number(token) is not None


def coin_phrases(text, symbols):
    """Typed amounts in a text: a number (digits or words, found with parse_number, one or two words) directly before a
    coin noun, and with `symbols` also before ks/zs/gs. Returns (nouns, symbols) lists of the phrases as written."""
    tokens = [token.strip(TOKEN_EDGE) for token in FIELD_ANY.sub(' ', text).split()]
    nouns, shorts = [], []
    for i, token in enumerate(tokens):
        is_noun, is_symbol = bool(COIN_NOUN.fullmatch(token)), bool(COIN_SYMBOL.fullmatch(token))
        if symbols and GLUED_SYMBOL.fullmatch(token):
            shorts.append(token)
        if not (is_noun or (symbols and is_symbol)) or i == 0:
            continue
        before = tokens[i - 1]
        if i >= 2 and (parse_number(tokens[i - 2] + before) is not None or parse_number(tokens[i - 2] + ' ' + before) is not None):
            before = tokens[i - 2] + ' ' + before
        elif not is_count_token(before):
            continue
        (nouns if is_noun else shorts).append(f'{before} {token}')
    return nouns, shorts


def money_literals(text):
    """The numbers written out before a coin noun (not a symbol) in a text."""
    return coin_phrases(text, False)[0]


def money_literal_reports(content_dir):
    """Reports (not errors): a number written out next to a coin word in a text, feedback line or accepted answer.
    An amount that is in resources/data/economy.json must be a template field (COORDINATION.md, hand-offs)."""
    reports = []
    for file in sorted(content_dir.rglob('*.json')):
        record = read_records(file)
        for group in GROUPS.values():
            for key, entry in (record.get(group) or {}).items():
                for text in (entry if isinstance(entry, list) else [entry]):
                    text = text.get('text') if isinstance(text, dict) else text
                    if isinstance(text, str) and (found := money_literals(text)):
                        reports.append(f'{file.relative_to(content_dir).with_suffix("")}: {group}.{key}: money literal {found}')
    return reports


# --- money and number forms in module texts (spec 03, section 9.1) -----------------------------------------------------

# The "report for now" rules (typed amounts with a coin noun or symbol in texts and answers, typed economy amounts in
# answers, legacy `{x} koperstukken`) are reports until the writer's migration is done (the D2 worklist). Set this to True
# then: every one of them becomes an error. The rules that are always errors do not depend on it.
TYPED_AMOUNTS_ARE_ERRORS = False

FORM_SPECS = {'cijfer', 'woord', 'beide', 'kort', 'Cijfer', 'Woord', 'Beide'}
FIELD_ANY = re.compile(r'\{([A-Za-z_]\w*)(?::([^{}]*))?\}')
LEGACY_AMOUNT = re.compile(r'\{([A-Za-z_]\w*)\}\s+(koperstuk(?:ken)?|zilverstuk(?:ken)?|goudstuk(?:ken)?)\b', re.IGNORECASE)
MONEY_SYMBOL = re.compile(r'\b(\d[\d.,]*)[\s ]*(?:ks|zs|gs)\b'
                          r'|\b([A-Za-zéÉëËïÏ]+)[\s ]+(?:ks|zs|gs)\b', re.IGNORECASE)
# Field types a module cannot show to the validator (a value built in a function): module -> {field: kind}, kind one of
# money, purse, number, int. Empty: the validator reads the types from the module's own calls (see field_kinds).
FIELD_KINDS = {
    'engine/money': {'handed': 'purse', 'change': 'purse'},         # change_line: built in announce_change
    'engine/shop_display': {'price': 'money'},                     # the price column: money from the shop data
    'engine/bank': {'given': 'money', 'got': 'money', 'have': 'money', 'lower': 'money', 'upper': 'money', 'purse': 'purse'},
    'engine/numbers_help': {'value': 'money', 'copper': 'money'},  # coin lines: money built from the rates in _coin_rows
}
# Answer lists that are frames with a slot the module reads itself (not an amount the answer loader expands): module -> slots.
ANSWER_FRAME_SLOTS = {'quests/museum_visit': {'n'}}      # 'groep van {n}': the group size, read by framed_number


def literal_ref(node, names, economy, depth=0):
    """(kind, count, coin) for a node the validator can read: an economy lookup with literal arguments (possibly through a
    module-level name), or a typed constructor (money, purse, number; count and coin only when they are literals);
    None when the value is not visible."""
    if isinstance(node, ast.Name) and node.id in names and depth < 3:
        return literal_ref(names[node.id], names, economy, depth + 1)
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) and node.slice.value == 'reward_money':
        return ('money', None, None)          # CONTRACT['reward_money'], brief['reward_money']: a Money in its registry coin
    if isinstance(node, ast.Attribute) and node.attr == 'reward_money':
        return ('money', None, None)          # stage.reward_money
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
    owner = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else None
    if name in ('economy_money', 'economy_amount') or (owner == 'economy' and name in ('money', 'amount')):
        args = [arg.value for arg in node.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str)]
        if len(args) != 3 or len(node.args) != 3:
            return None
        section, key, field = args
        entry = economy.get(section, {}).get(key, {})
        if not isinstance(entry.get(field), int):
            return None
        coin = entry.get('coin', 'koper')
        if name in ('economy_money', 'money'):
            return ('money', entry[field], coin)
        rate = 1 if coin == 'koper' else economy['other'].get(f'coins.{coin}stuk', {}).get('amount', 1)
        return ('int', entry[field] * rate, 'koper')
    inner = func.value.attr if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Attribute) else None
    if name in ('quest_reward_money', 'reward_money'):
        return ('money', None, None)
    if name == 'money' and owner != 'economy':
        literals = [arg.value for arg in node.args if isinstance(arg, ast.Constant)]
        return ('money', literals[0], literals[1]) if len(literals) == 2 and type(literals[0]) is int else ('money', None, None)
    if name == 'purse' or (name == 'of' and inner == 'purse'):
        return ('purse', None, None)
    if name == 'number' and owner in (None, 'money_format', 'money'):
        return ('number', None, None)
    return None


def module_names(tree):
    return {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}


def field_kinds(tree, module, economy):
    """{group: {key: {field: (kind, count, coin)}}} for the fields the module passes to a text and the validator can type."""
    names, kinds = module_names(tree), {'texts': {}, 'feedback': {}}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == 'CONTENT' \
                and func.attr in ('text', 'feedback') and node.args and isinstance(node.args[0], ast.Constant):
            group, key = GROUPS[func.attr], node.args[0].value
        elif isinstance(func, ast.Name) and func.id == 'optional_text' and len(node.args) > 1 \
                and isinstance(node.args[1], ast.Constant):
            group, key = 'texts', node.args[1].value
        else:
            continue
        found = kinds[group].setdefault(key, {})
        for keyword in node.keywords:
            if keyword.arg and (info := literal_ref(keyword.value, names, economy)):
                found.setdefault(keyword.arg, info)
    for field, kind in FIELD_KINDS.get(module, {}).items():
        for group in kinds.values():
            for found in group.values():
                found[field] = (kind, None, None)
    return kinds


def economy_counts(tree, economy):
    """The counts of the economy amounts the module reads, by value; quest rewards are left out (an answer is a price,
    a deposit, a quote, never the reward the quest pays)."""
    names, counts = module_names(tree), set()
    for node in ast.walk(tree):
        info = literal_ref(node, names, economy) if isinstance(node, ast.Call) else None
        if info and info[0] in ('money', 'int') and info[1] is not None and not (
                node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == 'quests'):
            counts.add(info[1])
    return counts


class _Anything:
    """A field the validator cannot type: it prints for every form."""
    def __format__(self, spec):
        return 'x'

    def __str__(self):
        return 'x'


class _Samples(dict):
    def __missing__(self, key):
        return _Anything()


def sample_value(info):
    kind, count, coin = info
    if kind == 'money':
        return money(12 if count is None else count, coin or 'koper')
    return {'purse': lambda: purse(3, 2, 15), 'number': lambda: number(2), 'int': lambda: count}[kind]()


def one_form_problems(text, kinds):
    """Rule 4 of spec 03, 3.2: one form per text, except `woord` inside a quotation. `kinds`: field -> (kind, ...)."""
    quotes = [match.span() for match in SPOKEN.finditer(text)]
    forms = set()
    for match in FIELD_ANY.finditer(text):
        name, spec = match.group(1), match.group(2)
        if spec is None or '|' in spec or spec not in FORM_SPECS or (kinds.get(name) or ('?',))[0] == 'number':
            continue
        quoted = any(start <= match.start() < end for start, end in quotes)
        if not (quoted and spec.lower() == 'woord'):
            forms.add(spec.lower())
    return [f'more than one form in one text ({", ".join(sorted(forms))}): use one form, or woord inside a quotation'] \
        if len(forms) > 1 else []


def text_problems(text, kinds):
    """(errors, legacy) for one text of a module: form specs, rendering with sample values, one form per text, a zero amount,
    and the legacy `{x} koperstukken` (legacy: [(field, why or None)], why when it is an error)."""
    errors, legacy = [], []
    spec_wrong = False
    for match in FIELD_ANY.finditer(text):
        name, spec = match.group(1), match.group(2)
        if spec is None:
            continue
        if '|' in spec:
            parts = spec.split('|')
            if len(parts) != 2 or not all(part.strip() for part in parts):
                errors.append(f'{{{name}:{spec}}}: an agreement needs exactly two forms (one|two)')
                spec_wrong = True
        elif spec not in FORM_SPECS:
            errors.append(f'{{{name}:{spec}}}: unknown form (cijfer, woord, beide, kort, Woord, Beide or an agreement pair)')
            spec_wrong = True
    if not spec_wrong:
        try:
            Formatter().vformat(text, (), _Samples({name: sample_value(info) for name, info in kinds.items()}))
        except (ValueError, TypeError) as error:
            errors.append(f'cannot print with the sample values: {error}')
        except (IndexError, KeyError, AttributeError):
            pass                      # another template problem (positional or dotted fields); the module checks report it
        errors += one_form_problems(text, kinds)
    for name, spec in {(m.group(1), m.group(2)) for m in FIELD_ANY.finditer(text)}:
        info = kinds.get(name)
        if info is None and spec is not None and (spec in FORM_SPECS or '|' in spec):
            errors.append(f'{{{name}:{spec}}}: field not typed: pass a money, purse or number the validator can see, '
                          f'or list the field in FIELD_KINDS')
        if info and info[0] in ('money', 'int') and info[1] == 0:
            errors.append(f'{{{name}}} is 0 in the economy: a zero amount has a text of its own (spec 3.5)')
    for match in LEGACY_AMOUNT.finditer(text):
        info = kinds.get(match.group(1))
        why = None
        if info and info[0] in ('money', 'int') and info[1] == 1:
            why = f'{{{match.group(1)}}} is 1: the noun must be singular; use {{{match.group(1)}:cijfer}}'
        elif info and info[0] == 'money' and info[2] not in (None, 'koper'):
            why = f'{{{match.group(1)}}} counts {info[2]}stukken, not koperstukken: use {{{match.group(1)}:cijfer}}'
        legacy.append((match.group(1), why))
    return errors, legacy


def declared_answer_fields(tree):
    """The field names a module declares for its answers (ANSWER_FIELDS, register_answer_fields), or None when a
    declaration is not readable (then the names are not checked)."""
    names, found, readable = module_names(tree), set(), True

    def take(node, depth=0):
        nonlocal readable
        if isinstance(node, ast.Name) and node.id in names and depth < 3:
            return take(names[node.id], depth + 1)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'dict' and not node.args:
            if any(keyword.arg is None for keyword in node.keywords):
                readable = False
            found.update(keyword.arg for keyword in node.keywords if keyword.arg)
        elif isinstance(node, ast.Dict) and all(isinstance(k, ast.Constant) for k in node.keys):
            found.update(k.value for k in node.keys)
        else:
            readable = False

    if 'ANSWER_FIELDS' in names:
        take(names['ANSWER_FIELDS'])
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute)) \
                and (getattr(node.func, 'id', None) or node.func.attr) == 'register_answer_fields':
            if len(node.args) >= 3:
                take(node.args[2])
            else:
                readable = False
    return found if readable else None


def typed_amounts(text, exempt=()):
    """The typed amounts (a number, digits or word, and a coin noun or symbol) in a text. A number directly before a coin
    word is an amount whatever `literal_numbers` says: that list is for hours and the like, which no coin word follows."""
    nouns, shorts = coin_phrases(text, True)
    return nouns + shorts


def answer_tokens(answer):
    return [token.strip('.,;:!?') for token in str(answer).split() if not token.startswith('{')]


def amount_tokens(answer):
    """The tokens of an answer that can be an amount: not a field, and not a time ("half twaalf", "twaalf uur")."""
    tokens = answer_tokens(answer)
    return [token for i, token in enumerate(tokens)
            if not (i and tokens[i - 1].casefold() in TIME_BEFORE) and not (i + 1 < len(tokens) and tokens[i + 1].casefold() in TIME_AFTER)]


def money_form_checks(root, modules, economy):
    """(errors, reports) of the money and number rules of spec 03, 9.1, over every module with a content file."""
    errors, reports = [], []
    content = root / CONTENT_REL
    for name in sorted(modules):
        file, source = content / (name + '.json'), root / CODE_REL / (name + '.py')
        if not file.is_file():
            continue
        record = read_records(file)
        tree = ast.parse(source.read_text(encoding='utf-8'))
        exempt = set(record.get('literal_numbers') or ())
        kinds = field_kinds(tree, name, economy)
        for group in ('texts', 'feedback'):
            for key, entry in (record.get(group) or {}).items():
                for text in (entry if isinstance(entry, list) else [entry]):
                    text = text.get('text') if isinstance(text, dict) else text
                    if not isinstance(text, str):
                        continue
                    where = f'{name}: {group}.{key}'
                    problems, legacy = text_problems(text, kinds[group].get(key, {}))
                    errors += [f'{where}: {problem}' for problem in problems]
                    for field, why in legacy:
                        if why:
                            errors.append(f'{where}: {why}')
                        else:
                            reports.append(f'{where}: legacy {{{field}}} + coin noun (migrate to a form)')
                    reports += [f'{where}: typed amount {amount!r}' for amount in typed_amounts(text, exempt)]
        fields = declared_answer_fields(tree)
        fields = None if fields is None else fields | ANSWER_FRAME_SLOTS.get(name, set())
        counts = economy_counts(tree, economy)
        for key, answers in (record.get('answers') or {}).items():
            for answer in answers if isinstance(answers, list) else ():
                where = f'{name}: answers.{key}'
                if fields is not None:
                    unknown = sorted({m.group(1) for m in re.finditer(r'\{([A-Za-z_]\w*)\}', str(answer))} - fields)
                    errors += [f'{where}: {answer!r}: {{{field}}} is not an answer field the module declares '
                               f'({sorted(fields) or "none"})' for field in unknown]
                if isinstance(answer, str):
                    reports += [f'{where}: typed amount {amount!r}' for amount in typed_amounts(answer, exempt)]
                reports += [f'{where}: {answer!r}: {token} is an economy amount of the module (use a field, or list it in '
                            f'literal_numbers with a reason)' for token in dict.fromkeys(amount_tokens(answer))
                            if token not in exempt and parse_number(token) in counts and parse_number(token) is not None]
    return errors, reports



def money_form_verdict(errors, reports):
    """The error message for the money and number rules, or None: errors always count, the reports only when
    TYPED_AMOUNTS_ARE_ERRORS is set."""
    problems = errors + (reports if TYPED_AMOUNTS_ARE_ERRORS else [])
    if not problems:
        return None
    return (f'money and number forms: {len(problems)} problem(s)' + ('' if not TYPED_AMOUNTS_ARE_ERRORS else
            ' (typed amounts are errors now)') + ':\n  ' + '\n  '.join(problems[:40])
            + (f'\n  ... and {len(problems) - 40} more' if len(problems) > 40 else ''))


# --- person titles in running text (TODO 19, option C): report-only worklists for the writer ------------------------
TITLE_BOUNDARY = '.!?:;…\n'                  # a capital here is a sentence start (or a label): fine
TITLE_OPENERS = '«“"„‘\'(-–—•·*'              # opening quotes, brackets and list marks: a start as well
TITLE_CLOSERS = '»”"’\')'
TITLE_PAIR = re.compile(r"(?=\b([A-ZÀ-ÝÄËÏÖÜ][\w'’-]*) ([A-ZÀ-ÝÄËÏÖÜ]\w*))")
TITLE_RUN = re.compile(r"([A-ZÀ-ÝÄËÏÖÜ][\w'’-]*(?: [A-ZÀ-ÝÄËÏÖÜ][\w'’-]*)+)")
NAME_SKIP_KEYS = {'npc', 'npc_aliases', 'npc_short_name', 'name', 'title', 'id', 'nl'}


def title_starts_sentence(text, start):
    before = text[:start].rstrip(' ')
    if not before:
        return True
    before = before.rstrip(TITLE_CLOSERS + ' ')
    return not before or before[-1] in TITLE_BOUNDARY or before[-1] in TITLE_OPENERS


def capitalised_titles_mid_sentence(text, titles):
    """[(title + name)] where a capitalised known title and a capitalised word stand in the middle of a sentence."""
    found = []
    for match in TITLE_PAIR.finditer(text):
        pair = f'{match.group(1)} {match.group(2)}'.casefold()
        if (match.group(1).casefold() in titles or pair in titles) and not title_starts_sentence(text, match.start(1)):
            whole = TITLE_RUN.match(text, match.start(1))
            run = whole.group(1) if whole else f'{match.group(1)} {match.group(2)}'
            if match.group(1).casefold() not in titles and len(run.split(' ')) < 3:
                continue  # a two-word title with no name after it (`de Hoge Maarschalk`) is not title + name
            found.append(run)
    return found


def json_strings(node, path='', skip=NAME_SKIP_KEYS):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            if key not in skip:
                yield from json_strings(value, f'{path}.{key}' if path else str(key), skip)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from json_strings(value, f'{path}[{index}]', skip)


def title_reports(root=ROOT):
    """(leading, typed): report lines. `leading`: multi-word NPC names whose first word is not in person_titles, with
    counts (the writer decides: a title to add, or a first name). `typed`: content and room/NPC text in which a
    capitalised known title + name stands mid-sentence (the worklist for the lower-casing by hand)."""
    data = root / DATA_REL
    echo_file = root / CONTENT_REL / 'engine/echo.json'
    titles = set()
    if echo_file.is_file():
        titles = {str(t).casefold() for t in json.loads(echo_file.read_text(encoding='utf-8')).get('person_titles', ())
                  if isinstance(t, str)}
    people = {}
    if (data / 'world_export.json').is_file():
        world = read_records(data / 'world_export.json')
        people.update({r['id']: r for r in world.get('rooms', ()) if r.get('npc')})
    for path in sorted((data / 'npcs').glob('*.json')) if (data / 'npcs').is_dir() else ():
        people.update({f'npcs/{key}': record for key, record in read_records(path).items() if isinstance(record, dict)})
    unknown, short = {}, 0
    for record in people.values():
        words = str(record['npc']).split()
        if len(words) < 2 or words[0].casefold() in titles or (len(words) > 2 and ' '.join(words[:2]).casefold() in titles):
            continue
        if record.get('npc_short_name'):
            short += 1
            continue
        unknown.setdefault(words[0], []).append(record['npc'])
    total = sum(len(names) for names in unknown.values())
    leading = [f'multi-word NPC names whose first word is not in person_titles (and without npc_short_name): {total} '
               f'name(s), {len(unknown)} distinct first word(s); writer: add as title, or leave as first name '
               f'({short} more have npc_short_name)']
    for word, names in sorted(unknown.items(), key=lambda pair: (-len(pair[1]), pair[0])):
        leading.append(f'  {word}: {len(names)} (e.g. {names[0]})')
    typed, per_file = [], {}
    sources = []
    for path in sorted((root / CONTENT_REL).rglob('*.json')):
        try:
            sources.append((str(path.relative_to(root)), json.loads(path.read_text(encoding='utf-8'))))
        except (OSError, ValueError):
            continue
    if (data / 'world_export.json').is_file():
        sources.append(((DATA_REL / 'world_export.json').as_posix(), read_records(data / 'world_export.json')))
    for path in sorted((data / 'npcs').glob('*.json')) if (data / 'npcs').is_dir() else ():  # NPC and roaming-person texts
        sources.append((str(path.relative_to(root)), read_records(path)))
    for name, node in sources:
        for where, text in json_strings(node):
            for found in capitalised_titles_mid_sentence(text, titles):
                typed.append(f'{name}: {where}: "{found}" -> lower-case the title')
                per_file[name] = per_file.get(name, 0) + 1
    summary = [f'capitalised title + full name mid-sentence in resources/content/**/*.json, world_export.json (room texts) and '
               f'resources/data/npcs/*.json (NPC and roaming-person texts); not Python string literals: {len(typed)} in {len(per_file)} file(s)']
    summary += [f'  {name}: {count}' for name, count in sorted(per_file.items(), key=lambda pair: -pair[1])[:15]]
    return leading, summary + typed


def validate(root=ROOT):
    game = root / CODE_REL
    content = root / CONTENT_REL
    exceptions = root / 'tools/content_exceptions.json'
    modules = {**ALLOW_LITERALS, **(read_records(exceptions) if exceptions.is_file() else {})}
    required_modules = {f'{folder}/{source.stem}' for folder in ('quests', 'story', 'language')
                        for source in (game / folder).glob('*.py') if source.stem != '__init__'}
    require(required_modules <= modules.keys(),
            f'Python modules missing from validation: {sorted(required_modules - modules.keys())}')
    expected = {content / (name + '.json') for name in modules
                if 'CONTENT = load_content(__name__)' in (game / (name + '.py')).read_text(encoding='utf-8')}
    actual = set(content.rglob('*.json')) - {content / 'engine/echo.json'}   # the echo file has its own checks below
    require(actual == expected, 'missing or unknown content files: ' +
            ', '.join(str(path.relative_to(root)) for path in sorted(actual ^ expected)))
    economy = read_records(root / DATA_REL / 'economy.json')
    validate_economy(economy)
    used = set()
    for name, reasons in modules.items():
        try:
            validate_module(content / (name + '.json'), game / (name + '.py'),
                            {value for group in reasons.values() for value in group}, economy, used,
                            RETIRED_KEYS.get(name))
        except (OSError, ValueError, SyntaxError) as error:
            raise ValueError(f'{name}: {error}') from error
    validate_data_amounts(root / DATA_REL, economy, used)
    declared = {(section, key, field) for section, entries in economy.items()
                for key, entry in entries.items() for field in AMOUNT_FIELDS[section] if field in entry}
    require(used == declared, f'economy.json: unused amounts {sorted(declared - used)}')
    if root == ROOT:
        problems = quest_content_problems()
        require(not problems, 'quest content the code parses:\n  ' + '\n  '.join(problems))
    form_errors, form_reports = money_form_checks(root, modules, economy)
    verdict = money_form_verdict(form_errors, form_reports)
    require(verdict is None, verdict)
    validate.money_reports = form_reports
    errors, reports = validate_echo(root)
    validate.reports = reports
    validate.title_reports = title_reports(root)
    require(not errors, f'narrated echo: {len(errors)} problem(s):\n  ' + '\n  '.join(errors[:40])
            + (f'\n  ... and {len(errors) - 40} more' if len(errors) > 40 else ''))
    return len(expected)


if __name__ == '__main__':
    if '--strict-names' in sys.argv:    # preview of ECHO_NAMES_ARE_ERRORS = True
        ECHO_NAMES_ARE_ERRORS = True
    try:
        count = validate()
    except (ValueError, OSError) as exc:
        sys.exit(f'Content validation failed: {exc}')
    print(f'PASS: {count} migrated content module(s), templates, inline literals, and economy references.')
    money = getattr(validate, 'money_reports', [])
    if money:
        shown = money if '--reports' in sys.argv else money[:5]
        print(f'Money and number form reports (not errors until TYPED_AMOUNTS_ARE_ERRORS; the D2 worklist, TODO 7): {len(money)}' + ('' if shown is money else ' (--reports shows all)'))
        for line in shown:
            print('  ' + line)
    reports = getattr(validate, 'reports', [])
    if reports:
        shown = reports if '--reports' in sys.argv else reports[:12]
        print(f'Reports (not errors, narrated echo): {len(reports)}' + ('' if shown is reports else ' (--reports shows all)'))
        for line in shown:
            print('  ' + line)
    for label, lines in zip(('Person-title report A (TODO 19, report only)', 'Person-title report B (TODO 19, report only)'),
                            getattr(validate, 'title_reports', ((), ()))):
        if lines:
            shown = list(lines) if '--reports' in sys.argv else list(lines[:3])
            print(f'{label}: ' + shown[0])
            for line in shown[1:]:
                print('  ' + line)
            if len(shown) < len(lines):
                print(f'  ... (--reports shows all {len(lines) - 1} lines)')
