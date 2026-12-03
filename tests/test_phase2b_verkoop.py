"""Narrated echo, phase 2b brief E1: `verkoop <aantal> <ding>` (docs/design/02-narrated-echo.md [R30], 10.2 E1).

Count 1 to 10 (digits or number words), all or nothing, one echo for the lot with the total price. The tests check state and
which text key answered, not the wording.
"""
from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.content_loader import read_content
from taalreiziger.engine import echo, foundation, purse, lighting

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups').start()
echo.seed(4)

VERKOOP = ['Je verkoopt {item_count} en krijgt {price}.', 'Voor {item_count} krijg je {price}.', 'Je levert {item_count} in voor {price}.',
           'Je verkoopt {item}.']
STATUS = {'ontvangen': 'Je ontvangt {price:cijfer}.', 'over': 'Je houdt {left:cijfer} over.', 'leeg': 'Je hebt niets meer.'}
MARKET = next(r for r in sorted(foundation.MARKETS) if r in terminal.ROOMS and foundation.SHOP_ROOMS.get(r) != 'awning')
SPOTS = {key: foundation.SHOP[key]['buyback'] for key in ('brood', 'appel', 'muts', 'katoenen doek', 'zeildoek')}
USED = []                       # the text keys the code asked of CONTENT


class Spy:
    def __init__(self, inner):
        self.inner = inner

    def text(self, key, /, **fields):
        USED.append((key, fields))
        return self.inner.text(key, **fields)

    def __getattr__(self, name):
        return getattr(self.inner, name)


patch.object(foundation, 'CONTENT', Spy(foundation.CONTENT)).start()


def new_game(slot, goods=None, coins=50, room=MARKET, **settings):
    save = terminal.fresh()
    save['room'] = room
    save['magicSettings'].update(settings)
    save['foundation']['purse'] = purse.from_legacy(coins)
    save['foundation']['goods'].update(goods or {})
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    del USED[:]
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def keys():
    return [key for key, _ in USED]


def snap(game):
    return copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})


def goods(game, key):
    return game.s['foundation']['goods'].get(key, 0)


def money(game):
    return purse.purse_value(game.s['foundation'])


def fixture_content():
    data = copy.deepcopy(BASE)
    data['echo']['verkoop'] = VERKOOP
    data['status'] = {**data['status'], **STATUS}
    return data


def refused(slot, command, why=None, **setup):
    game = new_game(slot, **setup)
    before = snap(game)
    text = say(game, command)
    check(text.strip() and snap(game) == before, command, text)
    if why:
        check(why in keys(), command, keys())
    return game


# --- counts: digits and number words, plural and singular noun, the total paid ------------------------------------------------------
for slot, command, key, held, n in (('a', 'verkoop 3 broden', 'brood', 5, 3), ('b', 'verkoop drie brood', 'brood', 3, 3),
                                    ('c', 'verkoop 10 broden', 'brood', 12, 10), ('d', 'verkoop twee appels', 'appel', 2, 2),
                                    ('e', 'verkoop 1 brood', 'brood', 1, 1), ('f', 'verkoop een brood', 'brood', 1, 1),
                                    ('g', 'verkoop 4 brood', 'brood', 4, 4), ('h', 'verkoop 03 broden', 'brood', 3, 3)):
    game = new_game(f'v-{slot}', {key: held})
    before = money(game)
    text = say(game, command)
    check(goods(game, key) == held - n, command, goods(game, key))
    check(money(game) - before == SPOTS[key] * n, command)
    check(text.strip() and 'sell_one_at_a_time' not in keys(), text)
    check(terminal.Game(f'v-{slot}').s['foundation']['goods'].get(key, 0) == held - n, 'reload')
    check(terminal.Game(f'v-{slot}').s['foundation']['purse'] == game.s['foundation']['purse'], 'reload purse')
# a plural noun after a singular count sells one (as `koop 1 broden`)
game = new_game('v-one-plural', {'brood': 2})
say(game, 'verkoop een broden')
check(goods(game, 'brood') == 1)

