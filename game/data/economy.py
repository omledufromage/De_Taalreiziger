"""Access the runtime money registry and resolve references in world records."""
from functools import cache

from game.data import DATA_DIR
from game.data.objects import read_records


@cache
def records(data_dir=DATA_DIR):
    return read_records(data_dir / 'economy.json')


def amount(section, key, field, *, data_dir=DATA_DIR):
    try:
        return records(data_dir)[section][key][field]
    except KeyError as error:
        raise ValueError(f'Missing economy amount {section}:{key}:{field}') from error


def resolve(value, section, field, *, data_dir=DATA_DIR):
    if not isinstance(value, str) or not value.startswith('economy:'):
        return value
    return amount(section, value.removeprefix('economy:'), field, data_dir=data_dir)


def quest_reward(reference):
    if not isinstance(reference, str) or not reference.startswith('economy:'):
        raise ValueError(f'Invalid economy reference: {reference!r}')
    return resolve(reference, 'quests', 'reward')
