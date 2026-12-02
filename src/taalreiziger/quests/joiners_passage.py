"""Verify a repair and reopen a short public path in Neverwinter."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
BENCH = 'fd_nw_joiners_bench'
COUNTER = 'fd_nw_residents_desk'
YARD = 'fd_nw_sorting_yard'
OFFICE = 'fd_nw_works_office'
OPENING = 'joiners_passage:notice'
EXIT = CONTENT.text('exit')
ENTRY_REQUIREMENTS = {(BENCH, COUNTER): OPENING, (COUNTER, BENCH): OPENING}

STAGES = (
    Stage(
        'joiners_passage:repair', CONTENT.text('stages_1_title'), 'A2', BENCH,
        (Source('onderzoek de herstelbon voor de poort',
                CONTENT.text('stages_sources_1_text')),
         Source('onderzoek de labels van de latten',
                CONTENT.text('1_sources_2_text'),
                YARD, CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'joiners_passage:repair', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='herstelde sluitlat', profession='handelaar',
    ),
    Stage(
        OPENING, CONTENT.text('stages_2_title'), 'B1', COUNTER,
        (Source('onderzoek de oude melding bij het bewonersloket',
                CONTENT.text('2_sources_1_text')),
         Source('onderzoek het ondertekende controlerapport',
                CONTENT.text('stages_sources_2_text'),
                OFFICE, CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'joiners_passage:notice', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='actuele melding bij de poort',
        profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
)
