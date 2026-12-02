"""Access the runtime money registry and resolve references in world records."""
from collections import namedtuple
from functools import cache

from taalreiziger.paths import DATA_DIR
from taalreiziger.records.objects import read_records


@cache
def records(data_dir=DATA_DIR):
    return read_records(data_dir / 'economy.json')


COIN_TYPES = ('koper', 'zilver', 'goud')
# A money value: a count of coins of one type (spec 03, section 4.1).
class Money(namedtuple('Money', 'amount coin')):
    """A registry amount in its own coin; it prints through the engine's formatter (`{price:woord}`)."""
    __slots__ = ()

    def __format__(self, spec):
        from taalreiziger.engine import money as money_format
        return format(money_format.money(self.amount, self.coin), spec)
RATE_IDS = {'zilver': 'coins.zilverstuk', 'goud': 'coins.goudstuk'}


def _entry(section, key, field, data_dir):
    try:
        entry = records(data_dir)[section][key]
        entry[field]
    except KeyError as error:
        raise ValueError(f'Missing economy amount {section}:{key}:{field}') from error
    return entry


def coin(section, key, field='amount', *, data_dir=DATA_DIR):
    """The coin type an entry counts in; an entry without a `coin` field is copper."""
    kind = _entry(section, key, field, data_dir).get('coin', 'koper')
    if kind not in COIN_TYPES:
        raise ValueError(f'Unknown coin {kind!r} in economy amount {section}:{key}:{field}')
    return kind


def rate(kind, *, data_dir=DATA_DIR):
    """The value of one coin of this type in copper."""
    if kind == 'koper':
        return 1
    if kind not in RATE_IDS:
        raise ValueError(f'Unknown coin {kind!r}')
    return records(data_dir)['other'][RATE_IDS[kind]]['amount']


def amount(section, key, field, *, data_dir=DATA_DIR):
    """The amount as a value in copper (count times the rate of its coin type)."""
    count = _entry(section, key, field, data_dir)[field]
    return count * rate(coin(section, key, field, data_dir=data_dir), data_dir=data_dir)


def money(section, key, field, *, data_dir=DATA_DIR):
    """The amount as a count of coins of its own type, for display and payment."""
    count = _entry(section, key, field, data_dir)[field]
    return Money(count, coin(section, key, field, data_dir=data_dir))


def resolve(value, section, field, *, data_dir=DATA_DIR):
    if not isinstance(value, str) or not value.startswith('economy:'):
        return value
    return amount(section, value.removeprefix('economy:'), field, data_dir=data_dir)


def reward_money(key, copper, *, data_dir=DATA_DIR):
    """The reward of quest entry `key` as a Money in its registry coin, when the entry's value in copper is `copper`;
    otherwise (no entry, or another value) the copper amount as copper coins."""
    try:
        found = money('quests', key, 'reward', data_dir=data_dir)
    except ValueError:
        return Money(copper, 'koper')
    return found if found.amount * rate(found.coin, data_dir=data_dir) == copper else Money(copper, 'koper')


def quest_reward_money(reference):
    """The reward of an `economy:` reference as a Money in its own coin type (what a reward site pays and prints)."""
    if not isinstance(reference, str) or not reference.startswith('economy:'):
        raise ValueError(f'Invalid economy reference: {reference!r}')
    return money('quests', reference.removeprefix('economy:'), 'reward')


def quest_reward(reference):
    if not isinstance(reference, str) or not reference.startswith('economy:'):
        raise ValueError(f'Invalid economy reference: {reference!r}')
    return resolve(reference, 'quests', 'reward')
