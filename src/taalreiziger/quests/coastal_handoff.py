"""The Neverwinter to Luskan service and its public shipping instructions."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

from taalreiziger.engine.foundation import travel_services
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
NEVERWINTER = 'fd_nw_ext01'
LUSKAN = 'fd_ls_coast_pier'
boat = next(service for service in travel_services(NEVERWINTER) if service[0] == LUSKAN)
FARE, HOURS = boat[3:]
BUDGET = economy_money('other', 'coast_handoff.budget', 'amount')
ordinary, fast = (service for service in travel_services('fd_nw_stop') if service[0] == 'fd_ls_stop')
_, _, _, ORDINARY_FARE, ORDINARY_HOURS = ordinary
_, _, _, FAST_FARE, FAST_HOURS = fast

STAGES = (
    Stage(
        'coast_handoff:choice', CONTENT.text('stages_1_title'), 'A2–B1', NEVERWINTER,
        (Source('onderzoek de kustdienst naar luskan',
                CONTENT.text('stages_sources_1_text', FARE=FARE, HOURS=HOURS)),
         Source('onderzoek de reisaanvraag voor de handbrief',
                CONTENT.text('1_sources_2_text', BUDGET=BUDGET, ORDINARY_FARE=ORDINARY_FARE, ORDINARY_HOURS=ORDINARY_HOURS, FAST_FARE=FAST_FARE, FAST_HOURS=FAST_HOURS)),
         ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        (CONTENT.text('stages_answers_1', FARE=FARE, HOURS=HOURS), CONTENT.text('stages_1_answers_2', FARE=FARE, HOURS=HOURS), CONTENT.text('stages_1_answers_3', FARE=FARE, HOURS=HOURS)),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.text('stages_1_result', FARE=FARE, HOURS=HOURS),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'coast_handoff:choice', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='reisadvies voor de handbrief', profession='koerier',
    ),
    Stage(
        'coast_handoff:receipt', CONTENT.text('stages_2_title'), 'B1', LUSKAN,
        (Source('onderzoek de ontvangstvoorwaarden voor handbrieven',
                CONTENT.text('2_sources_1_text')),
         Source('onderzoek het briefje van het vrachtloket',
                CONTENT.text('stages_sources_2_text'),
                'fd_ls_guild', CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'coast_handoff:receipt', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='bevestiging van de handbrief', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
)
