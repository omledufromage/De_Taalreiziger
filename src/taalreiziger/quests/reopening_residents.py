"""Neverwinter's rebuilding promise, and the residents who still need keys."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
MEETING = 'fd_nw_ext03'
SQUARE = 'fd_nw_ext00'
WORKS = 'fd_nw_works_office'
TERRACE = 'fd_nw_works_terrace'
HOUSING = 'fd_nw_ext08'
LIBRARY = 'fd_nw_ext05'
DESK = 'fd_nw_residents_desk'
BOARD = 'fd_nw_rebuild_noticeboard'

APPOINTMENT = (CONTENT.text('appointment'))
JOINT = (CONTENT.text('joint'))

STAGES = (
    Stage(
        'reopening_residents:announcement', CONTENT.text('stages_1_title'), 'B1', MEETING,
        (
            Source('praat sofie over de heropening',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het bericht van neverember',
                   CONTENT.text('1_sources_2_text'),
                   SQUARE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'reopening_residents:announcement', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='toelichting bij de aankondiging',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'reopening_residents:inspection', CONTENT.text('stages_2_title'), 'B2', WORKS,
        (
            Source('praat ine over het werkbriefje',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het beperkte keuringsbericht',
                   CONTENT.text('stages_sources_2_text'),
                   TERRACE, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'reopening_residents:inspection', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='bericht over de keuring',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'reopening_residents:proof', CONTENT.text('stages_3_title'), 'B2', HOUSING,
        (
            Source('praat noor over haar oude adres',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de richtlijn voor oude adressen',
                   CONTENT.text('3_sources_2_text'),
                   LIBRARY, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'reopening_residents:proof', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='aantekening voor noor',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
    Stage(
        'reopening_residents:next', CONTENT.text('stages_4_title'), 'B2', DESK,
        (
            Source('praat liese over de bewonersafspraak',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek de vraag van de wachtende bewoners',
                   CONTENT.text('4_sources_2_text'),
                   BOARD, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        APPOINTMENT,
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'reopening_residents:next', 'reward'), CONTENT.text('stages_4_location'), outcome_fixture='besluit voor de wachtende bewoners',
        alternatives=((CONTENT.answers('stages_4_alternatives_1_answers'), JOINT),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4')), (CONTENT.text('writing_vocabulary_4_1_4'), CONTENT.text('writing_vocabulary_4_2_4')), (CONTENT.text('writing_vocabulary_5_1_4'), CONTENT.text('writing_vocabulary_5_2_4'))),
        ),
    ),
)


def observe_resident_update(game, command):
    room = game.s['room']
    board = room == BOARD and command in {
        'onderzoek het heropeningsbericht', 'onderzoek heropeningsbericht',
        'bekijk het heropeningsbericht', 'bekijk heropeningsbericht',
    }
    reply = room == HOUSING and command == 'praat noor over de volgende stap'
    if not (board or reply):
        return False
    task = STAGES[-1].state(game.s)
    if not task.get('complete'):
        print(CONTENT.text('observe_resident_update_print') if board else
              CONTENT.text('observe_resident_update_print_2'))
    elif STAGES[-1].outcome_text(task) == APPOINTMENT:
        print(CONTENT.text('observe_resident_update_print_3') if board else
              CONTENT.text('observe_resident_update_print_4'))
    else:
        print(CONTENT.text('observe_resident_update_print_5') if board else
              CONTENT.text('observe_resident_update_print_6'))
    return True
