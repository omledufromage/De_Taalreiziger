"""Jelle's fate, Mara's privacy and Felbarr's precise offer."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, WritingPractice, choice_code, chosen

FAMILY_BENCH = 'fd_fe_families'
NURSE_ROOM = 'marches_felbarr_quiet_room'
COURT = 'fd_fe_court'
AUDIENCE = 'fd_fe_audience'
ARCHIVE = 'fd_fe_archive'
MARA_PATH = 'fd_nw_upper_path'
TRUTH = 'marches:felbarr_truth'
TERMS = 'marches:felbarr_terms'
CLOSURE = 'marches:mara_closure'
MARA_FOLLOWUP = 'praat mara veld over hilde'

PRIVATE_TRUTH = CONTENT.text('private_truth')
TRIAL = CONTENT.text('trial')
LOCAL = CONTENT.text('local')

LISTEN = CONTENT.text('listen')
MEET = CONTENT.text('meet')
PAUSE = CONTENT.text('pause')


def terms_choice(state):
    return choice_code(state.get(TERMS, {}), TERMS, {'trial': TRIAL, 'shelter': LOCAL})


def private_choice(state):
    return choice_code(state.get(CLOSURE, {}), CLOSURE, {'listen': LISTEN, 'visit': MEET, 'wait': PAUSE})


def stages(stage_class):
    return (
        stage_class(
            TRUTH, CONTENT.text('stages_return_1'), 'B1–B2', FAMILY_BENCH,
            (
                Source('praat bera over de wacht uit felbarr',
                       CONTENT.text('stages_return_1_text')),
                Source('praat hilde over de man die bleef',
                       CONTENT.text('return_1_2_text'),
                       NURSE_ROOM, CONTENT.text('return_1_2_location')),
            ),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            PRIVATE_TRUTH,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:felbarr_truth', 'reward'), CONTENT.text('stages_return_1_6'),
            outcome_fixture='afspraak over het familiegesprek', profession='koerier',
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                CONTENT.text('return_1_writing_model'),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        stage_class(
            TERMS, CONTENT.text('stages_return_2'), 'B2', COURT,
            (
                Source('praat tithmel over de nieuwe hulp',
                       CONTENT.text('return_2_1_text'),
                       AUDIENCE, CONTENT.text('return_2_1_location')),
                Source('onderzoek de woorden van morinn',
                       CONTENT.text('stages_return_2_text'),
                       ARCHIVE, CONTENT.text('stages_return_2_location')),
            ),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            TRIAL,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:felbarr_terms', 'reward'), CONTENT.text('stages_return_2_6'),
            outcome_fixture='hulp die felbarr aanbiedt', profession='koerier',
            choice_codes=('trial', 'shelter'),
            alternatives=((CONTENT.answers('return_2_alternatives_1_answers'), LOCAL),),
            writing=WritingPractice(
                CONTENT.text('return_2_writing_prompt'),
                CONTENT.text('return_2_writing_checklist'),
                (CONTENT.text('2_writing_model_1'),
                 CONTENT.text('return_writing_model_2')),
                ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('return_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
            ),
        ),
        stage_class(
            CLOSURE, CONTENT.text('stages_return_3'), 'B1', MARA_PATH,
            (
                Source('praat mara veld over het nieuws',
                       CONTENT.text('return_3_1_text')),
                Source('onderzoek de plek voor een rustig gesprek',
                       CONTENT.text('return_3_2_text')),
            ),
            CONTENT.text('stages_return_3_2'),
            CONTENT.text('stages_return_3_3'),
            CONTENT.answers('stages_return_3_1_answers'),
            CONTENT.text('stages_return_3_4'),
            LISTEN,
            CONTENT.text('stages_return_3_5'),
            economy_amount('quests', 'marches:mara_closure', 'reward'), CONTENT.text('stages_return_3_6'),
            outcome_fixture='keuze van mara', profession='koerier',
            choice_codes=('listen', 'visit', 'wait'),
            alternatives=((CONTENT.answers('return_3_alternatives_1_answers'), MEET),
                          (CONTENT.answers('3_alternatives_2_1_answers'), PAUSE)),
            writing=WritingPractice(
                CONTENT.text('return_3_writing_prompt'),
                CONTENT.text('return_3_writing_checklist'),
                (CONTENT.text('3_writing_model_1'),
                 CONTENT.text('3_writing_model_2'),
                 CONTENT.text('return_writing_model_3')),
                ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2'))),
            ),
        ),
    )


def observe(game, command):
    if game.s['room'] != MARA_PATH or command != MARA_FOLLOWUP:
        return False
    task = game.s['foundation'].get(CLOSURE, {})
    if not task.get('complete'):
        print(spoken_line(CONTENT.text('observe_print_spoken_line')))
    elif private_choice(game.s['foundation']) == 'visit':
        print(spoken_line(CONTENT.text('observe_print_spoken_line_2')))
    elif private_choice(game.s['foundation']) == 'wait':
        print(spoken_line(CONTENT.text('observe_print_spoken_line_3')))
    else:
        print(CONTENT.text('observe_print'))
        print(spoken_line(CONTENT.text('observe_print_spoken_line_4')))
    return True


def local_scene(room, state):
    if room == MARA_PATH:
        task = state.get(CLOSURE, {})
        if task.get('complete'):
            return chosen(task, CLOSURE, LISTEN) + CONTENT.text('type_hint', command=MARA_FOLLOWUP)
    if room == COURT:
        task = state.get(TERMS, {})
        if task.get('complete'):
            return chosen(task, TERMS, TRIAL)
    return ''
