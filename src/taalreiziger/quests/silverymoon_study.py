"""A public reading at a Silverymoon study annex."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

CITY = CONTENT.text('city')
TITLE = CONTENT.title
ENTRY = 'fd_sm_public_study'
BOARD = 'fd_sm_programme_board'
BOOKING = 'fd_sm_booking_desk'
HOURS = 'fd_sm_clock_gallery'
NOTICE = 'fd_sm_notice_desk'
UPDATE = 'fd_sm_access_office'

STAGES = (
    Stage(
        'study:room', CONTENT.text('stages_1_title'), 'A1', ENTRY,
        (
            Source('praat mila over het bezoek',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het programma',
                   CONTENT.text('1_sources_2_text'),
                   BOARD, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'study:room', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='zalenlijst',
    ),
    Stage(
        'study:booking', CONTENT.text('stages_2_title'), 'A2', BOOKING,
        (
            Source('praat sem over de boeking',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het uurrooster',
                   CONTENT.text('stages_sources_2_text'),
                   HOURS, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'study:booking', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='boekingsblad',
    ),
    Stage(
        'study:access', CONTENT.text('stages_3_title'), 'B1', NOTICE,
        (
            Source('onderzoek de oude wegwijzer',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de wijziging',
                   CONTENT.text('3_sources_2_text'),
                   UPDATE, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'study:access', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        outcome_fixture='leesbericht',
    ),
)
