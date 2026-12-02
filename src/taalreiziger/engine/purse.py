"""The purse: counts of copper, silver and gold coins, and the one way to read, receive and pay money.

Spec docs/design/03-numbers-and-coins.md, sections 4.1 to 4.3. State lives in `foundation['purse']`, a dict of three
non-negative integer counts. A price is a value in copper (an int) or a `Money` (count and coin type). Nothing here
prints; display is the formatter's job.
"""
from taalreiziger.records import economy
from taalreiziger.records.economy import Money

KINDS = ('goud', 'zilver', 'koper')   # display order and payment order, largest first


def rate(kind):
    return economy.rate(kind)


def empty():
    return {'goud': 0, 'zilver': 0, 'koper': 0}


def as_copper(price):
    """A price given as copper (int) or as Money, as a value in copper."""
    if isinstance(price, Money):
        return price.amount * rate(price.coin)
    return int(price)


def value_of(counts):
    return sum(counts.get(kind, 0) * rate(kind) for kind in KINDS)


def count_of(counts):
    return sum(counts.get(kind, 0) for kind in KINDS)


def from_copper(value):
    """The fewest coins that make this value (gold, then silver, then copper)."""
    counts, left = empty(), max(0, int(value))
    for kind in KINDS:
        counts[kind], left = divmod(left, rate(kind))
    return counts


def from_legacy(coins):
    """An old save's integer `coins`: all of it copper, nothing converts (spec section 8)."""
    counts = empty()
    counts['koper'] = max(0, int(coins))
    return counts


def starting(start):
    """The purse of a new character, from the registry's starting wallet (a Money)."""
    counts = empty()
    counts[start.coin] = start.amount
    return counts


def normalise(counts, maximum):
    """A purse with three non-negative integer counts whose value is at most `maximum` (gold kept first)."""
    clean = empty()
    given = counts if isinstance(counts, dict) else {}
    room = maximum
    for kind in KINDS:
        try:
            n = max(0, int(given.get(kind, 0)))
        except (TypeError, ValueError):
            n = 0
        n = min(n, room // rate(kind))
        clean[kind] = n
        room -= n * rate(kind)
    return clean


def purse_of(f):
    return f['purse']


def purse_value(f):
    """The value of the purse in copper: what a price is compared with."""
    return value_of(f['purse'])


def can_pay(f, price):
    return purse_value(f) >= as_copper(price)


def receive(f, money, maximum=None):
    """Add coins of the money's own type, only as many as fit under the wallet maximum.
    `money` is a Money, or an int that counts copper. Returns the Money actually added."""
    if not isinstance(money, Money):
        money = Money(int(money), 'koper')
    if maximum is None:
        maximum = economy.amount('other', 'wallet.maximum', 'amount')
    unit = rate(money.coin)
    fits = max(0, (maximum - purse_value(f)) // unit)
    added = max(0, min(int(money.amount), fits))
    f['purse'][money.coin] += added
    return Money(added, money.coin)


def choose_coins(counts, price):
    """The coins handed over for a price (spec 4.3): exact if possible, with the fewest coins; otherwise the smallest
    overpayment, with the fewest coins among those. Returns a counts dict, or None when the value is too low."""
    g, s, c = counts['goud'], counts['zilver'], counts['koper']
    gold, silver = rate('goud'), rate('zilver')
    best = None   # (overpayment, coins, (a, b, cc))
    for a in range(0, min(g, -(-price // gold)) + 1):
        rem = price - a * gold
        options = []
        if rem <= 0:
            options.append((a, 0, 0))
        else:
            b = min(s, rem // silver)
            if rem - b * silver <= c:                       # exact: as many silver coins as possible
                options.append((a, b, rem - b * silver))
            over = rem // silver + 1                         # the smallest silver count that covers by itself
            if over <= s:
                options.append((a, over, 0))
        for a_, b_, c_ in options:
            key = (a_ * gold + b_ * silver + c_ - price, a_ + b_ + c_)
            if best is None or key < best[0]:
                best = (key, (a_, b_, c_))
    if best is None:
        return None
    a, b, cc = best[1]
    return {'goud': a, 'zilver': b, 'koper': cc}


def pay(f, price):
    """Pay a price from the purse. Returns (handed, change): two counts dicts. The purse after is the purse minus
    `handed` plus `change`. Raises ValueError when the purse value is below the price (callers check first)."""
    price = as_copper(price)
    handed = choose_coins(f['purse'], price) if price > 0 else empty()
    if handed is None:
        raise ValueError('not enough money')
    change = from_copper(value_of(handed) - price)
    for kind in KINDS:
        f['purse'][kind] += change[kind] - handed[kind]
    return handed, change
