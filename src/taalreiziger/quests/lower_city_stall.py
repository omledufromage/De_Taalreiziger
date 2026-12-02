"""A Lower City temporary stall permit and a revised notice for neighbours."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

CITY = CONTENT.text('city')
TITLE = CONTENT.title
DESK = 'fd_bg_permit_desk'
PLACES = 'fd_bg_stall_square'
FORMS = 'fd_bg_form_gallery'
NOTICE = 'fd_bg_resident_notice'
PIER = 'fd_bg_temple_porch'
ALCOVE = 'fd_bg_signwriters_alcove'

STAGES = (
    Stage(
        'lower_city:permit', CONTENT.text('stages_1_title'), 'A2', DESK,
        (
            Source('praat lina over de kraam',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de plaatsen',
                   CONTENT.text('1_sources_2_text'),
                   PLACES, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'lower_city:permit', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aanvraag', profession='handelaar',
    ),
    Stage(
        'lower_city:notice', CONTENT.text('stages_2_title'), 'B1', NOTICE,
        (
            Source('onderzoek de vergunning',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het bericht van allandra',
                   CONTENT.text('stages_sources_2_text'),
                   PIER, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'lower_city:notice', 'reward'), CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        outcome_fixture='buurtbericht', profession='geleerde',
    ),
)
