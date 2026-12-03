"""Doors on room-to-room edges, with persistent unlocking and opening."""
from taalreiziger.content_loader import load_content
from taalreiziger.engine import echo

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


def phrase(command):
    """`doe/maak <deur> open` = `open <deur>`, `doe <deur> van het slot` = `ontgrendel <deur>` (the verbs the echo teaches);
    None when the command has another shape."""
    verb, _, rest = command.partition(' ')
    if verb == 'doe' and rest.endswith(' van het slot'):
        return 'ontgrendel ' + rest.removesuffix(' van het slot')
    if verb in ('doe', 'maak') and rest.endswith(' open'):
        return 'open ' + rest.removesuffix(' open')
    return None


def handle_phrase(game, command):
    """The `doe`/`maak` forms, only when the object is a door of this room; anything else falls through unchanged."""
    plain = phrase(command)
    if plain is None:
        return False
    target = strip_article(plain.partition(' ')[2])
    if not any(game.s['room'] in door.rooms and target in ('deur', door.name, door.id) for door in DOORS):
        return False
    return handle(game, plain)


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
        # Echo of the unlocking, then the remainder (the door is still closed: the `open` hint). When the echo cannot fill
        # (no door data, no variant) the old line prints as it was.
        remainder = CONTENT.text('handle_print_3_echo', value=named_entrance('open ' + door.name))
        if remainder and echo.act(game, 'ontgrendel', item=echo.fixture_record(objects.placements('doors.json')[door.id]['fixture'])):
            print(remainder)
        else:
            print(CONTENT.text('handle_print_3', name=door.name, value=named_entrance('open ' + door.name)))
    elif current == 'op slot' or verb == 'ontgrendel':
        print(move_hint(game.s, origin, destination))
    else:
        game.s['foundation'].setdefault('opened_doors', []).append(door.id)
        game.save()
        if not echo.act(game, 'open', item=echo.fixture_record(objects.placements('doors.json')[door.id]['fixture'])):
            print(CONTENT.text('handle_print_4', name=door.name))
    return True
