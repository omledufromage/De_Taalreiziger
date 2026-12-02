"""A small visitor loan service at Citadel Adbar's working halls."""
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money
from taalreiziger.engine import answer_fields

CONTENT = load_content(__name__)

from taalreiziger.records import objects
from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests import linked_quest
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
RECORD = 'adbar_lamp_loan'
LOAN = objects.placements('loans.json')[RECORD]
COUNTER = LOAN['room']
ITEM_NAME = objects.item(LOAN['item'])['nl']
MODEL_BAY = 'fd_ca_lamp_model_bay'
REPAIRS = 'fd_ca_r06'
FOUNDRY = 'fd_ca_foundry_service'
DEPOSIT = LOAN['deposit']
# The deposit as an amount for the answers (spec 03, 3.6): `{deposit}` (and `{DEPOSIT}`, the name the texts use) in an
# answer expands to the digits, the words, the noun and the abbreviation.
DEPOSIT_MONEY = economy_money('other', 'loan.adbar_lamp_loan.deposit', 'amount')
ANSWER_FIELDS = dict(deposit=DEPOSIT_MONEY, DEPOSIT=DEPOSIT_MONEY)
PICK_TEMPLATES = CONTENT.answers('stages_1_answers')
MODEL_COMMAND = 'onderzoek het modelkaartje'


class LampReading(Stage):
    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == MODEL_BAY and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) == 'modelkaartje' and not held(game.s)):
            print(CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


class LoanReturn(Stage):
    def perform(self, game, action):
        if (action == 'inleveren' and game.s['room'] == self.START
                and self.state(game.s).get('checked') and not self.state(game.s).get('complete')):
            account = game.s['foundation'].get(RECORD, {})
            if account.get('held') or not account.get('returned'):
                print(CONTENT.text('perform_print'))
                return True
        return super().perform(game, action)


STAGES = (
    Stage(
        'adbar_lamp:pick', CONTENT.text('stages_1_title'), 'A2', COUNTER,
        (Source('onderzoek het uitleenbord',
                CONTENT.text('stages_sources_1_text', DEPOSIT=DEPOSIT_MONEY)),
         Source('onderzoek de opdracht voor het oefenmodel',
                CONTENT.text('1_sources_2_text'),
                REPAIRS, CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        answer_fields.expand(PICK_TEMPLATES, **ANSWER_FIELDS),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result', DEPOSIT=DEPOSIT_MONEY),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'adbar_lamp:pick', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='uitleentoestemming voor het model', profession='handelaar',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    LampReading(
        'adbar_lamp:read', CONTENT.text('stages_2_title'), 'B1', COUNTER,
        (Source('onderzoek de leesinstructie voor het model',
                CONTENT.text('2_sources_1_text')),
         Source(MODEL_COMMAND,
                CONTENT.text('stages_sources_2_text'),
                MODEL_BAY, CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'), CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'adbar_lamp:read', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='lezing van de losse plaat', profession='geleerde',
    ),
    LoanReturn(
        'adbar_lamp:return', CONTENT.text('stages_3_title'), 'B1', FOUNDRY,
        (Source('onderzoek de retourbon voor de lamp',
                CONTENT.text('3_sources_1_text'),
                COUNTER, CONTENT.text('3_sources_1_location')),
         Source('onderzoek de regel voor vrijgave',
                CONTENT.text('3_sources_2_text'))),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'adbar_lamp:return', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='afgewerkt retourblad', profession='handelaar',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)

linked_quest.register_answer_fields(STAGES[0].KEY, PICK_TEMPLATES, ANSWER_FIELDS)


def held(save):
    return bool(save['foundation'].get(RECORD, {}).get('held'))


def loan_service(game, command):
    if command not in {'leen inspectielamp', 'leen de inspectielamp', 'geef inspectielamp terug', 'geef de inspectielamp terug'}:
        return False
    if game.s['room'] != COUNTER:
        print(CONTENT.text('loan_service_print_4'))
        return True
    foundation = game.s['foundation']
    account = foundation.get(RECORD, {})
    returning = command.startswith('geef ')
    if returning:
        if not account.get('held'):
            print(CONTENT.text('loan_service_print_5'))
            return True
        account.update(held=False, returned=True)
        purse.receive(foundation, DEPOSIT)
        game.save()
        print(CONTENT.text('loan_service_print', DEPOSIT=DEPOSIT_MONEY))
    elif held(game.s):
        print(CONTENT.text('loan_service_print_6'))
    elif not foundation.get(STAGES[0].KEY, {}).get('complete'):
        print(CONTENT.text('loan_service_print_7'))
    elif purse.purse_value(foundation) < DEPOSIT:
        print(CONTENT.text('loan_service_print_2', DEPOSIT=DEPOSIT_MONEY))
    else:
        paid = purse.pay(foundation, DEPOSIT)
        foundation.setdefault(RECORD, {})['held'] = True
        game.save()
        print(CONTENT.text('loan_service_print_3', DEPOSIT=DEPOSIT_MONEY))
        money_format.announce_change(paid)
    return True
