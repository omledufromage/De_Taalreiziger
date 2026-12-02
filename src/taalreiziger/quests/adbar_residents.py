"""A foundry delivery coordinated with Citadel Adbar's residents."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

CITY = CONTENT.text('city')
TITLE = CONTENT.title
ENTRY = 'fd_ca_foundry_service'
ROUTE = 'fd_ca_foundry_route'
RECEIVING = 'fd_ca_hall_receiving'
DELIVERY = 'fd_ca_delivery_list'
NOTICE = 'fd_ca_hall_notice'
QUIET = 'fd_ca_quiet_gallery'

STAGES = (
    Stage(
        'adbar_halls:door', CONTENT.text('stages_1_title'), 'A1', ENTRY,
        (
            Source('praat elke over de kar', CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de wegwijzer',
                   CONTENT.text('1_sources_2_text'),
                   ROUTE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'adbar_halls:door', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='routekaart', profession='koerier',
    ),
    Stage(
        'adbar_halls:storage', CONTENT.text('stages_2_title'), 'A2', RECEIVING,
        (
            Source('onderzoek de ontvangstkaart',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de leverlijst',
                   CONTENT.text('stages_sources_2_text'),
                   DELIVERY, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'adbar_halls:storage', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='ontvangstboek', profession='handelaar',
    ),
    Stage(
        'adbar_halls:notice', CONTENT.text('stages_3_title'), 'B1', NOTICE,
        (
            Source('onderzoek de aantekening',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de melding',
                   CONTENT.text('3_sources_2_text'),
                   QUIET, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'adbar_halls:notice', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        outcome_fixture='bewonersbericht', profession='geleerde',
    ),
)
