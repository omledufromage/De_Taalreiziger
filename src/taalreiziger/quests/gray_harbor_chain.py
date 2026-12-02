"""Reading and correspondence around a short delivery at Gray Harbor."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

CITY = CONTENT.text('city')
TITLE = CONTENT.title
START = 'fd_bg_goods_counter'
DOCK = 'fd_bg_receiving_pier'
OFFICE = 'fd_bg_ledger_office'
BENCH = 'fd_bg_checking_bench'
WINDOW = 'fd_bg_carrier_window'
MESSAGES = 'fd_bg_message_shelf'

STAGES = (
    Stage(
        'gray_harbor:receipt', CONTENT.text('stages_1_title'), 'A2', START,
        (
            Source('onderzoek het bestelblad',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de ontvangstbon',
                   CONTENT.text('1_sources_2_text'),
                   DOCK, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'gray_harbor:receipt', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='ontvangstregister', profession='handelaar',
    ),
    Stage(
        'gray_harbor:handling', CONTENT.text('stages_2_title'), 'B1', OFFICE,
        (
            Source('onderzoek de opslagafspraak',
                   CONTENT.text('2_sources_1_text')),
            Source('praat yara over de rol',
                   CONTENT.text('stages_sources_2_text'),
                   BENCH, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'gray_harbor:handling', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='opslagregister', profession='handelaar',
    ),
    Stage(
        'gray_harbor:message', CONTENT.text('stages_3_title'), 'B2', WINDOW,
        (
            Source('onderzoek het leveringsbericht',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de voorwaarden',
                   CONTENT.text('3_sources_2_text'),
                   MESSAGES, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'gray_harbor:message', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        outcome_fixture='berichtenregister', profession='koerier',
    ),
)