# --- the shared head noun: one held item fits, two ask which --------------------------------------------------------------------------
game = new_game('v-doek-one', {'katoenen doek': 2})
say(game, 'verkoop 2 doek')
check(goods(game, 'katoenen doek') == 0 and money(game) == 50 + 2 * SPOTS['katoenen doek'], goods(game, 'katoenen doek'))
game = new_game('v-doek-two', {'katoenen doek': 2, 'zeildoek': 2})
before = snap(game)
text = say(game, 'verkoop 2 doek')
check(snap(game) == before and 'sell_which' in keys() and 'katoenen' in text and 'zeil' in text, text)
before = snap(game)
say(game, 'verkoop 2 doeken')
check(snap(game) == before and 'sell_which' in keys())
# nothing held: all of SHOP is searched so the refusal can name the item: the "not owned" line, no sale
game = new_game('v-doek-none')
before = snap(game)
text = say(game, 'verkoop 2 doek')
check(snap(game) == before and text.strip() and 'sell_count_have' not in keys(), keys())

# --- refusals: nothing sold, the right key answers, state unchanged ---------------------------------------------------------------------
refused('r0', 'verkoop 0 brood', 'sell_count_range', goods={'brood': 5})
refused('r11', 'verkoop 11 brood', 'sell_count_range', goods={'brood': 20})
refused('r12', 'verkoop 12 broden', 'sell_count_range', goods={'brood': 20})
refused('r0p', 'verkoop 0 broden', 'sell_count_range', goods={'brood': 5})
refused('rv', 'verkoop veel broden', 'sell_count_invalid', goods={'brood': 5})
refused('rm', 'verkoop broden', 'sell_count_missing', goods={'brood': 5})
refused('rm2', 'verkoop gebreide mutsen', 'sell_count_missing', goods={'muts': 2})
refused('rmn', 'verkoop 3 broden', None)                   # nothing held: the old "you do not have it"
refused('rbare', 'verkoop', 'sell_usage')
refused('rhave', 'verkoop 3 broden', 'sell_count_have', goods={'brood': 2})
refused('rhave1', 'verkoop 2 brood', 'sell_count_have', goods={'brood': 1})
# the count line names how many are held: `{have}` (digits) and `{items}` the counted phrase of the count asked
game = new_game('r-fields', {'brood': 2})
say(game, 'verkoop 3 broden')
fields = dict(USED)['sell_count_have']
check(fields == {'items': '3 broden', 'have': 2}, fields)
# a worn garment is not sold: 2 mutsen with one worn
game = new_game('r-worn', {'muts': 2})
game.s['wear']['hoofd'] = 'muts'
before = snap(game)
text = say(game, 'verkoop 2 mutsen')
check(snap(game) == before and 'sell_count_have' in keys() and 'sell_count_note' in keys(), keys())
check(dict(USED)['sell_count_have']['have'] == 1)
say(game, 'verkoop muts')                                   # the spare one is for sale
check(goods(game, 'muts') == 1 and game.s['wear']['hoofd'] == 'muts')
before = snap(game)
say(game, 'verkoop 1 muts')                                 # only the worn one is left: the old worn refusal
check(snap(game) == before and 'sell_count_have' not in keys(), keys())
# copies only in the rugzak are not for sale
game = new_game('r-bag')
game.s['foundation']['has_bag'] = True
game.s['foundation']['bag'] = ['brood', 'brood']
before = snap(game)
say(game, 'verkoop 2 broden')
check(snap(game) == before and 'sell_count_have' not in keys(), keys())
# loose copies and rugzak copies: only the loose ones count, and the note says why
game = new_game('r-bag-mix', {'brood': 1})
game.s['foundation']['has_bag'] = True
game.s['foundation']['bag'] = ['brood']
before = snap(game)
say(game, 'verkoop 2 broden')
check(snap(game) == before and 'sell_count_have' in keys() and 'sell_count_note' in keys(), keys())
# a found item is unique: count 2 refused, count 1 and the plain sale work
jewel = next(iter(foundation.JEWEL))
game = new_game('r-jewel')
game.s['foundation']['found'] = [jewel]
before = snap(game)
say(game, f'verkoop 2 {foundation.strip_article(foundation.JEWEL[jewel]["name"])}')
check(snap(game) == before and 'sell_count_not_countable' in keys(), keys())
say(game, f'verkoop 2 {foundation.JEWEL[jewel]["plural"]}')
check(snap(game) == before and 'sell_count_not_countable' in keys(), keys())
say(game, f'verkoop 1 {foundation.strip_article(foundation.JEWEL[jewel]["name"])}')
check(jewel not in game.s['foundation']['found'] and money(game) == 50 + foundation.JEWEL[jewel]['buyback'])
game = new_game('r-jewel-plain')
game.s['foundation']['found'] = [jewel]
say(game, f'verkoop {foundation.JEWEL[jewel]["name"]}')
check(not game.s['foundation']['found'] and money(game) == 50 + foundation.JEWEL[jewel]['buyback'])
# the lantern and the key ring are unique things
game = new_game('r-lantern', {lighting.LANTERN: 2})
before = snap(game)
say(game, f'verkoop 2 {lighting.LANTERN}')
check(snap(game) == before and 'sell_count_not_countable' in keys(), keys())
game = new_game('r-lantern-lit', {lighting.LANTERN: 1})
game.s['lighting']['source'] = lighting.LANTERN
game.s['lighting']['until'] = lighting.clock_minutes(game.s['worldClock']) + 30
check(lighting.active(game.s) == lighting.LANTERN)
say(game, f'verkoop 1 {lighting.LANTERN}')
check(goods(game, lighting.LANTERN) == 1, 'a lit lantern is not sold')
game = new_game('r-ring', {'sleutelring': 2})
before = snap(game)
say(game, 'verkoop 2 sleutelring')
check(snap(game) == before and 'sell_count_not_countable' in keys(), keys())
say(game, 'verkoop 2 rugzak')
check(snap(game) == before)
# the parcel, also with a count and in the plural
for command in ('verkoop pakket', 'verkoop 1 pakket', 'verkoop 2 pakketten', 'verkoop een pakket'):
    game = new_game('r-parcel')
    game.s['foundation']['quest_state'] = 'delivery'
    before = snap(game)
    say(game, command)
    check(snap(game) == before and 'sell_parcel_refused' in keys(), command, keys())
