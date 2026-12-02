"""A contested Dock Ward permit and the city's response to guild pressure."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
OFFICE = 'fd_wd_ext01'
LOADING = 'fd_wd_civic_loading'
WATCH = 'fd_wd_watch_desk'
RECEIVING = 'fd_wd_receiving_office'
INFORMATION = 'fd_wd_ext05'
YARD = 'fd_wd_ext04'
BOARD = 'fd_wd_dock_noticeboard'

REGISTER_NOTE = (CONTENT.text('register_note'))
MEETING = (CONTENT.text('meeting'))
STAGES = (
    Stage(
        'dock_permit:signature', CONTENT.text('stages_1_title'), 'B1', OFFICE,
        (
            Source('onderzoek het kadeformulier',
                   CONTENT.text('stages_sources_1_text')),
            Source('praat jasmin over haar handtekening',
                   CONTENT.text('1_sources_2_text'),
                   LOADING, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'dock_permit:signature', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aantekening bij het kadeformulier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'dock_permit:sequence', CONTENT.text('stages_2_title'), 'B2', WATCH,
        (
            Source('onderzoek het volgblad van staget',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de regeling voor wijzigingen',
                   CONTENT.text('stages_sources_2_text'),
                   RECEIVING, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'dock_permit:sequence', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='instructie voor de wacht',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'dock_permit:lobby', CONTENT.text('stages_3_title'), 'B2', YARD,
        (
            Source('onderzoek de brief van het schippersgilde',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de notitie van jalester',
                   CONTENT.text('3_sources_2_text'),
                   INFORMATION, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'dock_permit:lobby', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='verslag van het aanbod',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
    Stage(
        'dock_permit:disposition', CONTENT.text('stages_4_title'), 'C1', INFORMATION,
        (
            Source('praat lotte over de kadeprocedure',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek de reactie van de gebruikers',
                   CONTENT.text('4_sources_2_text'),
                   BOARD, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        REGISTER_NOTE,
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'dock_permit:disposition', 'reward'), CONTENT.text('stages_4_location'), outcome_fixture='besluit over het vervolg',
        alternatives=((CONTENT.answers('stages_4_alternatives_1_answers'), MEETING),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4')),
             (CONTENT.text('writing_vocabulary_4_1_4'), CONTENT.text('writing_vocabulary_4_2_4')), (CONTENT.text('writing_vocabulary_5_1_4'), CONTENT.text('writing_vocabulary_5_2_4'))),
        ),
    ),
)


def observe_permit_outcome(game, command):
    room = game.s['room']
    register = room == INFORMATION and command in {
        'onderzoek het kaderegister', 'onderzoek kaderegister', 'bekijk het kaderegister', 'bekijk kaderegister',
    }
    reply = room == LOADING and command == 'praat jasmin over het vervolg'
    if not (register or reply):
        return False
    state = STAGES[-1].state(game.s)
    if not state.get('complete'):
        print(CONTENT.text('observe_permit_outcome_print') if register else
              CONTENT.text('observe_permit_outcome_print_2'))
    elif STAGES[-1].outcome_text(state) == REGISTER_NOTE:
        print(CONTENT.text('observe_permit_outcome_print_3')
              if register else CONTENT.text('observe_permit_outcome_print_4'))
    else:
        print(CONTENT.text('observe_permit_outcome_print_5')
              if register else CONTENT.text('observe_permit_outcome_print_6'))
    return True
