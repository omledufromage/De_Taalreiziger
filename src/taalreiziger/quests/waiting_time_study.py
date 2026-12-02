"""A research-ateler exercise on interpreting two summaries of waiting time."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
INTAKE = 'wd_wait_study_intake'
TIMES = 'fd_wd_study'
CALCULATE = 'wd_wait_study_calculate'
RULES = 'wd_wait_study_rules'
VERIFY = 'wd_wait_study_verify'
CONTROL = 'wd_wait_study_control'
REPORT = 'wd_wait_study_report'
BRIEF = 'wd_wait_study_brief'
PUBLICATION = 'wd_wait_study_public'
ANNOTATIONS = 'wd_wait_study_annotations'

TYPICAL = (CONTENT.text('typical'))
BOTH = (CONTENT.text('both'))


class Publishing(Stage):
    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        if (game.s['room'] == PUBLICATION and verb in {'onderzoek', 'bekijk'}
                and strip_article(target) == 'onderzoeksbord'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'waiting_time_study:read', CONTENT.text('stages_1_title'), 'A2', INTAKE,
        (
            Source('praat imel over de telling',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de meetlijst',
                   CONTENT.text('1_sources_2_text'),
                   TIMES, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'waiting_time_study:read', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='meetaantekening',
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
        'waiting_time_study:calculate', CONTENT.text('stages_2_title'), 'B1', CALCULATE,
        (
            Source('onderzoek het sorteerblad',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de rekenkaart',
                   CONTENT.text('stages_sources_2_text'),
                   RULES, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'waiting_time_study:calculate', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='rekenstrook',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
    Stage(
        'waiting_time_study:check', CONTENT.text('stages_3_title'), 'B2', VERIFY,
        (
            Source('onderzoek de telnotitie',
                   CONTENT.text('3_sources_1_text')),
            Source('praat lea over de controle',
                   CONTENT.text('3_sources_2_text'),
                   CONTROL, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'waiting_time_study:check', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='controlebesluit',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
        ),
    ),
    Publishing(
        'waiting_time_study:publish', CONTENT.text('stages_4_title'), 'C1', REPORT,
        (
            Source('praat edo over het bord',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek de publicatiewijzer',
                   CONTENT.text('4_sources_2_text'),
                   BRIEF, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        TYPICAL,
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'waiting_time_study:publish', 'reward'),
        CONTENT.text('stages_4_location'),
        outcome_fixture='publicatienotitie',
        alternatives=((CONTENT.answers('stages_4_alternatives_1_answers'), BOTH),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (TYPICAL, BOTH),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4'))),
        ),
    ),
)
