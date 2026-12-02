"""Spec 03, E2: the purse model (counts of copper, silver and gold), paying with change, receiving, old saves."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.records import economy
from taalreiziger.records.economy import Money
from taalreiziger.engine import foundation, purse


def counts(g=0, s=0, c=0):
    return {'goud': g, 'zilver': s, 'koper': c}


def holder(g=0, s=0, c=0):
    return {'purse': counts(g, s, c)}


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(command), command
    return out.getvalue()


# The registry: rates, coin types, copper values.
assert (purse.rate('koper'), purse.rate('zilver'), purse.rate('goud')) == (1, 10, 100)
assert (foundation.SILVER_RATE, foundation.GOLD_RATE) == (10, 100)           # the literal reads that clear the validator
assert economy.coin('other', 'new_character.starting_wallet') == 'goud'
assert economy.coin('quests', 'quest.dock_cart', 'reward') == 'koper'          # no field = copper
assert economy.money('other', 'new_character.starting_wallet', 'amount') == Money(3, 'goud')
assert economy.amount('other', 'new_character.starting_wallet', 'amount') == 300  # amount() stays a value in copper
assert economy.money('other', 'dock_cart.budget', 'amount') == Money(18, 'koper')
# The starting wallet and the one-time quest rewards moved to silver (W3, Marcio's decision of 2026-12-02) are non-copper;
# every other entry is copper. A reward site that sees another coin type must receive a Money (see purse.receive), so
# adding an entry here is a decision made together with its module.
SILVER_REWARDS = {
    'adbar:entry',
    'adbar_kitchen:request',
    'adbar_halls:door',
    'quest.archive_editing',
    'civic_receipt:intake',
    'coastal_dispatch.omleiding.reward',
    'quest.delivery_correction',
    'exhibition_loan:permission',
    'exhibition_loan:register',
    'housing:update',
    'housing:access',
    'approaches:brother',
    'lower_city:notice',
    'luskan_apprentice:check',
    'neighbourhood_lesson:activity',
    'northern_everyday:threshold',
    'ordinary:paw',
    'rauvin_access:notice',
    'reopening_residents:proof',
    'routebook:copies',
    'study:room',
    'stable_hire:offer',
    'waiting_time_study:read',
    'foundation.contract.reward',
    'lesson:dossier',
    'river_ferry:notice',
    'marches:decision',
    'marches:felbarr_truth',
    'marches:mara_closure',
}
non_copper = {(s, k) for s, entries in economy.records().items() for k, e in entries.items() if e.get('coin', 'koper') != 'koper'}
assert non_copper == {('other', 'new_character.starting_wallet')} | {('quests', k) for k in SILVER_REWARDS}, non_copper
assert len(SILVER_REWARDS) == 29 and all(economy.coin('quests', k, 'reward') == 'zilver' for k in SILVER_REWARDS)
other = economy.records()['other']
budget = other['dock_cart.budget']['amount']
assert other['dock_cart.quote.afhalen']['amount'] <= budget and other['dock_cart.quote.bezorgen']['amount'] <= budget
assert other['dock_cart.quote.haast']['amount'] > budget and budget < 100 and other['dock_cart.quote.haast']['amount'] < 100

# A new character starts with 3 goudstukken; the value is 300 copper.
fresh = foundation.fresh()
assert fresh['purse'] == counts(3) and 'coins' not in fresh and purse.purse_value(fresh) == 300

# 4.3: every row of the table (purse, price, handed over, change, purse after).
TABLE = [
    (counts(3), 8, counts(1), counts(0, 9, 2), counts(2, 9, 2)),
    (counts(2, 9, 2), 12, counts(0, 1, 2), counts(), counts(2, 8)),
    (counts(2, 8), 8, counts(0, 1), counts(0, 0, 2), counts(2, 7, 2)),
    (counts(1, 0, 5), 8, counts(1), counts(0, 9, 2), counts(0, 9, 7)),
    (counts(0, 4, 3), 40, counts(0, 4), counts(), counts(0, 0, 3)),
    (counts(0, 3, 25), 28, counts(0, 2, 8), counts(), counts(0, 1, 17)),
]
for before, price, handed, change, after in TABLE:
    f = {'purse': dict(before)}
    value = purse.purse_value(f)
    got_handed, got_change = purse.pay(f, price)
    assert (got_handed, got_change) == (handed, change), (before, price, got_handed, got_change)
    assert f['purse'] == after, (before, price, f['purse'])
    assert purse.purse_value(f) == value - price          # the value drops by exactly the price
    # a price given as a Money pays the same
    g = {'purse': dict(before)}
    assert purse.pay(g, Money(price, 'koper')) == (handed, change) and g == f

# Paying with a Money of another coin: 2 zilverstukken is 20 copper.
f = holder(0, 5, 0)
assert purse.pay(f, Money(2, 'zilver')) == (counts(0, 2), counts()) and f['purse'] == counts(0, 3)

# Edge cases.
f = holder(0, 0, 12)                                   # exact pay with copper only
assert purse.pay(f, 12) == (counts(0, 0, 12), counts()) and f['purse'] == counts()
f = holder(0, 2, 0)                                    # exact pay: the whole purse
assert purse.pay(f, 20) == (counts(0, 2), counts()) and f['purse'] == counts()
f = holder(0, 0, 5)
before = dict(f['purse'])
try:
    purse.pay(f, 6)
except ValueError:
    pass
else:
    raise AssertionError('insufficient value must be refused')
assert f['purse'] == before and not purse.can_pay(f, 6) and purse.can_pay(f, 5) and purse.can_pay(f, Money(0, 'goud'))
f = holder(1, 0, 0)
assert purse.pay(f, 8) == (counts(1), counts(0, 9, 2)) and f['purse'] == counts(0, 9, 2)   # never refused for the coin mix
f = holder(0, 0, 3)
assert purse.pay(f, 0) == (counts(), counts()) and f['purse'] == counts(0, 0, 3)          # a free ride
# No exact payment: 1 gs 1 zs, price 95: the smallest cover is the gold coin (100), 5 ks back
f = holder(1, 1, 0)
assert purse.pay(f, 95) == (counts(1), counts(0, 0, 5))
# Exact: price 11 with 3 zs 1 ks is 1 zs + 1 ks
f = holder(0, 3, 1)
assert purse.pay(f, 11) == (counts(0, 1, 1), counts())
# Exact wins over a smaller number of coins that overpays: 25 from 3 zs 9 ks is 2 zs + 5 ks, not 3 zs
f = holder(0, 3, 9)
assert purse.pay(f, 25) == (counts(0, 2, 5), counts())
# Only silver: 38 is covered by 4 zs, 2 ks back
f = holder(0, 4, 0)
assert purse.pay(f, 38) == (counts(0, 4), counts(0, 0, 2))
# Change is returned in the fewest coins, gold first.
f = holder(5, 0, 0)
assert purse.pay(f, 1) == (counts(1), counts(0, 9, 9)) and f['purse'] == counts(4, 9, 9)
f = holder(3, 0, 0)
assert purse.pay(f, 1)[1] == counts(0, 9, 9)

# A property test: with a fixed seed, rule 1 (exact, fewest coins) and rule 2 (smallest cover, then fewest coins),
# compared with brute force over every sub-purse.
rng = Random(20261202)
for _ in range(400):
    g, s, c = rng.randint(0, 4), rng.randint(0, 15), rng.randint(0, 40)
    total = 100 * g + 10 * s + c
    price = rng.randint(1, max(1, total + 5))
    f = holder(g, s, c)
    options = sorted(((100 * a + 10 * b + k - price, a + b + k, (a, b, k))
                      for a, b, k in product(range(g + 1), range(s + 1), range(c + 1)) if 100 * a + 10 * b + k >= price))
    if not options:
        assert not purse.can_pay(f, price)
        continue
    handed, change = purse.pay(f, price)
    best = options[0]
    assert (handed['goud'], handed['zilver'], handed['koper']) == best[2], (g, s, c, price, handed, best)
    assert purse.value_of(change) == best[0] and change == purse.from_copper(best[0])
    assert purse.purse_value(f) == total - price and min(f['purse'].values()) >= 0

# Receiving: the coins of the amount's own type are added, nothing converts.
f = holder(0, 0, 15)
assert purse.receive(f, Money(3, 'zilver')) == Money(3, 'zilver') and f['purse'] == counts(0, 3, 15)
assert purse.receive(f, 7) == Money(7, 'koper') and f['purse'] == counts(0, 3, 22)        # an int is copper
assert purse.receive(f, Money(1, 'goud')) == Money(1, 'goud') and f['purse'] == counts(1, 3, 22)
# A sale adds copper.
f = holder(0, 0, 0)
purse.receive(f, 4)
assert f['purse'] == counts(0, 0, 4)
# The wallet maximum: only as many coins as fit are added.
maximum = economy.amount('other', 'wallet.maximum', 'amount')
f = holder(0, 0, maximum - 5)
assert purse.receive(f, 9) == Money(5, 'koper') and purse.purse_value(f) == maximum
assert purse.receive(f, Money(1, 'zilver')) == Money(0, 'zilver') and purse.purse_value(f) == maximum
f = holder(0, 0, maximum - 25)
assert purse.receive(f, Money(5, 'zilver')) == Money(2, 'zilver') and purse.purse_value(f) == maximum - 5
f = holder(0, 0, 0)
assert purse.receive(f, Money(10 ** 9, 'goud')) == Money(maximum // 100, 'goud') and purse.purse_value(f) == maximum
# The cap in a small registry copy, through the argument.
f = holder(0, 0, 90)
assert purse.receive(f, Money(2, 'goud'), maximum=250) == Money(1, 'goud') and purse.purse_value(f) == 190

# clean(): bad counts are repaired, the value is capped.
s = {'foundation': {'purse': {'goud': -2, 'zilver': '4', 'koper': 'x'}}}
assert foundation.clean(s)['purse'] == counts(0, 4, 0)
s = {'foundation': {'purse': counts(0, 0, maximum + 500)}}
assert purse.purse_value(foundation.clean(s)) == maximum

# Old save: an integer `coins` becomes that many koperstukken, `coins` is gone, and it pays correctly.
for legacy in (287, 0, 5):
    s = {'foundation': {'coins': legacy}}
    f = foundation.clean(s)
    assert f['purse'] == counts(0, 0, legacy) and 'coins' not in f, f
s = {'foundation': {'coins': 10 ** 9}}
assert purse.purse_value(foundation.clean(s)) == maximum
s = {'foundation': {'purse': counts(1), 'coins': 50}}      # a purse that exists wins; the old key is dropped
assert foundation.clean(s)['purse'] == counts(1) and 'coins' not in s['foundation']

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    MARKET = 'fd_wd_market'
    bread = foundation.SHOP['brood']['price']

    # A saved game of the old kind (coins 287, envelope version 6) loads, pays and saves as a purse.
    state = terminal.fresh()
    state['room'] = MARKET
    del state['foundation']['purse']
    state['foundation']['coins'] = 287
    terminal.persist('old', state)
    on_disk = json.loads(next(Path(tmp).glob('old*')).read_text(encoding='utf-8'))
    assert on_disk['version'] == 6 and on_disk['state']['foundation']['coins'] == 287       # the old shape, envelope 6
    game = terminal.Game('old')
    f = game.s['foundation']
    assert f['purse'] == counts(0, 0, 287) and 'coins' not in f
    run(game, 'koop brood')
    assert purse.purse_value(f) == 287 - bread and f['purse'] == counts(0, 0, 287 - bread)   # exact: copper only, no change
    assert f['goods']['brood'] == 1
    game.save()
    reloaded = terminal.Game('old')
    assert reloaded.s['foundation']['purse'] == counts(0, 0, 287 - bread) and 'coins' not in reloaded.s['foundation']

    # A new character: 3 goudstuk; the first purchase gives change; the sale adds copper; save and reload keep it.
    state = terminal.fresh()
    state['room'] = MARKET
    terminal.persist('new', state)
    game = terminal.Game('new')
    f = game.s['foundation']
    assert f['purse'] == counts(3)
    out = run(game, 'geld')
    assert out.strip()                                      # the display still prints (the purse value, in copper)
    run(game, 'koop brood')
    assert purse.purse_value(f) == 300 - bread and f['purse']['goud'] == 2 and f['purse']['zilver'] + f['purse']['koper'] > 0
    assert f['goods']['brood'] == 1
    before = purse.purse_value(f)
    run(game, 'verkoop brood')
    assert purse.purse_value(f) == before + foundation.SHOP['brood']['buyback'] and f['goods'].get('brood', 0) == 0
    snapshot = dict(f['purse'])
    game.save()
    assert terminal.Game('new').s['foundation']['purse'] == snapshot

    # Refused purchase: nothing changes.
    game = terminal.Game('new')
    game.s['foundation']['purse'] = counts(0, 0, bread - 1)
    run(game, 'koop brood')
    assert game.s['foundation']['purse'] == counts(0, 0, bread - 1) and not game.s['foundation']['goods'].get('brood')

print('PASS: purse state, paying and change (table, edge cases, property test), receiving, wallet maximum, old-save conversion')
