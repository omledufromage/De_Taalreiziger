"""Spec 03 step E3: the money formatter (money, purse, number) and the coin_label wrapper."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from taalreiziger.engine import foundation
from taalreiziger.engine.money import NBSP, money, number, purse


def f(value, spec):
    return format(value, spec).replace(NBSP, ' ')


def fails(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


# section 3.3 table, cell by cell
M12, M1, S3, P = money(12, 'koper'), money(1, 'koper'), money(3, 'zilver'), purse(3, 2, 15)
table = {
    'cijfer': ['12 koperstukken', '1 koperstuk', '3 zilverstukken',
               '3 goudstukken, 2 zilverstukken en 15 koperstukken'],
    'woord': ['twaalf koperstukken', 'één koperstuk', 'drie zilverstukken',
              'drie goudstukken, twee zilverstukken en vijftien koperstukken'],
    'beide': ['twaalf koperstukken (12 ks)', 'één koperstuk (1 ks)', 'drie zilverstukken (3 zs)',
              'drie goudstukken, twee zilverstukken en vijftien koperstukken (3 gs 2 zs 15 ks)'],
    'kort': ['12 ks', '1 ks', '3 zs', '3 gs 2 zs 15 ks'],
    'blijft|blijven': ['blijven', 'blijft', 'blijven', 'blijven'],
}
for spec, expected in table.items():
    assert [f(v, spec) for v in (M12, M1, S3, P)] == expected, (spec, [f(v, spec) for v in (M12, M1, S3, P)])
for spec, expected in (('woord', ['twaalf', 'één']), ('cijfer', ['12', '1']), ('beide', ['twaalf (12)', 'één (1)']),
                       ('kist|kisten', ['kisten', 'kist'])):
    assert [f(number(n), spec) for n in (12, 1)] == expected, spec
assert fails(lambda: format(number(3), 'kort'))

# non-breaking space between digit and symbol, plain space elsewhere
assert format(M12, 'kort') == '12 ks' and format(P, 'kort') == '3 gs 2 zs 15 ks'
assert format(M12, 'cijfer') == '12 koperstukken'

# purse: order, zero kinds, lists, agreement
assert f(purse(0, 0, 5), 'cijfer') == '5 koperstukken'
assert f(purse(1, 0, 5), 'cijfer') == '1 goudstuk en 5 koperstukken'
assert f(purse(0, 1, 1), 'cijfer') == '1 zilverstuk en 1 koperstuk'
assert f(purse(0, 1, 1), 'blijft|blijven') == 'blijven'
assert f(purse(0, 1, 0), 'blijft|blijven') == 'blijft'
assert f(purse(1, 2, 5), 'cijfer') == '1 goudstuk, 2 zilverstukken en 5 koperstukken'
assert f(purse(2, 9, 17), 'cijfer') == '2 goudstukken, 9 zilverstukken en 17 koperstukken'
assert f(purse(2, 0, 0), 'kort') == '2 gs'
assert f(purse(0, 3, 0), 'beide') == 'drie zilverstukken (3 zs)'
assert f(purse(1, 0, 1), 'woord') == 'één goudstuk en één koperstuk'
assert purse.of({'goud': 1, 'koper': 4}) == purse(1, 0, 4)
assert f(purse.of({'goud': 0, 'zilver': 0, 'koper': 0 + 2}), 'kort') == '2 ks'
assert fails(lambda: format(purse(0, 0, 0), 'cijfer')) and fails(lambda: format(purse.of({}), 'kort'))
assert fails(lambda: format(purse(0, 0, 0), 'a|b')) is False       # agreement of an empty purse: plural, prints nothing odd
assert fails(lambda: format(P, ''))                                 # no bare form for a purse

# bare field and legacy str.format
assert '{x} koperstukken'.format(x=money(40, 'koper')) == '40 koperstukken'
assert f(money(12000, 'koper'), '') == '12.000'
assert 'Je betaalt {p:cijfer}.'.format(p=money(2, 'zilver')) == 'Je betaalt 2 zilverstukken.'

# digit separator from 10.000 (cijfer, kort, bare), none below
assert f(money(9999, 'koper'), 'cijfer') == '9999 koperstukken'
assert f(money(10000, 'koper'), 'cijfer') == '10.000 koperstukken'
assert f(money(10000, 'koper'), 'kort') == '10.000 ks'
assert f(purse(1234, 10000, 0), 'kort') == '1234 gs 10.000 zs'
assert f(number(340000), 'cijfer') == '340.000'

# één vs een, and the sentence-start capital (form name with a capital)
assert f(money(1, 'goud'), 'woord') == 'één goudstuk'
assert f(money(1, 'goud'), 'Woord') == 'Eén goudstuk'
assert f(money(2, 'goud'), 'Woord') == 'Twee goudstukken'
assert f(money(1, 'zilver'), 'Beide') == 'Eén zilverstuk (1 zs)'
assert f(money(21, 'koper'), 'woord') == 'eenentwintig koperstukken'      # plain inside a compound
assert f(money(101, 'koper'), 'woord') == 'honderdeen koperstukken'
assert f(number(1), 'Woord') == 'Eén' and f(number(1000), 'woord') == 'duizend'
assert 'Er {x:blijft|blijven} {x:woord} over.'.format(x=money(1, 'koper')) == 'Er blijft één koperstuk over.'
assert '{x:Woord} blijft over.'.format(x=money(1, 'koper')) == 'Eén koperstuk blijft over.'

# wrong input
assert fails(lambda: format(M12, 'tabel')) and fails(lambda: format(M12, 'WOORD'))
assert fails(lambda: money(-1, 'koper')) and fails(lambda: money(1, 'brons')) and fails(lambda: money(1.5, 'koper'))
assert fails(lambda: purse(-1, 0, 0)) and fails(lambda: number(True))
assert fails(lambda: format(money(1_000_000, 'koper'), 'woord'))             # out of the word range
assert f(money(0, 'koper'), 'cijfer') == '0 koperstukken' and f(money(0, 'koper'), 'woord') == 'nul koperstukken'

# coin_label: unchanged for existing callers
assert foundation.coin_label(1) == '1 koperstuk'
assert foundation.coin_label(0) == '0 koperstukken'
assert foundation.coin_label(2) == '2 koperstukken'
assert foundation.coin_label(101) == '101 koperstukken'
assert foundation.coin_label(12345) == '12.345 koperstukken'   # cijfer: the separator from 10.000 (spec 3.4)
for n in (0, 1, 2, 5, 40, 101, 999):
    old = foundation.CONTENT.text('coin_label_one' if n == 1 else 'coin_label_return', n=n)
    assert foundation.coin_label(n) == old, n
print('ok')
