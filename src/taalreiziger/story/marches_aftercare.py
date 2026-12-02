"""Residents respond to the agreement they actually accepted."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.story import marches_adbar as adbar
from taalreiziger.story import marches_council as council
from taalreiziger.story import marches_felbarr as felbarr
from taalreiziger.story import marches_inland as inland

NEMI = 'praat nemi over wie er nu komt'
ROAN = 'praat roan over wie er nu komt'
TITHMEL = 'praat tithmel over het besluit'
SEF = 'praat sef over het onthaal'
ILSE = 'praat ilse over de volgende waarschuwing'
TAREK = 'praat tarek over de duwkar'
HILDE = 'praat hilde over een stil bezoek'
MARA_VISIT = 'praat mara veld over het bezoek'
VISIT = 'marches:private_visit'


@dataclass(frozen=True)
class Response:
    command: str
    renewed: str
    limited: str
    local: str


RESPONSES = {
    inland.REFUGE: Response(
        NEMI,
        CONTENT.text('responses'),
        CONTENT.text('responses_2'),
        CONTENT.text('responses_3'),
    ),
    adbar.AWNING: Response(
        ROAN,
        CONTENT.text('responses_4'),
        CONTENT.text('responses_5'),
        CONTENT.text('responses_6'),
    ),
    felbarr.AUDIENCE: Response(
        TITHMEL,
        CONTENT.text('responses_7'),
        CONTENT.text('responses_8'),
        CONTENT.text('responses_9'),
    ),
    council.SUNDABAR_GATE: Response(
        SEF,
        CONTENT.text('responses_10'),
        CONTENT.text('responses_11'),
        CONTENT.text('responses_12'),
    ),
    council.WATCH: Response(
        ILSE,
        CONTENT.text('responses_13'),
        CONTENT.text('responses_14'),
        CONTENT.text('responses_15'),
    ),
}


def visit_available(save):
    decision = save['foundation'].get(felbarr.CLOSURE, {})
    return decision.get('complete') and felbarr.private_choice(save['foundation']) == 'visit'


def private_visit(game, command):
    room = game.s['room']
    if (room, command) not in {(felbarr.MARA_PATH, MARA_VISIT), (felbarr.NURSE_ROOM, HILDE)}:
        return False
    state = game.s['foundation']
    if not visit_available(game.s):
        print(CONTENT.text('private_visit_print'))
        return True
    progress = state.get(VISIT, '')
    if room == felbarr.NURSE_ROOM:
        if not progress:
            print(spoken_line(CONTENT.text('private_visit_print_spoken_line')))
        elif progress in {'gepland', 'afgerond'}:
            print(spoken_line(CONTENT.text('private_visit_print_spoken_line_3')))
            if progress == 'gepland':
                state[VISIT] = 'afgerond'
                game.save()
        else:
            print(spoken_line(CONTENT.text('private_visit_print_spoken_line_4')))
            if progress == 'gevraagd':
                state[VISIT] = 'welkom'
                game.save()
    elif not progress:
        print(spoken_line(CONTENT.text('private_visit_print_spoken_line_2')))
        state[VISIT] = 'gevraagd'
        game.save()
    elif progress == 'gevraagd':
        print(spoken_line(CONTENT.text('private_visit_print_spoken_line_5')))
    elif progress == 'welkom':
        print(spoken_line(CONTENT.text('private_visit_print_spoken_line_6')))
        state[VISIT] = 'gepland'
        game.save()
    elif progress == 'gepland':
        print(spoken_line(CONTENT.text('private_visit_print_spoken_line_7')))
    else:
        print(spoken_line(CONTENT.text('private_visit_print_spoken_line_8')))
    return True


def observe(game, command):
    if private_visit(game, command):
        return True
    room = game.s['room']
    response = RESPONSES.get(room)
    if response and response.command == command:
        outcome = council.outcome(game.s)
        replies = {
            council.RENEWED: response.renewed,
            council.LIMITED: response.limited,
            council.LOCAL: response.local,
        }
        print(replies.get(outcome, CONTENT.text('everlund_pending')))
        return True
    if room == inland.SHED and command == TAREK:
        if game.s['foundation'].get(inland.WORKSHOP, {}).get('complete'):
            print(spoken_line(CONTENT.text('observe_print_spoken_line')))
        else:
            print(spoken_line(CONTENT.text('observe_print_spoken_line_2')))
        return True
    return False


def local_scene(game):
    state = game.s['foundation']
    room = game.s['room']
    if room == felbarr.MARA_PATH and visit_available(game.s):
        return CONTENT.text('local_scene_return') + MARA_VISIT + '.'
    if room == felbarr.NURSE_ROOM and state.get(VISIT):
        text = CONTENT.text('local_scene_text') if state[VISIT] == 'afgerond' else CONTENT.text('local_scene_text_2')
        return text + CONTENT.text('type_hint', command=HILDE)
    if room == inland.SHED and state.get(inland.WORKSHOP, {}).get('complete'):
        return CONTENT.text('local_scene_return_2') + TAREK + '.'
    if room in RESPONSES and council.outcome(game.s):
        if room == council.SUNDABAR_GATE:
            return CONTENT.text('local_scene_return_4') + SEF + '.'
        return CONTENT.text('local_scene_return_3') + RESPONSES[room].command + '.'
    return ''