# drinking water, a meal, outside a market
game = new_game('r-water')
game.s['wilderness']['water'] = 5
before = snap(game)
say(game, 'verkoop 2 porties drinkwater')
check(snap(game) == before and 'sell_water_refused' in keys(), keys())
say(game, 'verkoop water')
check(snap(game) == before and 'sell_water_refused' in keys(), keys())
meal = next(iter(foundation.KITCHEN_MENU))
game = new_game('r-meal', {meal: 3})
before = snap(game)
say(game, f'verkoop 2 {foundation.SHOP[meal]["name"].split(" ", 1)[1]}')
check(snap(game) == before and 'sell_count_have' not in keys(), keys())
outside = next(r for r in terminal.ROOMS if r not in foundation.MARKETS and r not in foundation.SHOP_ROOMS)
game = new_game('r-outside', {'brood': 5}, room=outside)
before = snap(game)
say(game, 'verkoop 3 broden')
check(snap(game) == before and 'sell_count_have' not in keys(), keys())
# the awning stall buys only its own ware
stall = foundation.awning_trade.STALL
game = new_game('r-awning', {'brood': 5}, room=stall)
game.s['foundation'][foundation.awning_trade.FINAL] = {'complete': True}
before = snap(game)
say(game, 'verkoop 3 broden')
check(snap(game) == before, 'awning')

