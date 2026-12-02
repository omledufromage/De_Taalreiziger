"""Summarize the public state without using private campaign records."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.story import marches_adbar as adbar
from taalreiziger.story import marches_council as council
from taalreiziger.story import marches_felbarr as felbarr
from taalreiziger.story import marches_siege as siege

STARTING_STATES = (
    (CONTENT.text('starting_states_1'), CONTENT.text('starting_states_1_2')),
    (CONTENT.text('starting_states_2_1'), CONTENT.text('starting_states_2')),
    (CONTENT.text('starting_states_3_1'), CONTENT.text('starting_states_3_2')),
)
END_STATES = {
    council.RENEWED: (
        (CONTENT.text('end_states_1'), CONTENT.text('end_states_1_2')),
        (CONTENT.text('end_states_2_1'), CONTENT.text('end_states_2')),
    ),
    council.LIMITED: (
        (CONTENT.text('end_states_1_3'), CONTENT.text('end_states_1_2_2')),
        (CONTENT.text('end_states_2_1_2'), CONTENT.text('end_states_2_2')),
    ),
    council.LOCAL: (
        (CONTENT.text('end_states_1_4'), CONTENT.text('end_states_1_2_3')),
        (CONTENT.text('end_states_2_1_3'), CONTENT.text('end_states_2_3')),
    ),
}


def show(save):
    state = save['foundation']
    public_outcome = END_STATES.get(council.outcome(save))
    print(CONTENT.text('show_print_3'))
    if public_outcome:
        for group, note in public_outcome:
            print(CONTENT.text('show_print_2', group=group, note=note))
        print(CONTENT.text('show_print_6'))
        return
    print(CONTENT.text('show_print_4'))
    for group, note in STARTING_STATES:
        print(CONTENT.text('show_print', group=group, note=note))
    if state.get(adbar.HANDOFF, {}).get('complete'):
        print(CONTENT.text('show_print_7'))
    if state.get(siege.HEARTH_TRACE, {}).get('complete'):
        print(CONTENT.text('show_print_8'))
    if state.get(felbarr.TERMS, {}).get('complete'):
        print(CONTENT.text('show_print_9'))
    if state.get(council.TRIAL, {}).get('complete'):
        print(CONTENT.text('show_print_10'))
    print(CONTENT.text('show_print_5'))
