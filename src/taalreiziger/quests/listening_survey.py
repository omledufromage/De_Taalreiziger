"""Silverymoon readers prepare a responsible report on a two-session survey."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
INTAKE = 'sm_survey_intake'
FORMS = 'fd_sm_public_reading'
COMPARISON = 'sm_survey_comparison'
METHOD = 'sm_survey_method'
EDITOR = 'sm_survey_editor'
RECORDS = 'sm_survey_records'
PUBLIC = 'sm_survey_public'

BULLETIN = (CONTENT.text('bulletin'))
HOLD = (CONTENT.text('hold'))


class BulletinStage(Stage):
    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        if (game.s['room'] == PUBLIC and verb in {'onderzoek', 'bekijk'}
                and strip_article(target) == 'enquêtebord'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'listening_survey:count', CONTENT.text('stages_1_title'), 'B1', INTAKE,
        (
            Source('praat ile over de vragen',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de telfiche',
                   CONTENT.text('1_sources_2_text'),
                   FORMS, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'listening_survey:count', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='telnotitie',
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
        'listening_survey:compare', CONTENT.text('stages_2_title'), 'B2', COMPARISON,
        (
            Source('onderzoek de tweede telling',
                   CONTENT.text('2_sources_1_text')),
            Source('praat samira over de vergelijking',
                   CONTENT.text('stages_sources_2_text'),
                   METHOD, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'listening_survey:compare', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='methodenotitie',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
    BulletinStage(
        'listening_survey:publish', CONTENT.text('stages_3_title'), 'C1', EDITOR,
        (
            Source('praat bente over bekendmaken',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek het meetvoorstel',
                   CONTENT.text('3_sources_2_text'),
                   RECORDS, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        BULLETIN,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'listening_survey:publish', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='redactienotitie',
        alternatives=((CONTENT.answers('stages_3_alternatives_1_answers'), HOLD),),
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
