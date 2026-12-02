"""Doors on room-to-room edges, with persistent unlocking and opening."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.records import objects
from taalreiziger.language.answer_quality import strip_article
from taalreiziger.terminal_colors import named_entrance


KEY_QUEST = 'community_key:door'
KEY_NAME = objects.item('buurthuis_side_key')['nl']


@dataclass(frozen=True)
class Door:
    id: str
    name: str
    rooms: frozenset[str]
    key: str | None
    key_hint: str


DOORS = tuple(
    Door(door_id, strip_article(objects.fixture(setup['fixture'])['nl']),
         frozenset(setup['rooms']), setup.get('key'), setup.get('key_hint', ''))
    for door_id, setup in objects.placements('doors.json').items()
)
BY_EDGE = {door.rooms: door for door in DOORS}


def has_key(save, key='buurthuis_side_key'):
    return any(objects.inventory_reference(save, item_id) == key
               for item_id in objects.carried_ids(save))


def status(save, origin, target):
    door = BY_EDGE.get(frozenset((origin, target)))
    if door is None:
        return ''
    state = save.get('foundation', {})
    if door.id in state.get('opened_doors', ()):
        return 'open'
    if door.key and door.id not in state.get('unlocked_doors', ()):
        return CONTENT.text('status_return')
    return 'dicht'


def blocked(save, origin, target):
    return status(save, origin, target) in ('op slot', 'dicht')


def move_hint(save, origin, target):
    door = BY_EDGE[frozenset((origin, target))]
    if status(save, origin, target) == 'dicht':
        return CONTENT.text('move_hint_return_2', name=door.name, value=named_entrance('open ' + door.name))
    if has_key(save, door.key):
        return CONTENT.text('move_hint_return_3', name=door.name, value=named_entrance('ontgrendel ' + door.name))
    return CONTENT.text('move_hint_return', name=door.name, key_hint=door.key_hint)


def handle(game, command):
    verb, _, target = command.partition(' ')
    if verb not in ('open', 'ontgrendel'):
        return False
    target = strip_article(target)
    if verb == 'open' and target == 'rugzak':
        return False
    origin = game.s['room']
    matches = [door for door in DOORS if origin in door.rooms and target in ('deur', door.name, door.id)]
    if len(matches) != 1:
        message = CONTENT.text('handle_message') if not matches else CONTENT.text('handle_message_2')
        if matches:
            print(CONTENT.text('handle_print_6_message', value=CONTENT.text('handle_print_7').join((named_entrance(entry.id) for entry in matches))))
        print(CONTENT.text('handle_print', message=message))
        return True
    door, = matches
    destination, = door.rooms - {origin}
    current = status(game.s, origin, destination)
    if current == 'open':
        print(CONTENT.text('handle_print_2', name=door.name))
    elif current == 'op slot' and verb == 'ontgrendel' and has_key(game.s, door.key):
        game.s['foundation'].setdefault('unlocked_doors', []).append(door.id)
        game.save()
        print(CONTENT.text('handle_print_3', name=door.name, value=named_entrance('open ' + door.name)))
    elif current == 'op slot' or verb == 'ontgrendel':
        print(move_hint(game.s, origin, destination))
    else:
        game.s['foundation'].setdefault('opened_doors', []).append(door.id)
        game.save()
        print(CONTENT.text('handle_print_4', name=door.name))
    return True
