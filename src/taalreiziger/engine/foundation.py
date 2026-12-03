"""V10.0 pilot: terminal commerce, travel and evidence-based Dutch tasks.

All priced actions use integer copper. Language results record only verified
factual-choice evidence, never grammatical proficiency.
"""
from __future__ import annotations
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)
# The copper value of one coin of each type; the purse module reads the same registry entries (a test compares them).
STARTING_WALLET = economy_money('other', 'new_character.starting_wallet', 'amount')   # a Money: 3 goudstukken
SILVER_RATE = economy_amount('other', 'coins.zilverstuk', 'amount')
GOLD_RATE = economy_amount('other', 'coins.goudstuk', 'amount')

from collections import Counter
from taalreiziger.records import objects
from taalreiziger.records.transport import link_index, read_definition

from taalreiziger.engine.world_clock import advance_clock, clean_clock, clock_minutes
from taalreiziger.language.answer_quality import normalize, strip_article

from taalreiziger.engine import answer_fields, echo, transit
from taalreiziger.engine import capacity, careers, purse
from taalreiziger.engine import money as money_format
from taalreiziger.engine import lighting, reward_perks, shop_display
from taalreiziger.quests import owned_mount
from taalreiziger.quests import awning_trade

from taalreiziger.engine.professions import PROFESSIONS, JOBS as PROFESSION_JOBS

SHOP_LAYOUT = objects.placements('shops.json')
SHOP_GROUPS = SHOP_LAYOUT['stock']
SHOP_ROOMS = SHOP_LAYOUT['markets']
FIND_ITEMS = SHOP_LAYOUT['finds']


def trade_record(key):
    record = dict(objects.item(key))
    record['name'] = record.pop('nl')
    return record


SHOP = {key: trade_record(key) for stock in SHOP_GROUPS.values() for key in stock}
DAILY_STOCK = SHOP_LAYOUT['daily_stock']
HARBOR_GOODS = {key: {**SHOP[key], 'stock': DAILY_STOCK[key]} for key in DAILY_STOCK}
SHOP.update(HARBOR_GOODS)
KITCHEN_MENU = {key: SHOP[key] for key in SHOP_GROUPS['kitchen']}
JEWEL = {key: trade_record(key) for key in FIND_ITEMS}
FIND_SPOTS = {room for setup in FIND_ITEMS.values() for room in setup['rooms']}
MARKETS = {room for room, group in SHOP_ROOMS.items() if group != 'kitchen'}
HARBOR_MARKET = 'fd_bg_r04'
KITCHEN_COUNTER = 'ca_meal_counter'
GUILDS = {'fd_wd_guild','fd_nw_guild','fd_df_guild','fd_ls_guild','fd_ll_guild','fd_am_guild','fd_tr_r08','fd_yt_r08','fd_lo_r08','fd_mi_r08'}
JOBS = [
    {'text':CONTENT.text('jobs_1_text'),'answers':list(CONTENT.answers('jobs_1_answers')),'skill':'hoeveelheden'},
    {'text':CONTENT.text('jobs_2_text'),'answers':list(CONTENT.answers('jobs_2_answers')),'skill':'openingstijden'},
    {'text':CONTENT.text('jobs_3_text'),'answers':list(CONTENT.answers('jobs_3_answers')),'skill':CONTENT.text('jobs_3_skill')},
    {'text':CONTENT.text('jobs_4_text'),'answers':list(CONTENT.answers('jobs_4_answers')),'skill':'tijdsaanduidingen'},
]
ROUTES = {
    'gewone': {'price':economy_amount('transport', 'foundation.gewone.price', 'fare'), 'hours':48},
    'snelle': {'price':economy_amount('transport', 'foundation.snelle.price', 'fare'), 'hours':24},
}
# The descriptions quote the fare: the template field `price` comes from the same registry amount as the payment.
ROUTES['gewone']['description'] = CONTENT.text('routes_gewone_description', price=ROUTES['gewone']['price'])
ROUTES['snelle']['description'] = CONTENT.text('routes_snelle_description', price=ROUTES['snelle']['price'])
# Service endpoints, fares and times live in resources/data/transport/.
caravans = read_definition('caravans.json')
STOP_NAMES = caravans['stops']
STOPS = set(STOP_NAMES)
ROAD_LINKS = link_index(STOP_NAMES, caravans['legs'], lambda leg: {
    'hours': leg['hours'], 'price': leg['price'],
})
NORTHERN_STOPS = {stop: STOP_NAMES[stop] for stop in ('fd_av_stop', 'fd_su_stop', 'fd_fe_stop')}

MARKETS.update({'fd_bg_r04', 'fd_sm_r04', 'fd_ca_r05', 'fd_ev_r01',
                'fd_av_rest', 'fd_su_provisions', 'fd_fe_market'})
GUILDS.update({'fd_bg_r05', 'fd_sm_r05', 'fd_ca_r06', 'fd_ev_r02',
               'fd_av_stop', 'fd_su_gatehouse', 'fd_fe_workbench'})


def travel_options(origin):
    return ROAD_LINKS.get(origin, {})


COASTAL = read_definition('coastal_services.json')
PORTS = COASTAL['ports']
horses = read_definition('horses.json')
RIDE_STABLES = horses['stables']
RIDE_LINKS = link_index(RIDE_STABLES, horses['legs'], lambda leg: (leg['fare'], leg['hours']))
RIDE_FARE, RIDE_HOURS = RIDE_LINKS['fd_wd_hire_stable']['fd_ll_hire_stable']
RECOVERY_SITES = GUILDS | STOPS | PORTS.keys() | RIDE_STABLES.keys()
TRAVEL_KINDS = (*ROUTES, 'boot', 'paard')


