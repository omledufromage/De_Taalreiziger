"""Two passenger-facing river assignments with a usable ferry voucher."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice
from taalreiziger.quests.river_ferry import FARE, LANDINGS, MINUTES, NORTH, SOUTH, VOUCHER_QUEST

BUDGET = economy_money('other', 'river_ferry.budget', 'amount')
CITY = CONTENT.text('city')
TITLE = CONTENT.title

STAGES = (
    Stage(
        'river_ferry:choice', CONTENT.text('stages_1_title'), 'A2', NORTH,
        (Source('onderzoek de veerkaart',
                CONTENT.text('stages_sources_1_text', FARE=FARE, MINUTES=MINUTES)),
         Source('onderzoek het verzoek van simeon',
                CONTENT.text('1_sources_2_text', BUDGET=BUDGET),
                'fd_sm_r01', CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        (CONTENT.text('stages_answers_1', FARE=FARE), CONTENT.text('stages_1_answers_2', FARE=FARE), CONTENT.text('stages_1_answers_3', FARE=FARE)),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.text('stages_1_result', FARE=FARE),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'river_ferry:choice', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='reisadvies voor simeon', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model', FARE=FARE, MINUTES=MINUTES),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Stage(
        VOUCHER_QUEST, CONTENT.text('stages_2_title'), 'B1', SOUTH,
        (Source('onderzoek het ontwerp van het veerbericht',
                CONTENT.text('2_sources_1_text')),
         Source('onderzoek de regel voor de brug',
                CONTENT.text('stages_sources_2_text'),
                'fd_sm_r02', CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'river_ferry:notice', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='bericht voor boot en brug', profession='geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model', FARE=FARE),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)
