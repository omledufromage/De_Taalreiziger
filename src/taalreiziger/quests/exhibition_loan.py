"""Arrange the display and eventual handover of a carpenter’s patterns."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
ENTRY = 'loan_nw_intake'
LIST = 'fd_nw_market'
PERMISSION = 'loan_ll_permission'
TERMS = 'fd_ll_workshop'
MODEL_RACK = 'loan_ll_models'
PACK = 'loan_wd_pack'
PROCEDURE = 'loan_wd_procedure'
CARRIER_BAY = 'loan_wd_carrier_bay'
PROOFS = 'loan_wd_proofs'
AUDIT = 'loan_nw_audit'
DRAFTS = 'loan_nw_drafts'
EDITOR = 'loan_nw_editor'
DISPLAY = 'loan_nw_display'
CAMPAIGN_BOARD = 'loan_nw_exhibit_board'
WRAPUP = 'loan_nw_wrapup'
RETURN = 'loan_nw_return'
MAIL = 'loan_nw_mail'

ORIGINAL = CONTENT.text('original')
COPY = CONTENT.text('copy')
ORIGINAL_DISPLAY = CONTENT.text('original_display')
COPY_DISPLAY = CONTENT.text('copy_display')
ORIGINAL_END = CONTENT.text('original_end')
COPY_END = CONTENT.text('copy_end')


class LoanDependent(ConditionalUpdate):
    predecessor = 'exhibition_loan:permission'
    default_choice = ORIGINAL
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')


class Packing(LoanDependent):
    update_fixture = 'verpakkingskaart'
    updates = {
        ORIGINAL: (
            CONTENT.text('updates_1'),
            (CONTENT.text('updates_2_1'), CONTENT.text('updates_2')),
        ),
        COPY: (
            CONTENT.text('updates_1_2'),
            (CONTENT.text('updates_2_1_2'), CONTENT.text('updates_2_2')),
        ),
    }


class Caption(LoanDependent):
    update_fixture = 'toestemmingsafschrift'
    updates = {
        ORIGINAL: (
            CONTENT.text('updates_1_3'),
            (CONTENT.text('updates_2_1_3'), CONTENT.text('updates_2_3')),
        ),
        COPY: (
            CONTENT.text('updates_1_4'),
            (CONTENT.text('updates_2_1_4'), CONTENT.text('updates_2_4')),
        ),
    }

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == CAMPAIGN_BOARD and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'tentoonstellingsbord'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


class Handover(LoanDependent):
    update_fixture = 'afsluitkaart'
    updates = {
        ORIGINAL: (
            CONTENT.text('updates_1_5'),
            (CONTENT.text('updates_2_1_5'), CONTENT.text('updates_2_5')),
        ),
        COPY: (
            CONTENT.text('updates_1_6'),
            (CONTENT.text('updates_2_1_6'), CONTENT.text('updates_2_6')),
        ),
    }

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == MAIL and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'bodelijst'):
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print_2'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'exhibition_loan:intake', CONTENT.text('stages_1_title'), 'B1', ENTRY,
        (
            Source('praat jonas over de tentoonstelling',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de stuklijst',
                   CONTENT.text('1_sources_2_text'),
                   LIST, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'exhibition_loan:intake', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='aanvraagstrook',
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
        'exhibition_loan:permission', CONTENT.text('stages_2_title'), 'B2', PERMISSION,
        (
            Source('praat dena over het werkblad',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de uitleenvoorwaarden',
                   CONTENT.text('stages_sources_2_text'),
                   TERMS, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        ORIGINAL,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'exhibition_loan:permission', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='toestemming',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), COPY),),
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
    Packing(
        'exhibition_loan:packing', CONTENT.text('stages_3_title'), 'B1', PACK,
        (
            Source('onderzoek de verpakkingskaart',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de ontvangstprocedure',
                   CONTENT.text('3_sources_2_text'),
                   PROCEDURE, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        Packing.updates[ORIGINAL][1],
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'), economy_amount('quests', 'exhibition_loan:packing', 'reward'),
        CONTENT.text('stages_3_location'),
        outcome_fixture='vervoerbriefje',
        alternatives=((Packing.updates[COPY][1], CONTENT.text('3_alternatives_1_2')),),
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
    Stage(
        'exhibition_loan:register', CONTENT.text('stages_4_title'), 'B2', AUDIT,
        (
            Source('onderzoek het ontwerpregister',
                   CONTENT.text('4_sources_1_text')),
            Source('praat saskia over het onderscheid',
                   CONTENT.text('4_sources_2_text'),
                   DRAFTS, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'), economy_amount('quests', 'exhibition_loan:register', 'reward'),
        CONTENT.text('stages_4_location'),
        outcome_fixture='registercorrectie',
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            CONTENT.text('stages_4_writing_model'),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')),
             (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4'))),
        ),
    ),
    Caption(
        'exhibition_loan:caption', CONTENT.text('stages_5_title'), 'C1', EDITOR,
        (
            Source('onderzoek het toestemmingsafschrift',
                   CONTENT.text('5_sources_1_text')),
            Source('onderzoek de zaalrichtlijn',
                   CONTENT.text('5_sources_2_text'),
                   DISPLAY, CONTENT.text('5_sources_2_location')),
        ),
        CONTENT.text('stages_5_goal'),
        CONTENT.text('stages_5_prompt'),
        Caption.updates[ORIGINAL][1],
        CONTENT.feedback('stages_5_feedback'),
        ORIGINAL_DISPLAY,
        CONTENT.text('stages_5_followup'), economy_amount('quests', 'exhibition_loan:caption', 'reward'),
        CONTENT.text('stages_5_location'),
        outcome_fixture='bijschrift',
        alternatives=((Caption.updates[COPY][1], COPY_DISPLAY),),
        writing=WritingPractice(
            CONTENT.text('stages_5_writing_prompt'),
            CONTENT.text('stages_5_writing_checklist'),
            (ORIGINAL_DISPLAY, COPY_DISPLAY),
            ((CONTENT.text('5_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_5')),
             (CONTENT.text('writing_vocabulary_2_1_5'), CONTENT.text('5_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_5'), CONTENT.text('writing_vocabulary_3_2_5'))),
        ),
    ),
    Handover(
        'exhibition_loan:handover', CONTENT.text('stages_6_title'), 'B1', WRAPUP,
        (
            Source('onderzoek de afsluitkaart', CONTENT.text('6_sources_1_text')),
            Source('onderzoek de bodeafspraak',
                   CONTENT.text('6_sources_2_text'),
                   RETURN, CONTENT.text('6_sources_2_location')),
        ),
        CONTENT.text('stages_6_goal'),
        CONTENT.text('stages_6_prompt'),
        Handover.updates[ORIGINAL][1],
        CONTENT.feedback('stages_6_feedback'),
        ORIGINAL_END,
        CONTENT.text('stages_6_followup'), economy_amount('quests', 'exhibition_loan:handover', 'reward'),
        CONTENT.text('stages_6_location'),
        outcome_fixture='afhaalstrook',
        alternatives=((Handover.updates[COPY][1], COPY_END),),
        writing=WritingPractice(
            CONTENT.text('stages_6_writing_prompt'),
            CONTENT.text('stages_6_writing_checklist'),
            (CONTENT.text('6_writing_model_1'),
             CONTENT.text('6_writing_model_2')),
            ((CONTENT.text('6_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_6')),
             (CONTENT.text('writing_vocabulary_2_1_6'), CONTENT.text('6_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_6'), CONTENT.text('writing_vocabulary_3_2_6'))),
        ),
    ),
)