def travel_services(origin, *, save=None):
    """Return actual services from the current stop, with stable destination IDs."""
    for target, base in travel_options(origin).items():
        for kind, surcharge, hours in (
            ('gewone', 0, base['hours']), ('snelle', economy_amount('transport', 'caravan.fast_surcharge', 'fare'), max(12, base['hours']//2))
        ):
            fare = reward_perks.caravan_fare(save, kind, base['price'] + surcharge)
            yield target, kind, 'road', fare, hours
    for line in COASTAL['lines']:
        first, second = line['ports']
        if origin in (first, second):
            target = second if origin == first else first
            yield target, 'boot', 'coastal', line['fare'], line['hours']
    for target, (fare, hours) in RIDE_LINKS.get(origin, {}).items():
        yield target, 'paard', 'riding', fare, hours


def destination_name(room):
    if room in PORTS:
        return PORTS[room]['city']
    if room in RIDE_STABLES:
        return RIDE_STABLES[room]
    return STOP_NAMES[room]


# The names a player may give the receiver of the contract delivery (`opdracht afleveren <ontvanger>`).
CONTRACT_RECEIVERS = frozenset({'fien','bibliothecaris fien'})

CONTRACT = {
  'quest_id':'fd_compare_caravans','title':CONTENT.text('contract_title'),
  'story_goal':CONTENT.text('contract_story_goal'),
  'cefr_target':'A2','language_objectives':[CONTENT.text('contract_language_objectives_1'),CONTENT.text('contract_language_objectives_2'),CONTENT.text('contract_language_objectives_3')],
  'transfer_scenario':CONTENT.text('contract_transfer_scenario'),
  'input_evidence':[CONTENT.text('contract_input_evidence_1', price=ROUTES['gewone']['price']),
                    CONTENT.text('contract_input_evidence_2', price=ROUTES['snelle']['price']),
                    CONTENT.text('contract_input_evidence_3')],
  'player_language_action':CONTENT.text('contract_player_language_action'),
  'validation_contract':CONTENT.text('contract_validation_contract'),
  'feedback':CONTENT.feedback('contract_feedback'),
  'recovery':CONTENT.text('contract_recovery'),
  'reward':economy_amount('quests', 'foundation.contract.reward', 'reward'),   # the value in copper
  'reward_money':economy_money('quests', 'foundation.contract.reward', 'reward'),   # the same reward in its registry coin
  'skill_tags':['prijs','tijd','vergelijken',CONTENT.text('contract_skill_tags_4')],
  'educational_checks':[CONTENT.text('contract_educational_checks_1'),CONTENT.text('contract_educational_checks_2'),CONTENT.text('contract_educational_checks_3'),CONTENT.text('contract_educational_checks_4'),CONTENT.text('contract_educational_checks_5'),CONTENT.text('contract_educational_checks_6'),CONTENT.text('contract_educational_checks_7')],
}

def fresh():
    return {'purse':purse.starting(STARTING_WALLET),'goods':{},'bag':[], 'has_bag':False, 'keyring': [],'found':[],
            'career':careers.fresh(),'job_index':0,'job_pending':False,'job_info':None,'profession':'koerier','profession_xp':{},'job_days':{},'quest_state':'not_started',
            'quest_attempts':0,'learning_evidence':[],'journeys':[], 'museum_dossier':'not_started','museum_attempts':0}

def initialize(s):
    s.setdefault('foundation',{})
    f=s['foundation']
    if 'purse' not in f and 'coins' in f:       # an old save: its integer `coins` becomes that many koperstukken
        f['purse']=purse.from_legacy(f['coins'])
    f.pop('coins',None)
    for k,v in fresh().items():
        if k == 'career':
            continue
        f.setdefault(k, v)
    if f.get('profession') not in PROFESSIONS:
        f['profession'] = 'koerier'
    if not isinstance(f.get('job_days'), dict):
        f['job_days'] = {}
    if not isinstance(f.get('learning_evidence'), list):
        f['learning_evidence'] = []
    careers.migrate(f)
    if reward_perks.earned(s, reward_perks.TRAVEL_PACK):
        f['has_bag'] = True
    return f

def clean(s):
    f=initialize(s)
    f['purse']=purse.normalise(f['purse'], economy_amount('other', 'wallet.maximum', 'amount'))
    f['goods']={k:max(0,min(999,int(v))) for k,v in f['goods'].items() if k in SHOP and k not in {'rugzak', 'water'}}
    f['bag'] = [key for key in f['bag'] if packable(s, key)][:reward_perks.pack_capacity(s)]
    f['keyring'] = list(dict.fromkeys(objects.keyring_contents(s)))
    if f['goods'].get('sleutelring'):
        f['goods']['sleutelring'] = 1
    f['found']=[k for k in f['found'] if k in JEWEL]
    if not f['has_bag']:f['bag']=[]
    if not isinstance(f.get('profession_xp'),dict):f['profession_xp']={}
    return f


def finish_paid_quest(s, profession, reward, evidence):
    f = initialize(s)
    purse.receive(f, reward)
    f['profession_xp'][profession] = f['profession_xp'].get(profession, 0) + 1
    f['learning_evidence'].append(evidence)


# The contract answer `gewone <fare> <days>` (the fare as digits, words, with noun or abbreviation: spec 03, 3.6).
CONTRACT_ANSWER_TEMPLATES = tuple(' '.join(('gewone', answer_fields.field_ref('price'), days)) for days in ('2', 'twee'))


def contract_fare():
    """The fare of the ordinary caravan as an amount for the answer fields."""
    return money_format.money(ROUTES['gewone']['price'], 'koper')


def contract_echo():
    """(answer echo, reaction) variants of the accepted contract; () while the content has none (PENDING_KEYS)."""
    try:
        choice = CONTENT.variants('echo_contract_choice')
    except KeyError:
        choice = ()
    try:
        reaction = CONTENT.variants('reaction_contract_accepted')
    except KeyError:
        reaction = ()
    return choice, reaction


def _contract_reply(choice):
    """The reply without the filler words: `de`, `karavaan`, `dagen` and the old `koper`."""
    tokens = normalize(choice).split()
    if tokens and tokens[0] == 'de':
        tokens = tokens[1:]
    if len(tokens) > 1 and tokens[1] == 'karavaan':
        tokens.pop(1)
    return ' '.join(word for word in tokens if word not in {'koper', 'dagen'})


def coin_label(n):
    """The copper amount with its coin word: a wrapper over the money formatter, form `cijfer` (spec 03, section 3.3)."""
    return money_format.label(n)


def format_goods(f):
    lines=[]
    for k,amount in sorted(f['goods'].items()):
        if amount:lines.append(CONTENT.text('format_goods', value=SHOP[k]['name'], amount=amount))
    for k in f.get('found',[]):lines.append(JEWEL[k]['name'])
    return ', '.join(lines) if lines else CONTENT.text('format_goods_return')

def packable(save, key):
    item = objects.catalogs()['items'].get(objects.inventory_reference(save, key))
    # a bag (the rugzak, the reizigersrugzak: it has a `capacity`) never goes into a bag
    return bool(item and item.get('type') not in {'water', 'container'} and item.get('kind') != 'key' and 'capacity' not in item)


def bag_key(save, subject, keys):
    name = strip_article(subject)
    catalog = objects.catalogs()['items']
    matches = []
    for key in dict.fromkeys(keys):
        reference = objects.inventory_reference(save, key)
        label = catalog.get(reference, {}).get('nl', key)
        if name in (key, reference, strip_article(label)):
            matches.append(key)
    return matches


def container_contents(save, container):
    trade = save['foundation']
    if container == 'rugzak':
        bag = trade['bag']
        references = Counter(objects.inventory_reference(save, key) for key in bag)
        contents = [objects.stack_label(objects.item(key)['nl'], count) for key, count in references.items()]
        slots = len(bag)
        capacity = reward_perks.pack_capacity(save)
    else:
        contents = [objects.item(objects.inventory_reference(save, key))['nl']
                    for key in objects.keyring_contents(save)]
        slots = len(contents)
        capacity = SHOP['sleutelring']['capacity']
    return CONTENT.text('container_contents_return', value=container.capitalize(), slots=slots, capacity=capacity) + (
        ', '.join(contents) if contents else CONTENT.text('container_empty')
    )


def keyring_action(game, command):
    verb, _, rest = command.partition(' ')
    subject, _, container = rest.rpartition(' ')
    subject = subject.removesuffix(' de')
    if container != 'sleutelring':
        return False
    subject, _, direction = subject.rpartition(' ')
    adding = verb in {'hang', 'leg'} and direction in {'aan', 'in'}
    removing = verb == 'haal' and direction in {'van', 'uit'}
    if not (adding or removing):
        return False
    save = game.s
    if not save['foundation']['goods'].get('sleutelring'):
        print(CONTENT.text('keyring_action_print_3'))
        return True
    ring = save['foundation']['keyring']
    source, destination = (save['inventory'], ring) if adding else (ring, save['inventory'])
    catalog = objects.catalogs()['items']
    name = strip_article(subject)
    matches = []
    for key in source:
        reference = objects.inventory_reference(save, key)
        item = catalog.get(reference, {})
        if item.get('kind') == SHOP['sleutelring']['accepts'] and name in (
            key, reference, strip_article(item['nl'])
        ):
            matches.append((key, item['nl']))
    if not matches:
        print(CONTENT.text('keyring_action_print_4') if adding
              else CONTENT.text('keyring_action_print_5'))
    elif len(matches) > 1:
        print(CONTENT.text('keyring_action_print_8_message', value=CONTENT.text('keyring_action_print_9').join((key for key, _ in matches))))
    elif adding and len(ring) >= SHOP['sleutelring']['capacity']:
        print(CONTENT.text('keyring_action_print_7'))
    else:
        if not adding and not capacity.room_for(save):
            return True
        key, label = matches[0]
        source.remove(key)
        destination.append(key)
        game.save()
        print(CONTENT.text('keyring_action_print', label=label) if adding
              else CONTENT.text('keyring_action_print_2', label=label))
    return True


def market_items(location, save=None):
    group = SHOP_ROOMS.get(location)
    if group == 'awning':
        key = awning_trade.stock(save['foundation']) if save else None
        return {key: SHOP[key]} if key else {}
    if group == 'harbor':
        return {key: SHOP[key] for key in (*SHOP_GROUPS['standard'], *SHOP_GROUPS['harbor'])}
    return {key: SHOP[key] for key in SHOP_GROUPS.get(group, ())}


def trade_key(subject, stock):
    name = strip_article(subject)
    if name in stock:
        return name
    return next((key for key, item in stock.items() if strip_article(item['name']) == name), name)


# D1 (`koop <aantal> <ding>`): the quantity helpers. The keys are the writer's; until the content has them an English
# placeholder is printed (a missing key must not crash the shop).
MAX_QUANTITY = 10


def parse_quantity(word):
    """The quantity of `koop <aantal> <ding>`: an int 1..10 (digits or a number word); 0 when it is a number outside
    1..10; None when it is not a number. Leading zeros in digits are ignored (`03` is 3)."""
    from taalreiziger.language.numbers import parse_number
    if word.isascii() and word.isdigit() and len(word) <= 12:
        word = str(int(word))
    n = parse_number(word)
    if n is None:
        return None
    return n if 1 <= n <= MAX_QUANTITY else 0


def same_unit(word, unit):
    """The player's unit word is the item's own (*paar*, *flesjes*, *porties*), its singular (*flesje*, *portie*) or the
    echo's *flesje(s)* form: the letters alone read as the plural unit."""
    letters = ''.join(ch for ch in word if ch.isalpha())
    return unit in (word, letters) or word + 's' == unit


def quantity_keys(noun, stock, save, counted=False):
    """The stock keys a counted noun names (a list: one key, none, or several when a head noun is shared): the singular
    name (as `trade_key`), the item's plural phrase, the plural head noun alone (*reismantels* for *bruine
    reismantels*), and the plural phrase with its unit word (*paar lage wandelschoenen*, *flesjes lampolie*) either
    left out or in the singular, with the singular name, the plural rest or the head noun after it. A head noun also
    names a compound that ends in it (*doeken*: *katoenen doeken* and *zeildoeken*). With `counted` (a count came first)
    the singular head noun names an item too (`koop 2 doek`, PT1-3), so a shared head asks `buy_which`."""
    key = trade_key(noun, stock)
    if key in stock:
        return [key]
    name = strip_article(noun)
    words = name.split()
    exact, heads = [], []
    for candidate in stock:
        item = echo.Item(echo.item_record(save, candidate, SHOP, JEWEL))
        plural = item.item_plural()
        if not plural:
            continue
        plural = strip_article(plural)
        if plural == name:
            exact.append(candidate)
            continue
        rest = plural.split()
        unit = rest[0] if len(rest) > 1 and echo.head_noun(plural) != rest[0] else None
        if unit and len(words) > 1 and same_unit(words[0], unit):
            tail = ' '.join(words[1:])
            if tail in {' '.join(rest[1:]), echo.head_noun(' '.join(rest[1:])), strip_article(SHOP[candidate]['name'])}:
                exact.append(candidate)
                continue
        head = echo.head_noun(plural)
        singular = echo.head_noun(strip_article(SHOP[candidate]['name'])) if counted else None
        if name == head or (len(words) == 1 and len(name) >= 4 and (head.endswith(name) or (singular and singular.endswith(name)))):
            heads.append(candidate)
    return exact or heads


def quantity_key(noun, stock, save):
    """The one stock key of `quantity_keys`, or None when it names none or several."""
    found = quantity_keys(noun, stock, save)
    return found[0] if len(found) == 1 else None


def join_or(names):
    """*a, b of c*: the options of a question, with Dutch *of* before the last (the word is the writer's, `buy_which_or`)."""
    names = list(names)
    return names[0] if len(names) == 1 else CONTENT.text('run_print_108').join(names[:-1]) + CONTENT.text('buy_which_or') + names[-1]


def refuse_need(kind):
    """Eating at 0% hunger or drinking at 0% thirst is refused without using the item up (PT1-6)."""
    if kind == 'hunger':
        print(CONTENT.text('not_hungry'))
    else:
        print(CONTENT.text('not_thirsty'))


def bought_apples(save):
    """How many bought apples the player carries."""
    return clean(save)['goods'].get('appel', 0)


def use_bought_apple(save):
    clean(save)['goods']['appel'] -= 1


def eat_usage():
    """Bare `eet`: say what to type (PT1-1); it used to print nothing."""
    print(CONTENT.text('eat_usage'))


def counted_items(save, key, amount):
    """The counted phrase of a purchase for the refusal and terse texts (`{items}`): *3 broden*, digits; *een brood*
    at 1; the item's definite name when the item has no plural phrase."""
    record = echo.item_record(save, key, SHOP, JEWEL)
    return echo.Item(record).counted_digits(amount) or (SHOP.get(key) or JEWEL[key])['name']


def countable_for_quantity(save, key):
    """Decision D1 / CR1-2: a quantity above 1 only for an item whose plural phrase is known
    (`plural` field, or for an item with no `countable` data the lexicon plural); without a plural there is no {item_count}.
    `countable: true` without a plural, unknown `countable` with no plural, `countable: false` without `plural`, proper names, and the unique things (backpack, lantern, key ring) refuse."""
    if key in {'rugzak', lighting.LANTERN, 'sleutelring'}:
        return False
    item = echo.Item(echo.item_record(save, key, SHOP, JEWEL))
    if item.proper:
        return False
    return item.item_plural() is not None




SELL_RANGE, SELL_MISSING, SELL_INVALID = 1, 2, 3      # the refusals of `sell_lookup`


def sell_lookup(bits, goods, save, found=()):
    """The trade goods a `verkoop` command names: (keys, quantity, refusal). `quantity` is None for a plain sale;
    `refusal` is SELL_RANGE, SELL_MISSING or SELL_INVALID (None: no refusal) for a count of 0 or above 10, a plural with no count, or a count that is not a number.
    Parsed as `koop` does: the plain name first (`een brood` is an article, not a count), then a count and a noun
    (singular, plural, or a plural head noun). The goods the player holds loose are tried first; only when none of them
    fits, every trade good, so the refusals can name the item."""
    both = SHOP | JEWEL
    rest = ' '.join(bits[1:])
    key = trade_key(rest, both)
    if key in both:
        return [key], None, None
    if len(bits) < 2:
        return [], None, None
    number = parse_quantity(bits[1]) if len(bits) >= 3 else None
    noun = ' '.join(bits[2:])
    if number is not None:
        single = trade_key(noun, both)
        if single in both:
            return ([], None, SELL_RANGE) if number == 0 else ([single], number, None)
        for code in found:      # a found item by its plural (`verkoop 2 oude munten`): the count is refused later, it is unique
            plural = echo.Item(echo.item_record(save, code, SHOP, JEWEL)).item_plural() if code in JEWEL else None
            if plural and strip_article(plural) == noun:
                return ([], None, SELL_RANGE) if number == 0 else ([code], number, None)
    held = {code: item for code, item in SHOP.items() if goods.get(code, 0) > 0}
    for pool in (held, SHOP):
        counted = quantity_keys(noun, pool, save) if len(bits) >= 3 else []
        if not counted and number is not None:
            counted = quantity_keys(noun, pool, save, counted=True)
        if counted and number is not None:
            return ([], None, SELL_RANGE) if number == 0 else (counted, number, None)
        plural_rest = quantity_keys(rest, pool, save)
        if plural_rest:
            return plural_rest, None, SELL_MISSING      # the keys come with the refusal: `verkoop broden` with none held says so
        if counted:
            return [], None, SELL_INVALID
    if len(bits) >= 4 and bits[1:3] == ['een', 'paar']:      # TAAL1-5: `een paar` is vague, so the count is asked for (a unit word such as the *paar* of shoes is handled above)
        for pool in (held, SHOP):
            vague = quantity_keys(' '.join(bits[3:]), pool, save) or quantity_keys(' '.join(bits[3:]), pool, save, counted=True)
            if vague:
                return vague, None, SELL_MISSING
    singular = quantity_keys(rest, held, save, counted=True) if number is None or len(bits) < 3 else []
    if singular:
        return singular, None, None      # TAAL1-5: `verkoop doek` for a held *katoenen doek* (a shared head noun asks `sell_which`)
    return [], None, None



SELL_POSSESSIVES = frozenset({'mijn', 'jouw', 'je'})


def sell_none_owned_plural(save, keys, bits):
    """The `{plural}` of `sell_none_owned`: the item's plural phrase when one item is meant, else the typed noun."""
    if len(keys) == 1:
        plural = echo.Item(echo.item_record(save, keys[0], SHOP, JEWEL)).item_plural()
        if plural:
            return strip_article(plural)
    words = list(bits[1:])
    if words[:2] == ['een', 'paar'] and len(words) > 2:
        words = words[2:]
    elif len(words) > 1 and parse_quantity(words[0]) is not None:
        words = words[1:]
    return strip_article(' '.join(words))


def holds_none(s, keys):
    """True when the player has no copy at all (loose, worn, in the rugzak, found) of any of `keys`. Drinking water and the
    kitchen's meals are never "held" in the goods: their own refusals answer, so they are not counted as missing here."""
    f = s['foundation']
    if any(code == 'water' and s['wilderness']['water'] > 0 or code in KITCHEN_MENU for code in keys):
        return False
    return bool(keys) and not any(f['goods'].get(code, 0) > 0 or code in f['found'] or code in f['bag'] for code in keys)


def market_sales_record(location):
    if location in ('fd_bg_r04', awning_trade.STALL):
        return 'awning_sales' if location == awning_trade.STALL else 'harbor_sales'
    return f'shop_sales:{location}'


def harbor_stock(s, key):
    day = clean_clock(s['worldClock'])['day']
    ledger = initialize(s).get(market_sales_record(s['room']), {})
    sold = ledger.get('items', {}).get(key, 0) if ledger.get('day') == day else 0
    return HARBOR_GOODS[key]['stock'] - sold


CONTRACT_WINDOW = 3 * 24 * 60


def parcel_held(save):
    """The delivery contract holds a parcel until it is handed in."""
    return save['foundation']['quest_state'] == 'delivery'


def status_label():
    return CONTENT.text('status_delivery')


def parcel_handed_in(save):
    return save['foundation']['quest_state'] == 'complete'


def parcel_due(foundation):
    deadline = foundation.get('quest_due')
    if deadline is not None and foundation.get('extension_used'):
        deadline += reward_perks.EXTENSION_HOURS * 60
    return deadline


def offer_text():
    return (CONTENT.text('offer_text_return_2', reward=CONTRACT['reward_money'])
            + '\n'.join(x['description'] for x in ROUTES.values())+CONTENT.text('offer_text_return'))

def finish_journey(game, journey, minutes, change=''):
    """`change`: the change line of the payment, printed right after the journey line that names the price."""
    save = game.s
    state = save['foundation']
    advance_clock(save, minutes)
    target = journey['to']
    save['room'] = target
    if target not in save['visited']:
        save['visited'].append(target)
    journey['arrival_clock'] = dict(save['worldClock'])
    state['journeys'] = [*state['journeys'], journey][-100:]
    state.pop('transit', None)
    game.save()
    mode = {'coastal': 'met de boot', 'road': 'met de karavaan', 'riding': 'te paard'}[journey['medium']]
    print(CONTENT.text('finish_journey_print', value=journey['hours'], mode=mode, value_3=destination_name(target), value_4=coin_label(journey['price'])))
    if change:
        print(change)
    if journey['kind'] == 'eigenpaard':
        print(CONTENT.text('finish_journey_print_2'))
    elif journey['medium'] == 'riding':
        print(CONTENT.text('finish_journey_print_3'))
    game.look(arriving=True)


def run(g, raw):
    """Handle commerce and geography; return True iff command was handled."""
    s=g.s;f=clean(s);loc=s['room'];bits=raw.split();cmd=bits[0]
    if owned_mount.handle(g, raw, RIDE_STABLES, RIDE_LINKS, finish_journey):
        return True
    if raw == 'verder':
        trip = f.get('transit')
        if trip:
            journey = {**trip['journey'], 'transit_scene': trip['scene'], 'transit_resolved': trip['resolved']}
            finish_journey(g, journey, trip['remaining'])
        else:
            print(CONTENT.text('run_print_17'))
        return True
    if cmd=='dossier':
        # New one-off Dutch reading and source-evaluation job: dates, witnesses,
        # direct observation vs reported information. Never grades free grammar.
        gallery='fd_wd_memorial_gallery';museum='fd_wd_museum'
        state=f.get('museum_dossier','not_started')
        exhibit=(
            CONTENT.text('run_exhibit'))
        if raw=='dossier start':
            if loc!=gallery:
                print(CONTENT.text('run_print_62'));return True
            if state=='complete':print(CONTENT.text('run_print_63'));return True
            if state=='not_started':f['museum_dossier']='first';g.save()
            print(CONTENT.text('run_print_64_message', exhibit=exhibit))
            return True
        if raw in {'dossier','dossier lees'}:
            if state=='not_started':print(CONTENT.text('run_print_65'));return True
            if state=='complete':print(CONTENT.text('run_print_66'));return True
            if loc not in {gallery,museum}:print(CONTENT.text('run_print_67'));return True
            if state=='first':print(exhibit)
            elif state=='second':
                print(CONTENT.text('run_print_91'))
            else:print(CONTENT.text('run_print_92'))
            return True
        if raw.startswith('dossier antwoord '):
            if loc!=gallery:print(CONTENT.text('run_print_68'));return True
            if state in {'not_started','complete'}:print(CONTENT.text('run_print_69'));return True
            if state not in {'first','second'}:print(CONTENT.text('run_print_70'));return True
            tokens=raw.split()[2:];f['museum_attempts']=f.get('museum_attempts',0)+1
            expected=['a','1917','zelf'] if state=='first' else ['b','1944','horen']
            if tokens!=expected:
                print(CONTENT.text('run_print_71'))
                g.save();return True
            f['museum_dossier']='second' if state=='first' else 'ready'
            g.save();
            if state=='first':print(CONTENT.text('run_print_72'))
            else:print(CONTENT.text('run_print_73'))
            return True
        if raw=='dossier inleveren':
            if loc!=museum:print(CONTENT.text('run_print_74'));return True
            if state!='ready':print(CONTENT.text('run_print_75'));return True
            f['museum_dossier']='complete';purse.receive(f, economy_money('quests', 'lesson:dossier', 'reward'))
            f['learning_evidence'].append({'task':'museum_sources_1917_1944','skill':CONTENT.text('run_skill'),
                'result':CONTENT.feedback('run_result'),
                'attempts':f['museum_attempts'],'assessment_limits':CONTENT.text('run_assessment_limits')})
            g.save();print(CONTENT.text('run_print_18', reward=economy_money('quests', 'lesson:dossier', 'reward')))
            return True
        print(CONTENT.text('run_print_9'))
        return True
    if cmd == 'eet':
        name = ' '.join(bits[1:]).removeprefix('de ').removeprefix('een ')
        if name in KITCHEN_MENU:
            menu_item = KITCHEN_MENU[name]
            if f['goods'].get(name, 0) < 1:
                print(CONTENT.text('run_print_105_message', name=name))
                return True
            if s['wilderness']['hunger'] < 1:
                refuse_need('hunger');return True
            f['goods'][name] -= 1
            s['wilderness']['hunger'] = max(0, s['wilderness']['hunger'] - menu_item['relief'])
            g.save()
            if not echo.act(g, 'eet', item=echo.item_record(s, name, SHOP), need_left=s['wilderness']['hunger']):
                print(CONTENT.text('run_print_94_message', value=menu_item['name']))
            return True
    if raw in {'eet brood','eet het brood','eet een brood'}:
        if f['goods'].get('brood',0)<1:print(CONTENT.text('run_print_19'));return True
        if s['wilderness']['hunger']<1:refuse_need('hunger');return True
        f['goods']['brood']-=1;s['wilderness']['hunger']=max(0,s['wilderness']['hunger']-35)
        g.save()
        if not echo.act(g, 'eet', item=echo.item_record(s, 'brood', SHOP), need_left=s['wilderness']['hunger']):
            print(CONTENT.text('run_print_10'))
        return True
    if raw in {'eet gekochte appel','eet appel uit tas','eet een gekochte appel'}:
        if f['goods'].get('appel',0)<1:print(CONTENT.text('run_print_20'));return True
        if s['wilderness']['hunger']<1:refuse_need('hunger');return True
        f['goods']['appel']-=1;s['wilderness']['hunger']=max(0,s['wilderness']['hunger']-25)
        g.save()
        if not echo.act(g, 'eet', item=echo.item_record(s, 'appel', SHOP), need_left=s['wilderness']['hunger']):
            print(CONTENT.text('run_print_11'))
        return True
    if raw in {'geld','beurs'}:
        if purse.purse_value(f) == 0:print(money_format.purse_text(purse.purse_of(f)));return True
        print(CONTENT.text('run_print_77_message', purse=money_format.purse.of(purse.purse_of(f))));return True
    if loc == awning_trade.STALL and cmd in {'koop', 'verkoop', 'winkel', 'prijzen'} and not awning_trade.stock(f):
        print(CONTENT.text('run_print_12'))
        return True
    if raw in {'winkel','prijzen'}:
        if loc in RIDE_STABLES and loc not in SHOP_ROOMS:
            return owned_mount.handle(g, CONTENT.text('run_return'), RIDE_STABLES, RIDE_LINKS, finish_journey)
        if loc not in SHOP_ROOMS:print(CONTENT.text('run_print_22'));return True
        rows = []
        for key, item in market_items(loc, s).items():
            stock = CONTENT.text('run_stock', value=harbor_stock(s, key)) if key in HARBOR_GOODS else ''
            rows.append((item['name'], reward_perks.shop_price(s, item), stock))
        shop_display.show_prices(g.room['npc'], rows)
        if reward_perks.earned(s, reward_perks.SHOP_CARD):
            print(CONTENT.text('run_print_23'))
        if SHOP_ROOMS[loc] in ('harbor', 'awning'):
            print(CONTENT.text('run_print_24'))
        if SHOP_ROOMS[loc] == 'kitchen':
            print(CONTENT.text('run_print_25'))
            return True
        print(CONTENT.text('run_print_13'));return True
    if cmd=='koop':
        if loc not in SHOP_ROOMS:print(CONTENT.text('run_print_26'));return True
        stock = market_items(loc, s)
        key = trade_key(' '.join(bits[1:]), stock)
        quantity = None                 # D1: `koop <aantal> <ding>`; None is the plain single purchase
        if key not in stock and len(bits) >= 2:
            counted = quantity_keys(' '.join(bits[2:]), stock, s) if len(bits) >= 3 else []
            if not counted and len(bits) >= 3 and parse_quantity(bits[1]) is not None:
                counted = quantity_keys(' '.join(bits[2:]), stock, s, counted=True)      # `koop 2 doek`: a singular head noun
            amount_word = parse_quantity(bits[1]) if counted else None
            if counted and amount_word is not None:
                quantity = amount_word      # a singular count with a plural noun (`1 broden`, `een broden`) buys one
                if quantity == 0:
                    print(CONTENT.text('buy_count_range'));return True
                found = counted
            else:
                found = quantity_keys(' '.join(bits[1:]), stock, s)     # a plural without a count (`gebreide mutsen`)
                if found:
                    print(CONTENT.text('buy_count_missing'));return True
                if counted:
                    print(CONTENT.text('buy_count_invalid', word=bits[1]));return True
            if not found and not counted and len(bits) >= 4 and bits[1:3] == ['een', 'paar'] \
                    and (quantity_keys(' '.join(bits[3:]), stock, s) or quantity_keys(' '.join(bits[3:]), stock, s, counted=True)):
                print(CONTENT.text('buy_count_missing'));return True      # TAAL1-5: `een paar` is vague, the count is asked for
            if len(found) > 1:
                print(CONTENT.text('buy_which',
                                    options=join_or(stock[code]['name'] for code in found)));return True
            if found:
                key = found[0]
        if not key and len(bits) == 1:
            print(CONTENT.text('buy_usage'));return True
        if key not in stock:print(CONTENT.text('run_print_27'));return True
        item=SHOP[key]
        amount = quantity or 1
        if amount > 1 and not countable_for_quantity(s, key):
            print(CONTENT.text('buy_count_not_countable', item=item['name']));return True
        if key in HARBOR_GOODS and harbor_stock(s, key) == 0:
            print(CONTENT.text('run_print_28'));return True
        if key in HARBOR_GOODS and harbor_stock(s, key) < amount:
            print(CONTENT.text('buy_count_stock', left=harbor_stock(s, key), items=counted_items(s, key, amount)));return True
        held = s['wilderness']['water'] if key == 'water' else f['goods'].get(key, 0)
        if key != 'rugzak' and held >= 999:
            print(CONTENT.text('run_print_29'));return True
        if key != 'rugzak' and held + amount > 999:
            print(CONTENT.text('buy_count_too_many', items=counted_items(s, key, amount)));return True
        unit = reward_perks.shop_price(s, item)
        price = unit * amount
        if purse.purse_value(f) < price:
            if amount > 1:
                print(CONTENT.text('buy_count_money', items=counted_items(s, key, amount), price=coin_label(price)))
            else:
                print(CONTENT.text('run_print_30'))
            return True
        if key=='rugzak' and f['has_bag']:print(CONTENT.text('run_print_31'));return True
        if key == lighting.LANTERN and (held or key in f['bag']):
            print(CONTENT.text('run_print_32'))
            return True
        if key == 'sleutelring' and held:
            print(CONTENT.text('run_print_33'))
            return True
        if key not in {'rugzak', 'water'} and not capacity.room_for(s):
            return True
        if amount > 1 and key not in {'rugzak', 'water'} and capacity.used(s) + amount > capacity.LIMIT:
            print(CONTENT.text('buy_count_room', free=capacity.LIMIT - capacity.used(s), items=counted_items(s, key, amount)))
            return True
        paid = purse.pay(f, price)
        if key=='rugzak':f['has_bag']=True
        elif key=='water':s['wilderness']['water']+=amount
        else:f['goods'][key]=f['goods'].get(key,0)+amount
        if key in HARBOR_GOODS:
            day = clean_clock(s['worldClock'])['day']
            record = market_sales_record(loc)
            if f.get(record, {}).get('day') != day:
                f[record] = {'day': day, 'items': {}}
            sales = f[record]['items']
            sales[key] = sales.get(key, 0) + amount
        change_text = money_format.change_line(*paid)
        echo_count = amount if quantity is not None else None      # a plain `koop <ding>` passes no count
        if not echo.act(g, 'koop', item=echo.item_record(s, key, SHOP, JEWEL), person=echo.seller(g), event='verkoopt', known=echo.known(g, echo.seller(g)),
                        change_text=change_text, price=money_format.money(price, 'koper'), left=money_format.purse.of(purse.purse_of(f)), left_empty=purse.purse_value(f) == 0, count=None if echo_count is None else money_format.number(echo_count)):
            if quantity is None:
                print(CONTENT.text('run_print_106_message', value=item['name'], coin_label=coin_label(price)))
            else:
                print(CONTENT.text('buy_count_message', items=counted_items(s, key, amount), price=coin_label(price)))
            if change_text:
                print(change_text)      # the echo prints it itself when it ran
        g.save();return True
    if cmd=='verkoop':
        if len(bits) == 1:
            print(CONTENT.text('sell_usage'));return True
        if len(bits) >= 3 and bits[1] in SELL_POSSESSIVES:
            bits = [bits[0], *bits[2:]]      # `verkoop mijn broden`: the possessive is not a count
        keys, quantity, refusal = sell_lookup(bits, f['goods'], s, f['found'])      # E1: `verkoop <aantal> <ding>`; quantity None is the plain sale
        if refusal == SELL_RANGE:
            print(CONTENT.text('sell_count_range'));return True
        if (refusal == SELL_MISSING or quantity is not None) and holds_none(s, keys):      # TAAL1-4
            print(CONTENT.text('sell_none_owned', plural=sell_none_owned_plural(s, keys, bits)));return True
        if refusal == SELL_MISSING:
            print(CONTENT.text('sell_count_missing'));return True
        if refusal:      # SELL_INVALID: the first word is not a number
            print(CONTENT.text('sell_count_invalid', word=bits[1]));return True
        if len(keys) > 1:
            print(CONTENT.text('sell_which',
                                options=join_or((SHOP | JEWEL)[code]['name'] for code in keys)));return True
        key = keys[0] if keys else trade_key(' '.join(bits[1:]), SHOP | JEWEL)
        if parcel_held(s):
            from taalreiziger.engine import natural_commands      # lazy: natural_commands imports this module
            counted_noun = len(bits) >= 3 and parse_quantity(bits[1]) is not None
            noun = strip_article(' '.join(bits[2:] if counted_noun else bits[1:]))
            if noun in natural_commands.PARCEL_NAMES or (counted_noun and any(noun.startswith(name) for name in natural_commands.PARCEL_NAMES)) \
                    or strip_article(' '.join(bits[1:])) in natural_commands.PARCEL_NAMES:
                receiver = natural_commands.display(g, max(CONTRACT_RECEIVERS, key=len))
                print(CONTENT.text('sell_parcel_refused', receiver=receiver));return True
        if SHOP_ROOMS.get(loc) == 'awning' and key != awning_trade.stock(f):
            print(CONTENT.text('run_print_35'))
            return True
        if key in KITCHEN_MENU:
            print(CONTENT.text('run_print_36'))
            return True
        if loc not in MARKETS:print(CONTENT.text('run_print_37'));return True
        if key=='rugzak':print(CONTENT.text('run_print_38'));return True
        if key == lighting.LANTERN and lighting.active(s) == key:
            print(CONTENT.text('run_print_39'))
            return True
        if key == 'sleutelring' and f['keyring']:
            print(CONTENT.text('run_print_40'))
            return True
        if key == 'water' and s['wilderness']['water'] > 0:     # drinking water is owned but never bought back
            print(CONTENT.text('sell_water_refused'));return True
        amount = quantity or 1
        found_item = key in JEWEL and key in f['found']
        if amount > 1 and (key in SHOP or key in JEWEL) and (found_item or not countable_for_quantity(s, key)):
            print(CONTENT.text('sell_count_not_countable',
                                item=(SHOP.get(key) or JEWEL[key])['name']));return True
        worn = int(SHOP.get(key, {}).get('kind') == 'clothing' and key in s.get('wear', {}).values())
        if worn and f['goods'].get(key, 0) <= 1:
            print(CONTENT.text('run_print_2', key=key))
            return True
        loose_copy = f['goods'].get(key, 0) > 0 or found_item      # a copy in the rugzak is not for sale, a loose one is
        if key in f['bag'] and not loose_copy:
            print(CONTENT.text('run_print_41', item=(SHOP.get(key) or JEWEL.get(key) or {}).get('name', key)));return True
        if found_item:
            unit = JEWEL[key]['buyback']
        elif key in SHOP and f['goods'].get(key,0)>0:
            have = f['goods'][key] - worn      # a worn garment and a copy in the rugzak are not for sale
            if have < amount:
                print(CONTENT.text('sell_count_have',
                                    items=counted_items(s, key, amount), have=have))
                if worn or key in f['bag']:
                    print(CONTENT.text('sell_count_note'))
                return True
            unit = SHOP[key]['buyback']
        else:print(CONTENT.text('run_print_78'));return True
        total = unit * amount
        if found_item:
            f['found'].remove(key)
        else:
            f['goods'][key] -= amount
            if key == lighting.LANTERN:
                s['lighting']['oil_minutes'] = 0
        purse.receive(f, total)
        g.save()
        if not echo.act(g, 'verkoop', item=echo.item_record(s, key, SHOP, JEWEL), person=echo.seller(g), event='koopt_in', known=echo.known(g, echo.seller(g)),
                        price=money_format.money(total, 'koper'), left=money_format.purse.of(purse.purse_of(f)), left_empty=purse.purse_value(f) == 0,
                        count=None if quantity is None else money_format.number(amount)):      # a plain `verkoop <ding>` passes no count
            if quantity is None:
                print(CONTENT.text('run_print_79_message', coin_label=coin_label(total)))
            else:
                print(CONTENT.text('sell_count_message',
                                    items=counted_items(s, key, amount), price=coin_label(total)))
        return True
    if raw in {'onderzoek rugzak','open rugzak','rugzak'}:
        if not f['has_bag']:print(CONTENT.text('run_print_43'));return True
        print(container_contents(s, CONTENT.text('run_print_44')))
        return True
    if raw.startswith('leg ') and raw.endswith(' in rugzak'):
        subject = raw[4:-10].strip()
        if not f['has_bag']:
            print(CONTENT.text('run_print_45'))
            return True
        matches = bag_key(s, subject, s.get('inventory', ()))
        if len(matches) > 1:
            print(CONTENT.text('run_print_96_message', value=CONTENT.text('run_print_108').join(matches)))
            return True
        key = matches[0] if matches else trade_key(subject, SHOP | JEWEL)
        if key in (lighting.LANTERN, lighting.STAFF) and key == lighting.active(s):
            print(CONTENT.text('run_print_3', key=key))
            return True
        if key in s.get('wear', {}).values() and f['goods'].get(key, 0) <= 1:
            print(CONTENT.text('run_print_4', key=key))
            return True
        bag_limit = reward_perks.pack_capacity(s)
        if len(f['bag']) >= bag_limit:
            print(CONTENT.text('run_print_5', bag_limit=bag_limit))
            return True
        record = echo.item_record(s, key, SHOP, JEWEL)
        if packable(s, key) and key in s['inventory']:
            s['inventory'].remove(key)
        elif key in JEWEL and key in f['found']:
            f['found'].remove(key)
        elif key in SHOP and f['goods'].get(key, 0) and packable(s, key):
            f['goods'][key] -= 1
        else:
            print(CONTENT.text('run_print_97'))
            return True
        f['bag'].append(key)
        g.save()
        if not echo.act(g, 'in_rugzak', item=record):
            print(CONTENT.text('run_print_14', item=record.get('nl') or record.get('name') or key))
        return True
    if raw.startswith('haal ') and raw.endswith(' uit rugzak'):
        matches = bag_key(s, raw[5:-11].strip(), f['bag'])
        if not matches:
            print(CONTENT.text('run_print_46'))
            return True
        if len(matches) > 1:
            print(CONTENT.text('run_print_98_message', value=CONTENT.text('run_print_109').join(matches)))
            return True
        key, = matches
        if key in SHOP and f['goods'].get(key, 0) >= 999:
            print(CONTENT.text('run_print_47'))
            return True
        if not capacity.room_for(s):
            return True
        record = echo.item_record(s, key, SHOP, JEWEL)
        f['bag'].remove(key)
        if key in JEWEL:
            f['found'].append(key)
        elif key in SHOP:
            f['goods'][key] = f['goods'].get(key, 0) + 1
        else:
            s['inventory'].append(key)
        g.save()
        if not echo.act(g, 'uit_rugzak', item=record):
            print(CONTENT.text('run_print_15', item=record.get('nl') or record.get('name') or key))
        return True
    if raw in {'zoek','zoek waardevols'}:
        available = {key: setup for key, setup in FIND_ITEMS.items() if loc in setup['rooms']}
        if not available:
            print(CONTENT.text('run_print_48'))
            return True
        recovered = f.get('recovered', ())
        for key, setup in available.items():
            if key in f['found'] or key in f['bag'] or key in recovered:
                continue
            if not capacity.room_for(s):
                return True
            f['found'].append(key)
            f.setdefault('recovered', []).append(key)
            g.save()
            print(setup['message'])
            return True
        key = next(iter(available))
        print(CONTENT.text('run_print', value=JEWEL[key]['name']))
        return True
    if raw == 'beroep' or raw.startswith('beroep '):
        return careers.profession_command(g, raw, loc in GUILDS)
    if cmd == 'werk':
        return careers.work_command(g, raw, loc in GUILDS, loc in RECOVERY_SITES)
    if raw == 'opdracht verleng':
        if f['quest_state'] == 'delivery':
            reward_perks.extend_delivery(g, f, parcel_due(f))
        else:
            print(CONTENT.text('run_print_49'))
        return True
    if raw in {'opdracht','opdracht lees','opdracht start','opdracht neem'} or raw.startswith('opdracht antwoord ') or raw.startswith('opdracht afleveren'):
        if loc not in STOPS and f['quest_state']=='not_started':
            print(CONTENT.text('run_print_50'));return True
        if raw in {'opdracht start','opdracht neem'}:
            if loc!='fd_wd_stop':print(CONTENT.text('run_print_82'));return True
            if f['quest_state']=='not_started' or (
                f['quest_state']=='delivery' and parcel_due(f) is not None
                and clock_minutes(s['worldClock']) > parcel_due(f)
            ):
                f['quest_state']='active'
                f.pop('quest_due', None)
                f.pop('extension_used', None)
                for journey in f['journeys']:
                    journey.pop('contract_delivery', None)
                g.save()
            print(CONTENT.text('run_print_107_message', value=CONTRACT['title'], offer_text=offer_text()));return True
        if f['quest_state']=='not_started':print(CONTENT.text('run_print_51'));return True
        if f['quest_state']=='complete':print(CONTENT.text('run_print_6', value=CONTRACT['reward_money']));return True
        if f['quest_state']=='delivery':
            if raw in {'opdracht','opdracht lees'}:
                print(CONTENT.text('run_print_83'))
                reward_perks.show_delivery_due(s, f, parcel_due(f))
                return True
            if raw.startswith('opdracht afleveren'):
                if loc!='fd_nw_guild':print(CONTENT.text('run_print_100'));return True
                receiver=raw[len('opdracht afleveren'):].strip()
                if receiver not in CONTRACT_RECEIVERS:
                    print(CONTENT.text('run_print_101'));return True
                if parcel_due(f) is not None and clock_minutes(s['worldClock']) > parcel_due(f):
                    print(CONTENT.text('run_print_102'))
                    return True
                if not any(j['from']=='fd_wd_stop' and j['to']=='fd_nw_stop' and j['kind']=='gewone' and j.get('contract_delivery') for j in f['journeys']):
                    print(CONTENT.text('run_print_103'));return True
                knows_receiver = echo.known(g, g.room)      # [R21] read before the hand-in completes the quest
                f['quest_state']='complete';purse.receive(f, CONTRACT['reward_money'])
                f['learning_evidence'].append({'task':CONTRACT['quest_id'],'skill':CONTENT.text('run_skill_2'),'result':CONTENT.feedback('run_result_2'),'attempts':f['quest_attempts']})
                g.save()
                reaction = CONTENT.text('reaction_parcel_handin')
                echoed = echo.act(g, 'geef', item=echo.parcel_record(), person=g.room, event='bedankt',
                                  quest_reaction=[reaction], known=knows_receiver)
                # With the echo on, the echo and the quest's own reaction already say the rest: the outcome line keeps
                # the verdict and the reward. The full line stays for `uit`.
                short = echoed and CONTENT.text('run_print_84_echo', reward=CONTRACT['reward_money'])
                print(short or CONTENT.text('run_print_84', reward=CONTRACT['reward_money']));return True
            print(CONTENT.text('run_print_52'));return True
        if raw in {'opdracht','opdracht lees'}:print(offer_text());return True
        choice=raw[len('opdracht antwoord '):].strip()
        slip = answer_fields.find_slip(_contract_reply(choice), CONTRACT_ANSWER_TEMPLATES, price=contract_fare())
        if refusal := answer_fields.form_refusal(slip):
            print(refusal);return True   # a form slip: no attempt counted
        f['quest_attempts']+=1
        # The first choice alone is not evidence of reading: require two independently
        # extracted facts. Format: opdracht antwoord gewone 40 2
        if _contract_reply(choice) not in answer_fields.expand(CONTRACT_ANSWER_TEMPLATES, price=contract_fare()):
            print(CONTENT.text('run_print_53'))
            print(CONTENT.text('run_print_54'))
            print(CONTENT.text('run_print_55'))
            if pointer := answer_fields.coin_pointer(slip):
                print(pointer)
            g.save();return True
        f['quest_state']='delivery'
        f['quest_due'] = clock_minutes(s['worldClock']) + CONTRACT_WINDOW
        g.save()
        # The answer echo (always shown, D2), the handler's reaction, then the rest of the old line. All three need
        # their content: without the echo or the remainder text the old line prints as it was.
        remainder = CONTENT.text('run_print_16_echo', reward=CONTRACT['reward_money'])
        choice_echo, handler_reaction = contract_echo()
        if remainder and echo.answer(g, choice_echo, price=contract_fare()):
            if loc == 'fd_wd_stop':      # the handler is there; elsewhere the parcel is not handed over in the room
                echo.answer_reaction(g, handler_reaction, g.room)
            print(remainder)
        else:
            print(CONTENT.text('run_print_16', price=ROUTES['gewone']['price'], reward=CONTRACT['reward_money']))
        return True
    if cmd=='routes' or (cmd=='reis' and len(bits)>=2 and (len(bits)<3 or bits[1]!='regio')):
        services = list(travel_services(loc, save=s))
        if not services:
            print(CONTENT.text('run_print_56'))
            return True
        if cmd == 'routes':
            print(CONTENT.text('run_print_104_message', value=destination_name(loc).upper()))
            for target, kind, medium, amount, hours in services:
                print(CONTENT.text('run_print_8', value=destination_name(target), kind=kind, amount=amount, hours=hours))
            if loc in STOPS and reward_perks.earned(s, reward_perks.CARAVAN_PASS):
                print(CONTENT.text('run_print_86'))
            if loc in RIDE_STABLES:
                print(CONTENT.text('run_print_87'))
                print(CONTENT.text('run_print_88'))
            print(CONTENT.text('run_print_57'))
            if any(transit.scene_for(loc, target, medium) for target, _, medium, _, _ in services):
                print(CONTENT.text('run_print_89'))
            return True
        explore = bits[-1] == 'verken'
        if explore:
            bits = bits[:-1]
        kind = bits[-1]
        if kind not in TRAVEL_KINDS:
            print(CONTENT.text('run_print_58'))
            return True
        if len(bits) == 2:
            default = caravans['default_destinations'].get(loc)
            if default is None or kind in {'boot', 'paard'}:
                print(CONTENT.text('run_print_90'))
                return True
            destination = destination_name(default).casefold()
        else:
            destination = ' '.join(bits[1:-1]).casefold()
        service = next((entry for entry in services
                        if entry[1] == kind and destination_name(entry[0]).casefold() == destination), None)
        if service is None:
            print(CONTENT.text('run_print_59'))
            return True
        target, kind, medium, amount, hours = service
        if purse.purse_value(f)<amount:
            print(CONTENT.text('run_print_60'));return True
        scene = transit.scene_for(loc, target, medium) if explore else None
        if explore and scene is None:
            print(CONTENT.text('run_print_61'))
            return True
        journey = {
            'from': loc, 'to': target, 'kind': kind, 'medium': medium,
            'price': amount, 'hours': hours,
            'contract_delivery': f['quest_state'] == 'delivery' and loc == 'fd_wd_stop'
            and target == 'fd_nw_stop' and kind == 'gewone',
        }
        change = money_format.change_line(*purse.pay(f, amount))      # printed after the line that names the price
        if scene is None:
            finish_journey(g, journey, hours * 60, change)
        else:
            transit.start(g, scene, journey)
            g.save()
            print(CONTENT.text('run_print_7', value=coin_label(amount)))
            if change:
                print(change)
            g.look(arriving=True)
        return True
    return False
