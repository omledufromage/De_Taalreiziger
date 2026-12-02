"""One inventory order for listing and examining a character's possessions."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import re
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format

from taalreiziger.records import objects
from taalreiziger.engine import advancement, campaign_rewards, capacity, foundation, lighting, magic_items, reward_perks
from taalreiziger.engine import echo
from taalreiziger.engine.echo import name_key
from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests import adbar_tool_loan, guild_techniques, guild_work


@dataclass(frozen=True)
class Entry:
    key: str
    reference: str
    label: str
    count: int = 1
    detail: str = ''
    container: str = ''

    def matches(self, name):
        return name in (self.key, self.reference, strip_article(self.label))


def entry(key, catalog, *, reference=None, count=1, detail='', container=''):
    reference = reference or key
    item = catalog.get(reference, {})
    return Entry(key, reference, item.get('nl', key), count,
                 detail or item.get('description') or item.get('hint', ''), container)


def entries(save):
    catalog = objects.catalogs()['items']
    picked_up = {}
    references = Counter()
    for key in save['inventory']:
        reference = objects.inventory_reference(save, key)
        picked_up.setdefault(reference, key)
        references[reference] += 1
    for reference, key in picked_up.items():
        yield entry(key, catalog, reference=reference, count=references[reference])

    trade = save['foundation']
    wild = save['wilderness']
    goods = dict(trade['goods'])
    goods['appel'] = goods.get('appel', 0) + wild['apples']
    goods['water'] = wild['water']
    for key, count in sorted(goods.items()):
        if count and key != 'sleutelring':
            yield entry(key, catalog, count=count)
    if foundation.parcel_held(save):        # the delivery contract holds the parcel until it is handed in
        parcel, label, detail = echo.parcel_listing()
        yield Entry(parcel, parcel, label, detail=detail)
    if lighting.active(save) == lighting.TORCH:
        yield Entry(CONTENT.text('entries'), lighting.TORCH, CONTENT.text('entries_2'))
    for key in trade['found']:
        yield entry(key, catalog)
    if trade['has_bag']:
        backpack = 'travel_backpack' if reward_perks.earned(save, reward_perks.TRAVEL_PACK) else 'rugzak'
        yield entry('rugzak', catalog, reference=backpack, container='rugzak')
    if goods.get('sleutelring'):
        yield entry('sleutelring', catalog, container='sleutelring')

    # Names are matched without their capital or article (names_key): the writer stores them with a lower-case article.
    catalog_ids = {name_key(item['nl']): key for key, item in catalog.items()
                   if item.get('kind') in {'reward', 'craft'}}
    for craft in guild_work.crafts(save):
        yield entry(catalog_ids[name_key(craft)], catalog)
    if trade.get(guild_techniques.KIT):
        yield entry('travel_kit', catalog)
    if adbar_tool_loan.held(save):
        yield entry('adbar_inspection_lamp', catalog, detail=CONTENT.text('entries_detail'))
    for key, item in magic_items.ITEMS.items():
        if magic_items.owned(save, item):
            yield entry(key, catalog)
    for quest, (label, detail) in reward_perks.PERKS.items():
        if quest != reward_perks.TRAVEL_PACK and reward_perks.earned(save, quest):
            yield entry(catalog_ids[name_key(label)], catalog, detail=detail)
    for key, reward in campaign_rewards.REWARDS.items():
        if campaign_rewards.owned(save, reward) and reward.quest not in reward_perks.PERKS:
            yield entry(key, catalog)
    # Some quest-state readers initialize their records on first access.
    reward_state = {**save, 'foundation': deepcopy(trade)}
    for quest, (label, detail) in advancement.COINS.items():
        if advancement.has_reward(reward_state, quest):
            yield entry(catalog_ids[name_key(label)], catalog, detail=detail)
    if advancement.has_reward(reward_state, advancement.BROOCH):
        yield entry('two_trades_pin', catalog, detail=CONTENT.text('entries_detail_2'))


def tags(save, item):
    gives_light = lighting.active(save) == item.reference and (
        item.reference != lighting.TORCH or item.key == 'brandende fakkel'
    )
    return lighting.item_tags(objects.catalogs()['items'].get(item.reference, {}), gives_light=gives_light)


def show_inventory(save):
    print(CONTENT.text('show_inventory_print', value=capacity.used(save), LIMIT=capacity.LIMIT))
    carried = list(entries(save))
    if not carried:
        print(CONTENT.text('show_inventory_print_5'))
    for position, item in enumerate(carried, 1):
        label = objects.stack_label(item.label, item.count)
        print(CONTENT.text('show_inventory_print_2', position=position, label=label) + tags(save, item))
    if save['foundation'].get(guild_techniques.KIT):
        print(CONTENT.text('show_inventory_print_8_message', strip_article=strip_article(objects.item('travel_kit')['nl'])))
    if adbar_tool_loan.held(save):
        print(CONTENT.text('show_inventory_print_9_message', ITEM_NAME=adbar_tool_loan.ITEM_NAME))
    print(CONTENT.text('show_inventory_print_3'), money_format.purse_short(purse.purse_of(save['foundation'])))


def stored_entries(save):
    """What is packed away: the rugzak's contents and the keys on the keyring."""
    catalog = objects.catalogs()['items']
    stored = [entry(key, catalog, reference=objects.inventory_reference(save, key), count=count)
              for key, count in Counter(save['foundation']['bag']).items()]
    stored.extend(entry(key, catalog, reference=objects.inventory_reference(save, key))
                  for key in objects.keyring_contents(save))
    return stored


def inspect(game, subject):
    save = game.s
    if not subject:
        show_inventory(save)
        print(CONTENT.text('inspect_print_5'))
        return True
    carried = list(entries(save))
    if re.fullmatch(r'[+-]?[0-9]+\.?', subject):
        number = subject.rstrip('.').lstrip('+')
        index = int(number) if len(number) <= 10 else 0
        if not 1 <= index <= len(carried):
            print(CONTENT.text('inspect_print_6'))
            return True
        item = carried[index - 1]
    else:
        name = strip_article(subject)
        if name in save['inventory']:
            name = objects.inventory_reference(save, name)
        matches = [(position, item) for position, item in enumerate(carried, 1) if item.matches(name)]
        if len(matches) > 1:
            print(CONTENT.text('inspect_print_7_message', value=CONTENT.text('inspect_print_11').join((CONTENT.text('inspect_print_4', i=i, label=item.label) for i, item in matches))))
            return True
        if matches:
            item = matches[0][1]
        else:
            item = next((candidate for candidate in stored_entries(save) if candidate.matches(name)), None)
            if item is None:
                if name == 'sleutelring':
                    print(CONTENT.text('inspect_print_9'))
                    return True
                if name == 'rugzak':
                    print(CONTENT.text('inspect_print_10'))
                    return True
                return False
    if item.container:
        print(foundation.container_contents(save, item.container))
    elif not guild_work.inspect(game, 'bekijk ' + item.label.lower()):
        print(CONTENT.text('inspect_print_8_message', value=CONTENT.text('inspect_print_2', label=item.label), tags=tags(save, item)))
        if item.detail:
            print(item.detail)
        elif description := objects.catalogs()['items'].get(item.reference, {}).get('en'):
            print(CONTENT.text('inspect_print_3', description=description))
        if item.count > 1:
            print(CONTENT.text('inspect_print', count=item.count))
    return True
