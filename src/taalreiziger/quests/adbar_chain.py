"""Adbar's supervised visitor route, from the Caravan Door to a reading hall."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

TITLE = CONTENT.title
CITY = CONTENT.text('city')
COURT = 'fd_ca_reception'
QUEUE = 'fd_ca_waiting'
RAMP = 'fd_ca_ramp'
DISPATCH = 'fd_ca_dispatch'
SCALES = 'fd_ca_scales'
LOADING = 'fd_ca_loading'
INSPECTION = 'fd_ca_inspection'
RECORDS = 'fd_ca_records'
LANDING = 'fd_ca_landing'

STAGES = (
    Stage(
        'adbar:entry', CONTENT.text('stages_1_title'), 'A1', COURT,
        (
            Source('praat brina over het bezoek',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het bord',
                   CONTENT.text('1_sources_2_text'),
                   QUEUE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'adbar:entry', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='bezoekerslijst', profession='koerier',
    ),
    Stage(
        'adbar:freight', CONTENT.text('stages_2_title'), 'A2', DISPATCH,
        (
            Source('onderzoek de vrachtbrief',
                   CONTENT.text('2_sources_1_text'),
                   SCALES, CONTENT.text('2_sources_1_location')),
            Source('onderzoek het laadbord',
                   CONTENT.text('stages_sources_2_text'),
                   LOADING, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'adbar:freight', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='vrachtregister', profession='handelaar',
    ),
    Stage(
        'adbar:report', CONTENT.text('stages_3_title'), 'B1', INSPECTION,
        (
            Source('praat drorn waranvil over de doorgang',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek het verslag',
                   CONTENT.text('3_sources_2_text'),
                   RECORDS, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'adbar:report', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        outcome_fixture='doorgangsbericht', profession='geleerde',
    ),
)

ENTRY_REQUIREMENTS = {
    (COURT, RAMP): STAGES[0].KEY,
    (DISPATCH, INSPECTION): STAGES[1].KEY,
    (INSPECTION, LANDING): STAGES[2].KEY,
}
