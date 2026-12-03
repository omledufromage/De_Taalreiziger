"""Room visibility and the player's portable light sources."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.records import objects
from taalreiziger.engine import echo
from taalreiziger.engine.world_clock import clock_minutes, is_night
from taalreiziger.language.answer_quality import strip_article

TORCH = 'fakkel'
LANTERN = 'lantaarn'
OIL = 'lampolie'
STAFF = 'lichtstaf'
SOURCES = (TORCH, LANTERN, STAFF)
ROOM_LIGHT = ('lit', 'outdoor', 'dark')


def fresh():
    return {'source': CONTENT.text('fresh_return_source'), 'until': 0, 'oil_minutes': 0}


def state(save):
    return save.get('lighting', fresh())


def remaining(save):
    return max(0, state(save)['until'] - clock_minutes(save['worldClock']))


def active(save):
    source = state(save)['source']
    if source == STAFF and STAFF in save['inventory']:
        return source
    if source in (TORCH, LANTERN) and remaining(save):
        return source
    return ''


def expire(save):
    light = state(save)
    source = light['source']
    if source in (TORCH, LANTERN) and not remaining(save):
        light['source'] = ''
        light['until'] = 0
        return CONTENT.text('expire_return') if source == TORCH else CONTENT.text('expire_return_2')
    return ''


def room_mode(room):
    default = 'outdoor' if room['area'] == 33 or room['id'].startswith('walk_') else 'lit'
    return room.get('lighting', default)


def visibility(save, room):
    mode = room_mode(room)
    return bool(active(save)) or mode == 'lit' or mode == 'outdoor' and not is_night(save['worldClock'])


def item_tags(item, *, gives_light=False):
    return (CONTENT.text('item_tag_magic') if item.get('kind') == 'magic' else '') + (CONTENT.text('item_tags_return') if gives_light else '')


def light_duration(item):
    return objects.item(item)['light_minutes']


def extinguish(save):
    light = state(save)
    if light['source'] == LANTERN:
        light['oil_minutes'] = remaining(save)
    light.update(source=CONTENT.text('extinguish_source'), until=0)


def handle(game, command):
    save = game.s
    verb, _, target = command.partition(' ')
    name = strip_article(target.removesuffix(' aan'))
    if name in ('staf', 'lichtstaf'):
        name = STAFF
    if command == 'licht':
        if source := active(save):
            print(CONTENT.text('handle_print_4', source=source))
            if source != STAFF:
                hours, minutes = divmod(remaining(save), 60)
                print(CONTENT.text('handle_print_6', hours=hours, minutes=minutes))
        else:
            print(CONTENT.text('handle_print_10'))
        return True
    if name not in SOURCES or verb not in ('steek', 'doof', 'vul', 'gebruik'):
        return False
    if verb == 'vul' and name != LANTERN or verb == 'gebruik' and name != STAFF:
        return False

    light = save.setdefault('lighting', fresh())
    trade = save['foundation']
    goods = trade['goods']
    current = active(save)
    if verb == 'vul':
        if not goods.get(LANTERN):
            print(CONTENT.text('handle_print_11'))
        elif current == LANTERN:
            print(CONTENT.text('handle_print_12'))
        elif light['oil_minutes']:
            print(CONTENT.text('handle_print_14'))
        elif not goods.get(OIL):
            print(CONTENT.text('handle_print_15'))
        else:
            goods[OIL] -= 1
            light['oil_minutes'] = light_duration(LANTERN)
            game.save()
            if not echo.act(game, 'vul', item=echo.item_record(save, OIL)):
                print(CONTENT.text('handle_print_16'))
        return True
    if verb == 'doof' or verb == 'gebruik' and current == STAFF:
        if name != current:
            print(CONTENT.text('handle_print_5', name=name))
        else:
            extinguish(save)
            game.save()
            print(CONTENT.text('handle_print_7', name=name) if name != STAFF else CONTENT.text('handle_print_13'))
        return True
    if current == name:
        print(CONTENT.text('handle_print', name=name))
        return True
    if name == STAFF and STAFF not in save['inventory'] or name != STAFF and not goods.get(name):
        print(CONTENT.text('handle_print_2', name=name))
        return True
    if name == LANTERN and not light['oil_minutes']:
        print(CONTENT.text('handle_print_8'))
        return True
    extinguish(save)
    duration = 0
    if name == TORCH:
        goods[TORCH] -= 1
        duration = light_duration(TORCH)
    elif name == LANTERN:
        duration = light['oil_minutes']
        light['oil_minutes'] = 0
    light.update(source=name, until=clock_minutes(save['worldClock']) + duration if duration else 0)
    game.save()
    print(CONTENT.text('handle_print_9') if name == STAFF else CONTENT.text('handle_print_3', name=name))
    return True
