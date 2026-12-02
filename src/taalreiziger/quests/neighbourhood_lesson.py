"""An A1–B1 welcome route for a first neighbourhood activity."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
WELCOME = 'nw_lesson_welcome'
SIGN = 'fd_nw_ext05'
ACTIVITY = 'nw_lesson_activity'
SUPPLIES = 'nw_lesson_supplies'
UPDATE = 'nw_lesson_update'
LETTERS = 'nw_lesson_letters'
GUEST = 'nw_lesson_guest'
POLICY = 'nw_lesson_policy'
BOARD = 'nw_lesson_board'
BENCH = 'nw_lesson_bench'
READING_ROOM = 'nw_lesson_reading_room'
DRAWING_ROOM = 'nw_lesson_drawing_room'

READ = CONTENT.text('read')
DRAW = CONTENT.text('draw')
READ_UPDATE = CONTENT.text('read_update')
DRAW_UPDATE = CONTENT.text('draw_update')
VISITOR_NOTICE = CONTENT.text('visitor_notice')
READ_REPLIES = (CONTENT.text('read_replies_1'), CONTENT.text('read_replies_2'))
DRAW_REPLIES = (CONTENT.text('draw_replies_1'), CONTENT.text('draw_replies_2'))


class RevisedTime(ConditionalUpdate):
    predecessor = 'neighbourhood_lesson:activity'
    default_choice = READ
    update_fixture = 'laatste briefje'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')
    updates = {
        READ: (
            CONTENT.text('updates_1'),
            READ_REPLIES,
        ),
        DRAW: (
            CONTENT.text('updates_1_2'),
            DRAW_REPLIES,
        ),
    }


class GuestNotice(Stage):
    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == BOARD and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'bezoekerskaart'):
            state = self.state(game.s)
            print(VISITOR_NOTICE if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'neighbourhood_lesson:arrival', CONTENT.text('stages_1_title'), 'A1', WELCOME,
        (
            Source('praat mila over haar eerste les',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het startbord',
                   CONTENT.text('1_sources_2_text'),
                   SIGN, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'neighbourhood_lesson:arrival', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='welkomstkaart',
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
        'neighbourhood_lesson:activity', CONTENT.text('stages_2_title'), 'A1', ACTIVITY,
        (
            Source('praat lotte over de les',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de activiteitenkaart',
                   CONTENT.text('stages_sources_2_text'),
                   SUPPLIES, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        READ,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'neighbourhood_lesson:activity', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='inschrijfbriefje',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), DRAW),),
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
    RevisedTime(
        'neighbourhood_lesson:update', CONTENT.text('stages_3_title'), 'A2', UPDATE,
        (
            Source('onderzoek het laatste briefje',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de leeswijzer',
                   CONTENT.text('3_sources_2_text'),
                   LETTERS, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        READ_REPLIES,
        CONTENT.feedback('stages_3_feedback'),
        READ_UPDATE,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'neighbourhood_lesson:update', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='tijdbriefje',
        alternatives=((DRAW_REPLIES, DRAW_UPDATE),),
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
    GuestNotice(
        'neighbourhood_lesson:guest', CONTENT.text('stages_4_title'), 'B1', GUEST,
        (
            Source('praat mila over de buur',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek de bezoekersafspraak',
                   CONTENT.text('4_sources_2_text'),
                   POLICY, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'neighbourhood_lesson:guest', 'reward'),
        CONTENT.text('stages_4_location'),
        outcome_fixture='kijkafspraak',
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            CONTENT.text('stages_4_writing_model'),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4'))),
        ),
    ),
)
