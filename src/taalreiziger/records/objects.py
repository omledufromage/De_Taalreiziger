"""Reusable objects and their separate placement records."""
from functools import cache
import json

from taalreiziger.paths import DATA_DIR


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate key {key!r}')
        result[key] = value
    return result


def read_records(path):
    try:
        records = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
        if not isinstance(records, dict):
            raise ValueError('expected an object')
        return records
    except (OSError, ValueError) as error:
        raise ValueError(f'{path.name}: {error}') from error


def load_catalogs(data_dir):
    from taalreiziger.records.economy import resolve

    catalogs = {}
    locations = {}
    for group in ('items', 'fixtures'):
        catalog = {}
        for path in sorted((data_dir / group).glob('*.json')):
            records = read_records(path)
            for key, record in records.items():
                if key in locations:
                    raise ValueError(f'{path.name}: duplicate object {key!r} also defined in {locations[key]}')
                if not key or not isinstance(record, dict) or not isinstance(record.get('nl'), str) or not record['nl']:
                    raise ValueError(f'{path.name}: object {key!r} needs a Dutch name')
                if 'id' in record or 'ref' in record:
                    raise ValueError(f'{path.name}: put placement IDs and references outside the definition of {key!r}')
                if 'capacity' in record and (type(record['capacity']) is not int or record['capacity'] <= 0):
                    raise ValueError(f'{path.name}: object {key!r} needs a positive integer capacity')
                if 'light_minutes' in record and (type(record['light_minutes']) is not int or record['light_minutes'] <= 0):
                    raise ValueError(f'{path.name}: {key!r} needs a positive burn time')
                if 'collectible' in record and record['collectible'] is not (group == 'items'):
                    raise ValueError(f'{path.name}: object {key!r} has the wrong collectible flag')
                if group == 'items':
                    record = {field: resolve(value, 'items', field, data_dir=data_dir)
                              if field in ('price', 'buyback') else value
                              for field, value in record.items()}
                locations[key] = path.name
                catalog[key] = record
        catalogs[group] = catalog
    return catalogs


@cache
def catalogs():
    return load_catalogs(DATA_DIR)


def item(key):
    return catalogs()['items'][key]


def fixture(key):
    return catalogs()['fixtures'][key]


def load_placements(filename, data_dir=DATA_DIR):
    records = read_records(data_dir / 'placements' / filename)
    if filename == 'loans.json':
        from taalreiziger.records.economy import resolve

        for record in records.values():
            if 'deposit' in record:
                record['deposit'] = resolve(record['deposit'], 'other', 'amount', data_dir=data_dir)
    return records


@cache
def placements(filename):
    return load_placements(filename)


def grant_items(save, quest):
    for key in placements('quest_items.json').get(quest, ()):
        if key not in carried_ids(save):
            save['inventory'].append(key)


def inventory_reference(save, item_id):
    return save.get('inventory_refs', {}).get(item_id, item_id)


def keyring_contents(save):
    trade = save.get('foundation', {})
    return trade.get('keyring', ()) if trade.get('goods', {}).get('sleutelring') else ()


def carried_ids(save):
    return (*save.get('inventory', ()), *save.get('foundation', {}).get('bag', ()), *keyring_contents(save))


def stack_label(label, count):
    if count == 1:
        return label
    determiner, _, name = label.partition(' ')
    if determiner.casefold() in {'de', 'het', 'een'} and name:
        label = name
    return f'[*{count}] {label}'
