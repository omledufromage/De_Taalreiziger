"""Compare real High Road fares and clarify a one-way riding agreement."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

from taalreiziger.engine.foundation import RIDE_FARE, RIDE_HOURS, travel_services
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
WATERDEEP = 'fd_wd_hire_stable'
LEILON = 'fd_ll_hire_stable'
OFFERS = 'fd_wd_hire_offers'
RETURN_TERMS = 'fd_ll_hire_terms'
BUDGET = economy_money('other', 'stable_hire.budget', 'amount')
FAST_CARAVAN = next((price, hours) for target, kind, _, price, hours in travel_services('fd_wd_stop')
                     if target == 'fd_ll_stop' and kind == 'snelle')

STAGES = (
    Stage(
        'stable_hire:offer', CONTENT.text('stages_1_title'), 'A2', WATERDEEP,
        (
            Source('praat liesbeth over de reis',
                   CONTENT.text('stages_sources_1_text', BUDGET=BUDGET)),
            Source('onderzoek de ritprijzen',
                   CONTENT.text('1_sources_2_text', RIDE_FARE=RIDE_FARE, RIDE_HOURS=RIDE_HOURS, value=FAST_CARAVAN[0], value_4=FAST_CARAVAN[1]),
                   OFFERS, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        (CONTENT.text('stages_answers_1', RIDE_FARE=RIDE_FARE, RIDE_HOURS=RIDE_HOURS), CONTENT.text('stages_1_answers_2', RIDE_FARE=RIDE_FARE, RIDE_HOURS=RIDE_HOURS)),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.text('stages_1_result', RIDE_HOURS=RIDE_HOURS, RIDE_FARE=RIDE_FARE),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'stable_hire:offer', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='ritadvies', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model', RIDE_HOURS=RIDE_HOURS, RIDE_FARE=RIDE_FARE),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Stage(
        'stable_hire:return', CONTENT.text('stages_2_title'), 'B1', LEILON,
        (
            Source('praat bram over de aankomst',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de huurvoorwaarden',
                   CONTENT.text('stages_sources_2_text'),
                   RETURN_TERMS, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'stable_hire:return', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='huurbevestiging', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)
