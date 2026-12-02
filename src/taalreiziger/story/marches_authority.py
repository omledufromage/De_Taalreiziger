"""A public conversation in Silverymoon with its current High Marshal."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.story import marches_council as council

GARDEN = 'fd_sm_r14'
PERSON = CONTENT.text('person')
TAERN = 'praat methrammar over taern'
ROAD = 'praat methrammar over de weg naar sundabar'


def observe(game, command):
    if game.s['room'] != GARDEN:
        return False
    if command == TAERN:
        print(spoken_line(CONTENT.text('observe_print_spoken_line')))
    elif command == ROAD:
        replies = {
            council.RENEWED: CONTENT.text('observe_replies'),
            council.LIMITED: CONTENT.text('observe_replies_2'),
            council.LOCAL: CONTENT.text('observe_replies_3'),
        }
        reply = replies.get(council.outcome(game.s),
            CONTENT.text('gate_witness_request'))
        print(spoken_line(CONTENT.text('observe_print_spoken_line_3') + reply + CONTENT.text('observe_print_spoken_line_2')))
    else:
        return False
    return True


def local_scene(game):
    if game.s['room'] == GARDEN:
        return CONTENT.text('local_scene_return') + CONTENT.text('local_scene_choice', road=ROAD, taern=TAERN)
    return ''
