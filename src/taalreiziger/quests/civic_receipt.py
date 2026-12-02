"""A contemporary practice case in a fictional Belgian municipal office."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
ENTRY = 'be_receipt_intake'
DIRECTORY = 'be_receipt_directory'
CHANNEL = 'be_receipt_channel'
GUIDE = 'be_receipt_guide'
REPLY = 'be_receipt_reply'
STATUS = 'be_receipt_status'
NOTES = 'be_receipt_notes'
PRACTICE_EXIT = 'be_receipt_exit'

PORTAL = CONTENT.text('portal')
COUNTER = CONTENT.text('counter')
PORTAL_RECORD = CONTENT.text('portal_record')
COUNTER_RECORD = CONTENT.text('counter_record')
PORTAL_REPLIES = (CONTENT.text('portal_replies_1'), CONTENT.text('portal_replies_2'))
COUNTER_REPLIES = (CONTENT.text('counter_replies_1'), CONTENT.text('counter_replies_2'))


class MunicipalReply(ConditionalUpdate):
    predecessor = 'civic_receipt:channel'
    default_choice = PORTAL
    update_fixture = 'ontvangstbewijs'
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')
    updates = {
        PORTAL: (
            CONTENT.text('updates_1'),
            PORTAL_REPLIES,
        ),
        COUNTER: (
            CONTENT.text('updates_1_2'),
            COUNTER_REPLIES,
        ),
    }

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == NOTES and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'oefennotitie'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'civic_receipt:intake', CONTENT.text('stages_1_title'), 'A2', ENTRY,
        (
            Source('praat noor over haar dossier',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de afsprakenlijst',
                   CONTENT.text('1_sources_2_text'),
                   DIRECTORY, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'civic_receipt:intake', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='afspraakbriefje',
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
        'civic_receipt:channel', CONTENT.text('stages_2_title'), 'B1', CHANNEL,
        (
            Source('praat ilse over indienen',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de indienwijzer',
                   CONTENT.text('stages_sources_2_text'),
                   GUIDE, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        PORTAL,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'civic_receipt:channel', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='indienkaart',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), COUNTER),),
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
    MunicipalReply(
        'civic_receipt:status', CONTENT.text('stages_3_title'), 'B2', REPLY,
        (
            Source('onderzoek het ontvangstbewijs',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de statuswijzer',
                   CONTENT.text('3_sources_2_text'),
                   STATUS, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        PORTAL_REPLIES,
        CONTENT.feedback('stages_3_feedback'),
        PORTAL_RECORD,
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'civic_receipt:status', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='statusbriefje',
        alternatives=((COUNTER_REPLIES, COUNTER_RECORD),),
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
