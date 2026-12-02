"""Compare two real local paths on the existing Everlund–Silverymoon corridor."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
LODGE = 'walk_rauvin_lodge'
FORK = 'walk_rauvin_access_fork'
CHECK = 'walk_rauvin_access_join'
MARKER = 'walk_rauvin_ramp_approach'
DESK = 'walk_rauvin_access_desk'
TABLE = 'walk_rauvin_access_table'
BOARD = 'walk_rauvin_access_board'
SHORT_MINUTES = 35
RAMP_MINUTES = 50

PUBLIC_NOTICE = (CONTENT.text('public_notice'))
PRIVATE_NOTICE = (CONTENT.text('private_notice'))


class Notice(Stage):
    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if game.s['room'] == BOARD and verb in {'onderzoek', 'bekijk'}:
            state = self.state(game.s)
            if strip_article(subject) == 'routebord':
                print(PUBLIC_NOTICE if state.get('complete') and self.outcome_text(state) == PUBLIC_NOTICE
                      else CONTENT.text('observe_print'))
                return True
            if strip_article(subject) == 'routebrief':
                print(PRIVATE_NOTICE if state.get('complete') and self.outcome_text(state) == PRIVATE_NOTICE
                      else CONTENT.text('observe_print_2'))
                return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'rauvin_access:choice', CONTENT.text('stages_1_title'), 'A2', LODGE,
        (
            Source('praat hedda over de groep',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het padenbord',
                   CONTENT.text('1_sources_2_text', SHORT_MINUTES=SHORT_MINUTES, RAMP_MINUTES=RAMP_MINUTES),
                   FORK, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        (CONTENT.text('stages_answers_1', RAMP_MINUTES=RAMP_MINUTES), CONTENT.text('stages_1_answers_2', RAMP_MINUTES=RAMP_MINUTES)),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'rauvin_access:choice', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='groepskaart',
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
        'rauvin_access:marker', CONTENT.text('stages_2_title'), 'B1', CHECK,
        (
            Source('onderzoek de onderhoudsregel',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het bochtenbord',
                   CONTENT.text('stages_sources_2_text'),
                   MARKER, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'rauvin_access:marker', 'reward'), CONTENT.text('stages_2_location'),
        outcome_fixture='richtingbriefje',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
    Notice(
        'rauvin_access:notice', CONTENT.text('stages_3_title'), 'B2', DESK,
        (
            Source('praat aaf over de ontvangers',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de tekstwijzer',
                   CONTENT.text('3_sources_2_text'),
                   TABLE, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        PUBLIC_NOTICE,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'rauvin_access:notice', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='uitgiftebriefje',
        alternatives=((CONTENT.answers('stages_3_alternatives_1_answers'), PRIVATE_NOTICE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (PUBLIC_NOTICE,
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')),
             (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3'))),
        ),
    ),
)
