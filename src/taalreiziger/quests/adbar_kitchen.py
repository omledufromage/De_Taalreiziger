"""Coordinate a promised group meal for the late shift in Citadel Adbar."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
REQUESTS = 'ca_meal_requests'
LABELS = 'fd_ca_r10'
PLANNER = 'ca_meal_planner'
PASSAGES = 'ca_meal_passages'
COUNTER = 'ca_meal_counter'
SERVING = 'ca_meal_serving'
MESSENGER = 'ca_meal_messenger'
NOTICES = 'ca_meal_notices'
BENCH = 'ca_meal_bench'
LATE_WINDOW = 'ca_meal_late_window'

WINDOW = CONTENT.text('window')
TABLE = CONTENT.text('table')
WINDOW_MESSAGE = CONTENT.text('window_message')
TABLE_MESSAGE = CONTENT.text('table_message')
WINDOW_REPLIES = ('laat loket zeven halfacht kaart', CONTENT.text('window_replies_2'))
TABLE_REPLIES = (CONTENT.text('table_replies_1'), CONTENT.text('table_replies_2'))


class Handover(ConditionalUpdate):
    predecessor = 'adbar_kitchen:plan'
    default_choice = WINDOW
    update_fixture = 'keukenbericht'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')
    updates = {
        WINDOW: (CONTENT.text('updates_1'), WINDOW_REPLIES),
        TABLE: (CONTENT.text('updates_1_2'), TABLE_REPLIES),
    }

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == NOTICES and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'ploegbord'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'adbar_kitchen:request', CONTENT.text('stages_1_title'), 'A2', REQUESTS,
        (
            Source('praat drika over het avondeten',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de reserveringslabels',
                   CONTENT.text('1_sources_2_text'),
                   LABELS, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'adbar_kitchen:request', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='keukenkaart',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Stage(
        'adbar_kitchen:plan', CONTENT.text('stages_2_title'), 'B1', PLANNER,
        (
            Source('praat joris over het late loket',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de bereikbaarheidskaart',
                   CONTENT.text('stages_sources_2_text'),
                   PASSAGES, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        WINDOW,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'adbar_kitchen:plan', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='planbriefje',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), TABLE),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
    Handover(
        'adbar_kitchen:message', CONTENT.text('stages_3_title'), 'B1', MESSENGER,
        (
            Source('onderzoek het keukenbericht', CONTENT.text('3_sources_1_text')),
            Source('onderzoek de overdrachtskaart',
                   CONTENT.text('3_sources_2_text'),
                   BENCH, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        WINDOW_REPLIES,
        CONTENT.feedback('stages_3_feedback'),
        WINDOW_MESSAGE,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'adbar_kitchen:message', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='berichtkaart',
        alternatives=((TABLE_REPLIES, TABLE_MESSAGE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (CONTENT.text('3_writing_model_1'),
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
        ),
    ),
)
