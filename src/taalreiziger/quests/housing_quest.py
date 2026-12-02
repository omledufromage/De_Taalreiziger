"""A simulated contemporary Belgian housing-maintenance thread."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage

TITLE = CONTENT.title
CITY = CONTENT.text('city')
MORNING = CONTENT.text('morning')
AFTERNOON = CONTENT.text('afternoon')
UPDATES = {
    MORNING: (
        CONTENT.text('updates_1'),
        frozenset((CONTENT.text('updates_2_1'), CONTENT.text('updates_2'))),
    ),
    AFTERNOON: (
        CONTENT.text('updates_1_2'),
        frozenset((CONTENT.text('updates_2_1_2'), CONTENT.text('updates_2_2'))),
    ),
}


class AppointmentUpdate(ConditionalUpdate):
    predecessor = 'housing:book'
    default_choice = MORNING
    updates = UPDATES
    update_fixture = 'wijzigingsmail'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')


STAGES = (
    Stage(
        'housing:report', CONTENT.text('stages_1_title'), 'A2', 'housing_report',
        (
            Source('onderzoek het meldformulier', CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de aantekening van de bewoner', CONTENT.text('1_sources_2_text'),
                   'housing_report_source', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'housing:report', 'reward'), CONTENT.text('stages_1_location'),
        CONTENT.text('stages_1_self_check'),
        'meldingsbevestiging', 'koerier',
    ),
    Stage(
        'housing:book', CONTENT.text('stages_2_title'), 'A2', 'housing_book',
        (
            Source('onderzoek de twee offertes', CONTENT.text('2_sources_1_text')),
            Source('onderzoek de agenda van de bewoner', CONTENT.text('stages_sources_2_text'),
                   'housing_book_source', CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'), CONTENT.feedback('stages_2_feedback'),
        MORNING,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'housing:book', 'reward'), CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        'oorspronkelijke afspraak', 'koerier',
        (((CONTENT.text('stages_2_alternatives_1'),CONTENT.text('stages_alternatives_1_2')), AFTERNOON),),
    ),
    AppointmentUpdate(
        'housing:update', CONTENT.text('stages_3_title'), 'B1', 'housing_change',
        (
            Source('onderzoek de wijzigingsmail', CONTENT.text('3_sources_1_text')),
            Source('onderzoek het antwoordblad', CONTENT.text('3_sources_2_text'),
                   'housing_change_source', CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'housing:update', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        'nieuwe afspraak', 'koerier',
        (((CONTENT.text('stages_3_alternatives_1'),CONTENT.text('3_alternatives_1_2_2')),
          CONTENT.text('3_alternatives_1_2')),),
    ),
    Stage(
        'housing:access', CONTENT.text('stages_4_title'), 'B1', 'housing_access',
        (
            Source('onderzoek het toegangsbericht', CONTENT.text('4_sources_1_text')),
            Source('onderzoek de vraag van de hersteller', CONTENT.text('4_sources_2_text'),
                   'housing_access_source', CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'housing:access', 'reward'), CONTENT.text('stages_4_location'),
        CONTENT.text('stages_4_self_check'),
        'toegangsafspraak', 'koerier',
    ),
    Stage(
        'housing:finish', CONTENT.text('stages_5_title'), 'B1', 'housing_finish',
        (
            Source('onderzoek het werkverslag', CONTENT.text('5_sources_1_text')),
            Source('onderzoek de notitie van de beheerder', CONTENT.text('5_sources_2_text'),
                   'housing_finish_source', CONTENT.text('5_sources_2_location')),
        ),
        CONTENT.text('stages_5_goal'),
        CONTENT.text('stages_5_prompt'),
        CONTENT.answers('stages_5_answers'),
        CONTENT.feedback('stages_5_feedback'),
        CONTENT.feedback('stages_5_result'),
        CONTENT.text('stages_5_followup'), economy_amount('quests', 'housing:finish', 'reward'), CONTENT.text('stages_5_location'),
        CONTENT.text('stages_5_self_check'),
        'bewonersmail', 'koerier',
    ),
)
