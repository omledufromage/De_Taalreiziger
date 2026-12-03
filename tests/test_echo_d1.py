"""Narrated echo, phase 2 decision D1: `koop <aantal> <ding>` (docs/design/02-narrated-echo.md 10.1).

Quantity 1 to 10 as digits or number words, singular or plural noun, all or nothing, the total price in the echo.
Dutch here is fixture text, not game content; the tests check state, not the wording of the refusals.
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
from taalreiziger.engine import echo, foundation, purse
from taalreiziger.records import objects

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups').start()
echo.seed(4)

KOOP = ['Je koopt {item_count} voor {price}.', 'Voor {price} neem je {item_count} mee.', 'Je rekent {price} af voor {item_count}.',
        'Je neemt {item_count} mee voor {price}.', 'Je legt {price} neer voor {item_count}.']
STATUS = {'betaald': 'Je betaalt {price:cijfer}.', 'over': 'Je houdt {left:cijfer} over.', 'leeg': 'Je hebt niets meer.'}

MARKET = next(r for r in foundation.MARKETS if r in terminal.ROOMS and foundation.SHOP_ROOMS.get(r) != 'awning'
              and {'brood', 'appel'} <= set(foundation.market_items(r, terminal.fresh())))


def new_game(slot, coins=200, **settings):
    save = terminal.fresh()
    save['room'] = MARKET
    save['magicSettings'].update(settings)
    save['foundation']['purse'] = purse.from_legacy(coins)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def snap(game):
    return copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})


def goods(game, key):
    return game.s['foundation']['goods'].get(key, 0)


def fixture_content():
    data = copy.deepcopy(BASE)
    data['echo']['koop'] = KOOP
    data['status'] = {**data['status'], **STATUS}
    return data


# --- bare koop is unchanged ---------------------------------------------------------------------------------------------------
game = new_game('d1-bare')
before = purse.purse_value(game.s['foundation'])
say(game, 'koop brood')
check(goods(game, 'brood') == 1 and before - purse.purse_value(game.s['foundation']) == 8)

# --- quantities: digits and words, singular and plural noun ---------------------------------------------------------------
for slot, command, n in (('d1-a', 'koop 3 brood', 3), ('d1-b', 'koop drie broden', 3), ('d1-c', 'koop 10 broden', 10),
                         ('d1-d', 'koop twee appels', 2), ('d1-e', 'koop 1 brood', 1), ('d1-f', 'koop een brood', 1)):
    game = new_game(slot, coins=500)
    key = 'appel' if 'appel' in command else 'brood'
    unit = foundation.SHOP[key]['price']
    before = purse.purse_value(game.s['foundation'])
    say(game, command)
    check(goods(game, key) == n, command, goods(game, key))
    check(before - purse.purse_value(game.s['foundation']) == unit * n, command)
    reloaded = terminal.Game(slot)
    check(reloaded.s['foundation']['goods'].get(key, 0) == n, 'reload')

# --- refusals: nothing changes ------------------------------------------------------------------------------------------------
for command in ('koop 0 brood', 'koop 11 brood', 'koop 12 broden', 'koop -1 brood', 'koop veel brood', 'koop 2,5 brood',
                'koop duizend brood', 'koop 3 zwaarden', 'koop 3'):
    game = new_game('d1-refuse')
    before = snap(game)
    text = say(game, command)
    check(text.strip(), command)
    check(snap(game) == before, command)
# all or nothing: money, room
game = new_game('d1-poor', coins=20)
before = snap(game)
text = say(game, 'koop 3 brood')                      # 24 copper
check(snap(game) == before and text.strip(), text)
game = new_game('d1-room', coins=500)
game.s['foundation']['goods']['appel'] = 14
before = snap(game)
text = say(game, 'koop 3 broden')
check(snap(game) == before and text.strip(), text)
text = say(game, 'koop 2 broden')                     # exactly full: allowed
check(goods(game, 'brood') == 2)
# the 999 limit
game = new_game('d1-max', coins=5000)
game.s['foundation']['goods']['brood'] = 995
before = snap(game)
say(game, 'koop 6 brood')
check(snap(game) == before)

# --- countable rule: quantity only for an item with a known plural phrase ---------------------------------------------
for key in ('rugzak', 'sleutelring', 'lantaarn'):
    game = new_game('d1-unique', coins=1000)
    before = snap(game)
    say(game, f'koop 2 {key}')
    check(snap(game) == before, key)
none = {**foundation.SHOP['brood'], 'id': 'brood'}
for record, ok in (({'nl': 'het brood'}, True),                      # unknown `countable`, lexicon plural known
                   ({'nl': 'het brood', 'countable': False}, False),  # mass, no plural
                   ({'nl': 'het drinkwater', 'countable': False, 'plural': 'porties drinkwater'}, True),
                   ({'nl': 'het zzzvorp'}, False),                    # unknown `countable`, no plural known
                   ({'nl': 'het zzzvorp', 'countable': True}, False),   # countable without a plural: no {item_count}
                   ({'nl': 'het zzzvorp', 'countable': True, 'plural': 'zzzvorpen'}, True),
                   ({'nl': 'Prisma', 'proper': True, 'countable': True}, False)):
    with patch.dict(objects.catalogs()['items'], {'d1_probe': record}), \
            patch.dict(foundation.SHOP, {'d1_probe': {**record, 'name': record['nl'], 'price': 1}}):
        check(foundation.countable_for_quantity(terminal.fresh(), 'd1_probe') is ok, record)

# --- the echo: count, {item_count}, total price ---------------------------------------------------------------------------------
echo.use_content(fixture_content())
try:
    game = new_game('d1-echo', coins=500)
    text = say(game, 'koop 3 brood')
    check(any(line.startswith(prefix) for line in text.splitlines() for prefix in ('Je koopt 3 broden', 'Voor 24', 'Je rekent', 'Je neemt', 'Je legt')), text)
    check('24' in text and 'broden' in text, text)
    single = say(game, 'koop brood')
    check('broden' not in single and 'brood' in single, single)   # bare koop passes no count: the {item_count} variants drop out
    word = say(game, 'koop vijf appels')
    check('5 appels' in word or '5 appels' in word.replace('vijf', '5'), word)
    # a typed count: `{count:woord}` fills through the real koop path (count is number(n), not a plain int)
    typed = fixture_content()
    typed['echo']['koop'] = ['Je telt {count:woord} stuks af.']
    echo.use_content(typed)
    text = say(new_game('d1-typed', coins=500), 'koop 3 brood')
    check('Je telt drie stuks af.' in text, text)
    echo.use_content(fixture_content())
    text = say(new_game('d1-uit', coins=500, echo='uit'), 'koop 2 broden')
    check('Je koopt' not in text and text.startswith(foundation.CONTENT.text('buy_count_message', items='2 broden', price='16 koperstukken')), text)
finally:
    echo.use_content(None)

def selling(key):
    return next(r for r in foundation.SHOP_ROOMS if r in terminal.ROOMS and foundation.SHOP_ROOMS[r] != 'awning'
                and key in foundation.market_items(r, terminal.fresh()))


# --- real content: a count above 1 never uses a variant that describes one item ---------------------------------------------------
check(echo.fits_count('Je koopt {item} voor {price}.', None) and echo.fits_count('Je koopt {item} voor {price}.', 1))
check(not echo.fits_count('Je koopt {item} voor {price}.', 3) and echo.fits_count('Je koopt {item_count}.', 3)
      and echo.fits_count('Je koopt {count} stuks.', 2))
check(sum(1 for template in echo.variants_of(echo.content()['echo']['koop']) if echo.fits_count(echo.variant_text(template), 3)) >= echo.COUNT_MINIMUM)
SINGULAR = {'brood': ('een brood', 'het brood'), 'lampolie': ('een flesje lampolie',), 'gerstpap': ('een portie gerstpap',),
            'appel': ('een appel',)}
for seed in range(40):
    for key, command, n, plural in (('brood', 'koop 3 brood', 3, 'broden'), ('lampolie', 'koop 3 flesjes lampolie', 3, 'flesjes lampolie'),
                                    ('gerstpap', 'koop 2 porties gerstpap', 2, 'porties gerstpap'), ('appel', 'koop vier appels', 4, 'appels')):
        echo.seed(seed)
        game = new_game(f'd1-real-{key}', coins=900)
        game.s['room'] = selling(key)
        text = say(game, command)
        first = text.splitlines()[0]
        check(not any(word in first for word in SINGULAR[key]), command, seed, first)
        check(f'{n} {plural}' in first or str(n) in first or {2: 'twee', 3: 'drie', 4: 'vier'}[n] in first, command, seed, first)
        check(goods(game, key) == n, command)
# count 1 and bare koop keep every variant: a singular line is possible
seen = set()
for seed in range(60):
    echo.seed(seed)
    game = new_game('d1-real-one', coins=900)
    seen.add(say(game, 'koop brood').splitlines()[0])
check(any('brood' in line and 'broden' not in line for line in seen), seen)

# --- the plural head noun alone names the item -----------------------------------------------------------------------------------
stock = {key: foundation.SHOP[key] for key in foundation.SHOP}
fresh = terminal.fresh()
for noun, key in (('reismantels', 'reismantel'), ('bruine reismantels', 'reismantel'), ('wollen sjaals', 'sjaal'), ('sjaals', 'sjaal'),
                  ('reisbroeken', 'reisbroek'), ('stevige reisbroeken', 'reisbroek'), ('mutsen', 'muts'), ('gebreide mutsen', 'muts'),
                  ('lage wandelschoenen', 'wandelschoenen'), ('wandelschoenen', 'wandelschoenen'), ('broden', 'brood'), ('de appels', 'appel'),
                  ('doeken', None), ('zwaarden', None), ('', None)):
    check(foundation.quantity_key(noun, stock, fresh) == key, noun, foundation.quantity_key(noun, stock, fresh))
game = new_game('d1-head', coins=900)
game.s['room'] = selling('reismantel')
say(game, 'koop 2 reismantels')
check(goods(game, 'reismantel') == 2)

# --- the refusal and terse texts get {items}, the counted phrase in digits ------------------------------------------------------------
check(foundation.counted_items(fresh, 'brood', 3) == '3 broden' and foundation.counted_items(fresh, 'lampolie', 2) == '2 flesjes lampolie'
      and foundation.counted_items(fresh, 'brood', 1) == 'een brood', foundation.counted_items(fresh, 'brood', 3))
seen = []
class Spy:
    def __init__(self, inner):
        self.inner = inner

    def text(self, key, **fields):
        if key.startswith('buy_count_'):
            seen.append((key, fields))
        return self.inner.text(key, **fields)

    def __getattr__(self, name):
        return getattr(self.inner, name)


with patch.object(foundation, 'CONTENT', Spy(foundation.CONTENT)):
    say(new_game('d1-items-a', coins=20), 'koop 3 brood')
    game = new_game('d1-items-b', coins=500)
    game.s['foundation']['goods']['appel'] = 14
    say(game, 'koop 3 broden')
    say(new_game('d1-items-c', coins=500, echo='uit'), 'koop 2 broden')
check([(key, fields.get('items')) for key, fields in seen] == [('buy_count_money', '3 broden'), ('buy_count_room', '3 broden'),
                                                               ('buy_count_message', '2 broden')], seen)
check(all('items' in fields and not {'count', 'item'} & fields.keys() for _, fields in seen), seen)   # the texts use {items} only

# --- CR1-5: harbor stock, 999 for water, change in coins, the awning stall --------------------------------------------------------
def at_room(slot, room, coins=500):
    game = new_game(slot, coins=coins)
    game.s['room'] = room
    return game


HARBOR = 'fd_bg_r04'
check(HARBOR in terminal.ROOMS and foundation.harbor_stock(terminal.fresh() | {'room': HARBOR}, 'katoenen doek') == 4)
game = at_room('d1-harbor', HARBOR)
before = snap(game)
text = say(game, 'koop 5 katoenen doeken')               # stock 4: all or nothing
check(snap(game) == before and text.strip() and 'Uitverkocht' not in text, text)
say(game, 'koop 4 katoenen doeken')
check(goods(game, 'katoenen doek') == 4 and foundation.harbor_stock(game.s, 'katoenen doek') == 0)
before = snap(game)
text = say(game, 'koop 2 katoenen doeken')
check(snap(game) == before and text == foundation.CONTENT.text('run_print_28') + '\n', text)   # sold out: the old text
reloaded = terminal.Game('d1-harbor')
check(foundation.harbor_stock(reloaded.s, 'katoenen doek') == 0)

game = at_room('d1-water', selling('water'), coins=5000)
game.s['wilderness']['water'] = 998
before = snap(game)
say(game, 'koop 2 porties drinkwater')
check(snap(game) == before)
game.s['wilderness']['water'] = 997
say(game, 'koop 2 porties drinkwater')
check(game.s['wilderness']['water'] == 999 and 'water' not in game.s['foundation']['goods'])

# change in coins: one gold coin pays 3 breads (24 copper): 7 silver and 6 copper come back (the fewest coins)
game = new_game('d1-change', coins=0)
game.s['foundation']['purse'] = {'goud': 1, 'zilver': 0, 'koper': 0}
text = say(game, 'koop 3 broden')
check(purse.purse_value(game.s['foundation']) == 76 and goods(game, 'brood') == 3, purse.purse_value(game.s['foundation']))
check(game.s['foundation']['purse'] == {'goud': 0, 'zilver': 7, 'koper': 6}, game.s['foundation']['purse'])   # the fewest coins back
check('7' in text and '6' in text, text)

# the awning stall sells only its ware, and only once the awning quest is complete
stall = foundation.awning_trade.STALL
game = at_room('d1-awning-closed', stall)
before = snap(game)
check(say(game, 'koop 2 katoenen doeken').strip() and snap(game) == before)
game = at_room('d1-awning', stall)
game.s['foundation'][foundation.awning_trade.FINAL] = {'complete': True}
ware = foundation.awning_trade.stock(game.s['foundation'])
check(ware in foundation.market_items(stall, game.s), ware)
before = snap(game)
check(say(game, 'koop 2 brood').strip() and snap(game) == before)           # not on this stall
plural = echo.Item(echo.item_record(game.s, ware, foundation.SHOP, foundation.JEWEL)).item_plural()
over = 1 + foundation.harbor_stock(game.s, ware)
say(game, f'koop {over} {plural}')
check(snap(game) == before)                                                      # over the stall's stock: refused whole
say(game, f'koop 2 {plural}')
check(goods(game, ware) == 2 and game.s['foundation']['awning_sales']['items'][ware] == 2, game.s['foundation'].get('awning_sales'))

# --- CR1-1: a reaction about one item is unavailable after `koop 3 ...`; a reaction without an item field stays ---------------------------
check(echo.reaction_fits_count('Dank voor {item}.', None) and echo.reaction_fits_count('Dank voor {item}.', 1))
check(not echo.reaction_fits_count('Dank voor {item}.', 3) and echo.reaction_fits_count('Dank voor {item_count}.', 3)
      and echo.reaction_fits_count('Veel plezier ermee!', 3) and echo.reaction_fits_count('Dank voor {item} en {count}.', 3))
only_item = ['Wat een mooi {item}!']
echo.seed(1)
game = new_game('d1-react', coins=500)
person = {'npc': 'x'}
check(echo.react(game, 'verkoopt', echo.Item({'nl': 'het brood', 'number': 'sg', 'countable': True}), echo.Person(person), {'count': 3},
                 quest_variants=only_item) != 'Wat een mooi het brood!')      # no one-item sentence at count 3
check(echo.pick(game, 'k', only_item, echo.Item({'nl': 'het brood', 'number': 'sg', 'countable': True}), None, {'count': 3}, counted='reaction') is None)
check(echo.pick(game, 'k2', only_item, echo.Item({'nl': 'het brood', 'number': 'sg', 'countable': True}), None, {'count': 1}, counted='reaction') is not None)
for seed in range(30):                      # the real generic reactions print after a counted purchase
    echo.seed(seed)
    game = new_game('d1-react-real', coins=900)
    text = say(game, 'koop 3 broden')
    check('3 broden' in text.splitlines()[0] and len(text.splitlines()) >= 3, text)       # the echo and then the seller's reaction

# --- CR1-2: the unit word of the plural phrase (paar, flesjes, porties) is accepted, in singular or plural -------------------------------------
for noun, key in (('paar wandelschoenen', 'wandelschoenen'), ('paar lage wandelschoenen', 'wandelschoenen'),
                  ('flesje lampolie', 'lampolie'), ('flesjes lampolie', 'lampolie'), ('flesje(s) lampolie', 'lampolie'),
                  ('portie gerstpap', 'gerstpap'), ('porties gerstpap', 'gerstpap'), ('portie groentesoep', 'groentesoep'),
                  ('paar mutsen', None), ('flesje gerstpap', None), ('paar lampolie', None)):
    check(foundation.quantity_key(noun, stock, fresh) == key, noun, foundation.quantity_key(noun, stock, fresh))
game = new_game('d1-unit', coins=900)
game.s['room'] = selling('wandelschoenen')
say(game, 'koop 3 paar wandelschoenen')
check(goods(game, 'wandelschoenen') == 3)
game.s['room'] = selling('lampolie')
say(game, 'koop 2 flesje(s) lampolie')
check(goods(game, 'lampolie') == 2)

# --- CR1-3: a singular count with a plural noun buys one (the echo then models `een brood`); leading zeros read as the number ----------------
for command, n in (('koop een broden', 1), ('koop 1 broden', 1), ('koop 03 brood', 3), ('koop 003 broden', 3), ('koop 010 brood', 10)):
    game = new_game('d1-zero', coins=500)
    say(game, command)
    check(goods(game, 'brood') == n, command, goods(game, 'brood'))
for command in ('koop 00 brood', 'koop 011 brood'):
    game = new_game('d1-zero-refuse')
    before = snap(game)
    check(say(game, command).strip() and snap(game) == before, command)
check(foundation.parse_quantity('03') == 3 and foundation.parse_quantity('0') == 0 and foundation.parse_quantity('x') is None)

# --- CR1-6: more exact refusals ----------------------------------------------------------------------------------------------------------
for command, key in (('koop 2 lantaarns', foundation.CONTENT.text('buy_count_not_countable', item='de lantaarn')),
                     ('koop gebreide mutsen', foundation.CONTENT.text('buy_count_missing')), ('koop mutsen', foundation.CONTENT.text('buy_count_missing')),
                     ('koop appels', foundation.CONTENT.text('buy_count_missing'))):
    game = new_game('d1-exact', coins=900)
    game.s['room'] = selling('lantaarn' if 'lantaarn' in command else 'muts' if 'muts' in command else 'appel')
    before = snap(game)
    text = say(game, command)
    check(text.strip() == key and snap(game) == before, command, text)
    check('geen getal' not in text, text)
check("'gebreide'" not in say(new_game('d1-exact2'), 'koop gebreide mutsen'))

# two goods that share a head noun: ask which one, buy nothing
twins = {'d1_twin_a': {'nl': 'de rode wollen sjaal', 'number': 'sg', 'countable': True, 'pronoun': 'hem', 'plural': 'rode wollen sjaals'},
         'd1_twin_b': {'nl': 'de blauwe wollen sjaal', 'number': 'sg', 'countable': True, 'pronoun': 'hem', 'plural': 'blauwe wollen sjaals'}}
shop_twins = {key: {**record, 'name': record['nl'], 'price': 5, 'buyback': 2} for key, record in twins.items()}
with patch.dict(objects.catalogs()['items'], twins), patch.dict(foundation.SHOP, shop_twins), \
        patch.dict(foundation.SHOP_GROUPS, {foundation.SHOP_ROOMS[MARKET]: (*foundation.SHOP_GROUPS[foundation.SHOP_ROOMS[MARKET]], *twins)}):
    check(foundation.quantity_keys('sjaals', foundation.market_items(MARKET, terminal.fresh()), terminal.fresh()) == ['sjaal', *twins])   # the real wollen sjaal shares the head noun
    check(foundation.quantity_key('sjaals', foundation.market_items(MARKET, terminal.fresh()), terminal.fresh()) is None)
    game = new_game('d1-twin', coins=500)
    before = snap(game)
    text = say(game, 'koop 2 sjaals')
    check(snap(game) == before and all(name in text for name in ('rode wollen sjaal', 'blauwe wollen sjaal', 'wollen sjaal')) and ' of ' in text, text)   # a, b of c (the joiner key has landed)
    check(all(f'de {n}' in text for n in ('rode wollen sjaal', 'blauwe wollen sjaal', 'wollen sjaal')) and ', de ' in text and ' of de ' in text, text)   # TAAL3-6: with the articles
    say(game, 'koop 2 rode wollen sjaals')
    check(goods(game, 'd1_twin_a') == 2, goods(game, 'd1_twin_a'))
check(foundation.join_or(['a', 'b', 'c']) == 'a, b of c' and foundation.join_or(['a', 'b']) == 'a of b' and foundation.join_or(['a']) == 'a')

print(f'PASS: koop <aantal> <ding> ({CHECKS} checks)')
