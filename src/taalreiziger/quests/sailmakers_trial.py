"""A trial shift in the Lower City’s fictional sailmakers’ workshop."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
INTAKE = 'bg_trial_intake'
SIGN = 'bg_trial_sign'
PLANNER = 'bg_trial_planner'
ROSTER = 'bg_trial_roster'
SUPERVISOR = 'bg_trial_supervisor'
AGREEMENT = 'bg_trial_agreement'
REFERENCE = 'bg_trial_reference'
WORK_LOG = 'bg_trial_work_log'
DISPATCH = 'bg_trial_dispatch'

MORNING = CONTENT.text('morning')
AFTERNOON = CONTENT.text('afternoon')
COUNTED = CONTENT.text('counted')
MEASURED = CONTENT.text('measured')
MORNING_REPLIES = (CONTENT.text('morning_replies_1'), CONTENT.text('morning_replies_2'))
AFTERNOON_REPLIES = (CONTENT.text('afternoon_replies_1'), CONTENT.text('afternoon_replies_2'))


class ReferenceStage(ConditionalUpdate):
    predecessor = 'sailmakers_trial:shift'
    default_choice = MORNING
    update_fixture = 'proefverslag'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')
    updates = {
        MORNING: (
            CONTENT.text('updates_1'),
            MORNING_REPLIES,
        ),
        AFTERNOON: (
            CONTENT.text('updates_1_2'),
            AFTERNOON_REPLIES,
        ),
    }

    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        if (game.s['room'] == DISPATCH and verb in {'onderzoek', 'bekijk'}
                and strip_article(target) == 'verzendregister'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'sailmakers_trial:entrance', CONTENT.text('stages_1_title'), 'A1', INTAKE,
        (
            Source('praat elin over haar bezoek',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het ingangsbord',
                   CONTENT.text('1_sources_2_text'),
                   SIGN, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'sailmakers_trial:entrance', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='aanmeldkaart', profession='handelaar',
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
        'sailmakers_trial:shift', CONTENT.text('stages_2_title'), 'A2', PLANNER,
        (
            Source('praat adriaan over de proefdag',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het proefrooster',
                   CONTENT.text('stages_sources_2_text'),
                   ROSTER, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        MORNING,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'sailmakers_trial:shift', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='afsprakenkaart', profession='handelaar',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), AFTERNOON),),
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
    Stage(
        'sailmakers_trial:limits', CONTENT.text('stages_3_title'), 'B1', SUPERVISOR,
        (
            Source('praat mora over een extra vraag',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de taakafspraak',
                   CONTENT.text('3_sources_2_text'),
                   AGREEMENT, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'sailmakers_trial:limits', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='ploegbericht', profession='handelaar',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
        ),
    ),
    ReferenceStage(
        'sailmakers_trial:reference', CONTENT.text('stages_4_title'), 'B2', REFERENCE,
        (
            Source('onderzoek het proefverslag',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek de richtlijn',
                   CONTENT.text('4_sources_2_text'),
                   WORK_LOG, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        MORNING_REPLIES,
        CONTENT.feedback('stages_4_feedback'),
        COUNTED,
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'sailmakers_trial:reference', 'reward'),
        CONTENT.text('stages_4_location'),
        outcome_fixture='referentiekaart', profession='handelaar',
        alternatives=((AFTERNOON_REPLIES, MEASURED),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4'))),
        ),
    ),
)