# --- the echo: {item_count}, the total in the money tail -----------------------------------------------------------------------------
echo.use_content(fixture_content())
try:
    game = new_game('e-echo', {'brood': 5})
    text = say(game, 'verkoop 3 broden')
    first = text.splitlines()[0]
    check('3 broden' in first or 'drie' in first, text)
    total = 3 * SPOTS['brood']
    check(f'Je ontvangt {total}' in text or str(total) in text, text)                 # status.ontvangen: the total
    check('Je houdt' in text, text)                                                      # status.over
    plain = say(game, 'verkoop brood')                                                   # no count: only the single-item variant
    check(plain.splitlines()[0] == 'Je verkoopt het brood.', plain)
    single = say(new_game('e-one', {'brood': 2}), 'verkoop 1 brood')                     # count 1: every variant fits
    check('Je verkoopt' in single or 'krijg' in single or 'levert' in single, single)
    # `{price}` in the echo replaces the status line `ontvangen`, then `over`
    priced = fixture_content()
    priced['echo']['verkoop'] = ['Je verkoopt {item_count} voor {price}.']
    echo.use_content(priced)
    text = say(new_game('e-priced', {'brood': 4}), 'verkoop 4 broden')
    check('Je ontvangt' not in text and 'Je houdt' in text and str(4 * SPOTS['brood']) in text, text)
    # empty purse after the sale is impossible (money is received), but `leeg` follows `left_empty` only
    typed = fixture_content()
    typed['echo']['verkoop'] = ['Je telt {count:woord} stuks af.']
    echo.use_content(typed)
    check('Je telt drie stuks af.' in say(new_game('e-typed', {'brood': 3}), 'verkoop 3 broden'))
    echo.use_content(fixture_content())
    # kort: the echo without the reaction; uit: the terse line (sell_count_message), the plain sale keeps its old line
    text = say(new_game('e-kort', {'brood': 3}, echo='kort'), 'verkoop 3 broden')
    check(text.strip() and 'sell_count_message' not in keys(), text)
    game = new_game('e-uit', {'brood': 3}, echo='uit')
    text = say(game, 'verkoop 3 broden')
    check(('sell_count_message', {'items': '3 broden', 'price': foundation.coin_label(3 * SPOTS['brood'])}) in USED, USED)
    check(goods(game, 'brood') == 0 and 'Je verkoopt' not in text)
    game = new_game('e-uit-plain', {'brood': 3}, echo='uit')
    say(game, 'verkoop brood')
    check('run_print_79_message' in keys() and 'sell_count_message' not in keys(), keys())
    game = new_game('e-uit-one', {'brood': 3}, echo='uit')
    say(game, 'verkoop 1 brood')
    check('sell_count_message' in keys() and goods(game, 'brood') == 2, keys())
finally:
    echo.use_content(None)

# --- the repeat guard sees a counted sale like a single one -----------------------------------------------------------------------------
game = new_game('e-repeat', {'brood': 9})
for _ in range(echo.REPEAT_GUARD):
    say(game, 'verkoop 1 brood')
check(goods(game, 'brood') == 9 - echo.REPEAT_GUARD)

# --- real content: count variants, and a count above 1 never uses a one-item variant, in the echo or in the reaction ----------------------
check(sum(1 for t in echo.variants_of(echo.content()['echo']['verkoop']) if echo.fits_count(echo.variant_text(t), 3)) >= echo.COUNT_MINIMUM)
picked = []
real_pick = echo.pick


def spy_pick(game, key, templates, item, person, extra, **options):
    found = real_pick(game, key, templates, item, person, extra, **options)
    if found and options.get('counted'):
        picked.append((options['counted'], echo.count_of(extra), echo.variant_text(found[1])))
    return found


with patch.object(echo, 'pick', spy_pick):
    for seed in range(40):
        echo.seed(seed)
        for command, key, n in (('verkoop 3 broden', 'brood', 3), ('verkoop vier appels', 'appel', 4), ('verkoop 2 broden', 'brood', 2)):
            del picked[:]
            game = new_game(f'real-{seed}', {key: 6})
            text = say(game, command)
            check(goods(game, key) == 6 - n, command)
            check(picked and all(echo.fits_count(t, n) if kind is True else echo.reaction_fits_count(t, n) for kind, c, t in picked), picked)
            check(any(kind is True for kind, _, _ in picked), 'the echo itself printed', text)
    # count 1 and the plain sale keep every variant
    seen = set()
    for seed in range(60):
        echo.seed(seed)
        seen.add(say(new_game('real-one', {'brood': 2}), 'verkoop brood').splitlines()[0])
    check(len(seen) > 1, seen)

