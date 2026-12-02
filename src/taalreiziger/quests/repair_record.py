"""A Neverwinter inquiry about the difference between a closed report and a repair."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

TITLE = CONTENT.title
CITY = CONTENT.text('city')

PORTER = CONTENT.text('porter')
TEAM = CONTENT.text('team')

PUBLIC_NOTICE = CONTENT.text('public_notice')


class Dispatch(Stage):
    def observe(self, game, command):
        verb, _, target = command.partition(' ')
        if (game.s['room'] == self.START and verb in {'onderzoek', 'bekijk'}
                and strip_article(target) in {'wijkbord', 'opdrachtbrief'}):
            state = self.state(game.s)
            if strip_article(target) == 'wijkbord':
                print(PUBLIC_NOTICE if state.get('complete') else
                      CONTENT.text('observe_print'))
            elif not state.get('complete'):
                print(CONTENT.text('observe_print_2'))
            else:
                print(CONTENT.text('observe_print_3_message', value=self.outcome_text(state)))
            return True
        return super().observe(game, command)


STAGES = (
    Stage(
        'repair_record:status', CONTENT.text('stages_1_title'), 'A2', 'repair_record_desk',
        (
            Source('onderzoek het dossierblad',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het controlebriefje',
                   CONTENT.text('1_sources_2_text'),
                   'repair_record_walkway', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'), economy_amount('quests', 'repair_record:status', 'reward'),
        CONTENT.text('stages_1_location'),
        outcome_fixture='statuskaart',
        profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')),
             (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
        ),
    ),
    Dispatch(
        'repair_record:dispatch', CONTENT.text('stages_2_title'), 'B1', 'repair_record_manager',
        (
            Source('praat els over de sleutel',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het werkrooster',
                   CONTENT.text('stages_sources_2_text'),
                   'repair_record_post', CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        PORTER,
        CONTENT.text('stages_2_followup'), economy_amount('quests', 'repair_record:dispatch', 'reward'),
        CONTENT.text('stages_2_location'),
        outcome_fixture='verzendkaart',
        profession='koerier',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), TEAM),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')),
             (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2'))),
        ),
    ),
)
