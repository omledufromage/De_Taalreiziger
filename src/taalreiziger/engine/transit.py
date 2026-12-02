"""Optional stops and onboard scenes on existing paid services."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.records.transport import read_definition

from taalreiziger.engine.world_clock import advance_clock

SCENES = read_definition('transit_scenes.json')
BY_SERVICE = {
    (scene['medium'], frozenset(scene['endpoints'])): key
    for key, scene in SCENES.items()
}


def scene_for(origin, target, medium):
    return BY_SERVICE.get((medium, frozenset((origin, target))))


def entry_room(key):
    return CONTENT.text('entry_room_return', key=key)


def start(game, key, journey):
    save = game.s
    half_minutes = journey['hours'] * 30
    advance_clock(save, half_minutes)
    save['foundation']['transit'] = {
        'scene': key, 'journey': journey, 'remaining': half_minutes,
        'read': [], 'attempts': 0, 'resolved': False,
    }
    save['room'] = entry_room(key)
    if save['room'] not in save['visited']:
        save['visited'].append(save['room'])


def observe(game):
    trip = game.s['foundation'].get('transit')
    room = game.s['room']
    if trip and room not in trip['read']:
        trip['read'].append(room)
        game.save()


def practice(game, command):
    foundation = game.s['foundation']
    trip = foundation.get('transit')
    if not trip:
        print(CONTENT.text('practice_print_3'))
        return
    key = trip['scene']
    scene = SCENES[key]
    if command == 'onderweg voorbeeld':
        if trip['resolved']:
            print(CONTENT.text('practice_print_8'))
            print(CONTENT.text('practice_print_11_message', value=scene['model']))
        else:
            print(CONTENT.text('practice_print_9'))
        return
    if trip['resolved']:
        print(scene['outcome'])
        print(CONTENT.text('practice_print_4'))
        return
    if len(trip['read']) < 2:
        print(CONTENT.text('practice_print_5'))
        return
    if command == 'onderweg':
        print(scene['question'])
        for number, option in enumerate(scene['options'], 1):
            print(CONTENT.text('practice_print', number=number, option=option))
        print(CONTENT.text('practice_print_6'))
        return
    answer = command.removeprefix('onderweg antwoord ')
    if answer not in {'1', '2', '3'}:
        print(CONTENT.text('practice_print_7'))
        return
    trip['attempts'] += 1
    if answer != str(scene['correct']):
        game.save()
        print(CONTENT.text('practice_print_10_message', value=scene['hint']))
        return
    trip['resolved'] = True
    task = 'transit:' + key
    evidence = foundation['learning_evidence']
    if not any(entry.get('task') == task for entry in evidence):
        evidence.append({
            'task': task, 'skill': scene['skill'], 'result': CONTENT.feedback('practice_result'),
            'attempts': trip['attempts'],
            'assessment_limits': CONTENT.text('practice_assessment_limits'),
        })
    game.save()
    print(scene['outcome'])
    print(CONTENT.text('practice_print_2'))
