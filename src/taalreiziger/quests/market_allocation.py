"""Reconcile a dock receipt and record a market distribution plan."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')
DOCK = 'wd_paper_dock'
INSPECTION = 'wd_paper_inspection'
MARKET = 'wd_paper_market'
BOARD = 'wd_paper_board'
COURTYARD = 'fd_wd_civic_court'
SCHOOL = CONTENT.text('school')
SPLIT = CONTENT.text('split')


class Allocation(Stage):
    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        notice = {BOARD: 'afhaalbord', COURTYARD: 'marktbericht'}.get(game.s['room'])
        if notice and verb in {'onderzoek', 'bekijk'} and strip_article(target) == notice:
            state = self.state(game.s)
            print(self.outcome_text(state) if state.get('complete') else CONTENT.text('observe_print'))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'market_allocation:receipt', CONTENT.text('stages_1_title'), 'A2', DOCK,
        (
            Source('onderzoek de ontvangstbon',
                   CONTENT.text('stages_sources_1_text'),
                   'fd_wd_ext01', CONTENT.text('stages_sources_1_location')),
            Source('onderzoek de controlekaart',
                   CONTENT.text('1_sources_2_text'),
                   INSPECTION, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'market_allocation:receipt', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='partijnotitie', profession='handelaar',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    Allocation(
        'market_allocation:plan', CONTENT.text('stages_2_title'), 'B1', MARKET,
        (
            Source('praat roza over voorrang',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de afhaallijst',
                   CONTENT.text('stages_sources_2_text'),
                   BOARD, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        SCHOOL,
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'market_allocation:plan', 'reward'), CONTENT.text('stages_2_location'),
        outcome_fixture='verdeelkaart', profession='handelaar',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), SPLIT),),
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
)
