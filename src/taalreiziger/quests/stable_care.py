"""Two linked stable assignments on the northbound High Road."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice
from taalreiziger.quests.owned_mount import VOUCHER_QUEST

TITLE = CONTENT.title
CITY = CONTENT.text('city')
NEVERWINTER = 'fd_nw_high_stable'
LEILON = 'fd_ll_hire_stable'

STAGES = (
    Stage(
        'stable_care:arrival', CONTENT.text('stages_1_title'), 'A2', NEVERWINTER,
        (Source('onderzoek het aankomstbord voor ruiters',
                CONTENT.text('stages_sources_1_text')),
         Source('onderzoek het briefje van de ruiter',
                CONTENT.text('1_sources_2_text'),
                'fd_nw_ext02', CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'stable_care:arrival', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aankomstbon van de ruiter', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Stage(
        VOUCHER_QUEST, CONTENT.text('stages_2_title'), 'B1', LEILON,
        (Source('onderzoek de gewijzigde ritafspraak',
                CONTENT.text('2_sources_1_text')),
         Source('onderzoek de rustafspraak tussen de stallen',
                CONTENT.text('stages_sources_2_text'),
                'fd_ll_hire_terms', CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'stable_care:change', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='gewijzigde vertrektijd van de ruiter', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)
