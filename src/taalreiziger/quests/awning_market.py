"""A public pitch and competing stall proposals on the Lower City approach."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.awning_trade import CANVAS, COTTON, FINAL, RULE_TEXT, STALL
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
DESK = 'fd_bg_awning_desk'
LEDGER = 'fd_bg_awning_ledger'
RULE_COMMAND = 'onderzoek de herziene strook'

STAGES = (
    Stage(
        'awning_market:meeting', CONTENT.text('stages_1_title'), 'A2', DESK,
        (Source('onderzoek de afspraakkaart voor de kraam',
                CONTENT.text('stages_sources_1_text')),
         Source('onderzoek het verzoek van de bezoeker',
                CONTENT.text('1_sources_2_text'),
                'fd_bg_r06', CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'awning_market:meeting', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='afspraak bij het kraamloket', profession='koerier',
    ),
    Stage(
        'awning_market:width', CONTENT.text('stages_2_title'), 'B1', LEDGER,
        (Source(RULE_COMMAND,
                CONTENT.text('2_sources_1_text_2') + RULE_TEXT + CONTENT.text('2_sources_1_text'),
                STALL, CONTENT.text('2_sources_1_location')),
         Source('onderzoek het eerdere meetblad',
                CONTENT.text('stages_sources_2_text'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'awning_market:width', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='vrije ruimte bij de luifel', profession='geleerde',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Stage(
        FINAL, CONTENT.text('stages_3_title'), 'B2', DESK,
        (Source('onderzoek de twee aanvragen voor de luifel',
                CONTENT.text('3_sources_1_text')),
         Source('onderzoek de toewijzingsregel',
                CONTENT.text('3_sources_2_text'),
                LEDGER, CONTENT.text('3_sources_2_location'))),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        COTTON, CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'awning_market:publish', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='toewijzing onder de luifel', profession='handelaar',
        alternatives=((CONTENT.answers('stages_3_alternatives_1_answers'), CANVAS),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (CONTENT.text('3_writing_model_1'),
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)