# --- TAAL1-4: a plural or counted sale of a good never held says so (`sell_none_owned`, the plural phrase) ------------------------------
for command in ('verkoop broden', 'verkoop 3 broden', 'verkoop drie broden', 'verkoop een paar broden', 'verkoop mijn broden', 'verkoop 3 brood'):
    game = new_game('v-none-owned')
    before = snap(game)
    text = say(game, command)
    check(snap(game) == before and keys()[-1:] == ['sell_none_owned'] and 'broden' in text, command, text, keys())
    check(USED[-1][1].get('plural') == 'broden', command, USED[-1])
game = new_game('v-none-owned-pair')
text = say(game, 'verkoop 2 mutsen')
check(keys()[-1:] == ['sell_none_owned'] and USED[-1][1]['plural'] == 'gebreide mutsen', USED[-1])
# held: not the none-owned line
game = new_game('v-held', {'brood': 1})
say(game, 'verkoop 3 broden')
check(keys()[-1:] == ['sell_count_have'], keys())          # held 1 of 3: the count line
say(game, 'verkoop broden')
check(keys()[-1:] == ['sell_count_missing'], keys())       # held: the count is asked for
# the plain singular sale of a good never held keeps the old line
game = new_game('v-plain-none')
say(game, 'verkoop brood')
check(keys()[-1:] == ['run_print_78'], keys())
# worn and rugzak copies keep their own lines
game = new_game('v-worn', {'muts': 1})
game.s['wear'][foundation.SHOP['muts']['slot']] = 'muts'
say(game, 'verkoop 1 muts')
check(keys()[-1:] == ['run_print_2'], keys())
game = new_game('v-bag', {})
game.s['foundation']['has_bag'] = True
game.s['foundation']['bag'] = ['brood']
before = snap(game)
say(game, 'verkoop 1 brood')
check(keys()[-1:] == ['run_print_41'] and snap(game) == before, keys())

# --- TAAL1-5: `een paar` asks for a count, a possessive is no count, a singular head noun names a held good -----------------------------
game = new_game('v-paar', {'brood': 3})
before = snap(game)
say(game, 'verkoop een paar broden')
check(keys()[-1:] == ['sell_count_missing'] and snap(game) == before, keys())
game = new_game('v-mijn', {'brood': 2})
say(game, 'verkoop mijn broden')
check(keys()[-1:] == ['sell_count_missing'], keys())
say(game, 'verkoop mijn brood')
check(goods(game, 'brood') == 1, goods(game, 'brood'))
say(game, 'verkoop je brood')
check(goods(game, 'brood') == 0)
game = new_game('v-mijn-count', {'brood': 3})
say(game, 'verkoop mijn 2 broden')
check(goods(game, 'brood') == 1)
game = new_game('v-doek-head', {'katoenen doek': 1})
say(game, 'verkoop doek')
check(goods(game, 'katoenen doek') == 0 and money(game) == 50 + SPOTS['katoenen doek'], keys())
game = new_game('v-doek-head-two', {'katoenen doek': 1, 'zeildoek': 1})
before = snap(game)
say(game, 'verkoop doek')
check(keys()[-1:] == ['sell_which'] and snap(game) == before, keys())
game = new_game('v-doek-head-none')
say(game, 'verkoop doek')
check(keys()[-1:] == ['run_print_78'], keys())
# `koop een paar broden` asks for a count as well (it used to say the item is not on the price list)
game = new_game('k-paar')
before = snap(game)
say(game, 'koop een paar broden')
check(keys()[-1:] == ['buy_count_missing'] and snap(game) == before, keys())
say(game, 'koop een paar zwaarden')
check('run_print_27' in keys(), keys())
# wrong input stays refused
game = new_game('v-mijn-elf', {'brood': 2})
say(game, 'verkoop mijn elf broden')
check(goods(game, 'brood') == 2)

print(f'{CHECKS} checks passed')
