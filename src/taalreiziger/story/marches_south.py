"""A household on the Chionthar, and a small promise it can afford."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from dataclasses import replace

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, choice_code

CITY = CONTENT.text('city')
TITLE = CONTENT.title
COURT = 'fd_bg_r15'
HOME = 'marches_baldurs_gate_family_room'
PIER = 'fd_bg_r09'
INN = 'fd_df_inn'
MARKET = 'fd_df_market'
OFFER = 'marches_south:room'
SUPPORT = 'marches_south:help'

OVERNIGHT = CONTENT.text('overnight')
DAYTABLE = CONTENT.text('daytable')
LINEN = CONTENT.text('linen')
SOUP = CONTENT.text('soup')


class HouseholdHandoff(Stage):
    def perform(self, game, action):
        if not action.startswith('antwoord '):
            return super().perform(game, action)
        offer = game.s['foundation'].get(OFFER, {})
        if choice_code(offer, OFFER, {'night': OVERNIGHT, 'table': DAYTABLE}) == 'table':
            return Stage.perform(replace(self, answers=()), game, action)
        return Stage.perform(replace(self, alternatives=()), game, action)


STAGES = (
    Stage(
        OFFER, CONTENT.text('stages_1_title'), 'A2–B1', COURT,
        (
            Source('praat tess over de kamer',
                   CONTENT.text('stages_sources_1_text')),
            Source('praat juna over wat ze nodig heeft',
                   CONTENT.text('1_sources_2_text'),
                   HOME, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        OVERNIGHT,
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'marches_south:room', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='plaats bij tess', profession='koerier',
        choice_codes=('night', 'table'),
        alternatives=((CONTENT.answers('stages_alternatives_1_answers'), DAYTABLE),),
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            (CONTENT.text('stages_writing_model_1'),
             CONTENT.text('1_writing_model_2')),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
        ),
    ),
    HouseholdHandoff(
        SUPPORT, CONTENT.text('stages_2_title'), 'B1', INN,
        (
            Source('praat mette over tess',
                   CONTENT.text('2_sources_1_text')),
            Source('praat timo over het brood',
                   CONTENT.text('stages_sources_2_text'),
                   MARKET, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        LINEN,
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'marches_south:help', 'reward'), CONTENT.text('stages_2_location'),
        outcome_fixture='bijdrage voor tess', profession='koerier',
        choice_codes=('night', 'table'),
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), SOUP),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2'))),
        ),
    ),
)


def reception(state):
    task = state.get(SUPPORT, {})
    if task.get('complete'):
        return 'tafel' if choice_code(task, SUPPORT, {'night': LINEN, 'table': SOUP}) == 'table' else 'nacht'
    return None


def local_scene(room, state):
    support = reception(state)
    if room == HOME and support == 'nacht':
        return CONTENT.text('local_scene_return')
    if room == HOME and support == 'tafel':
        return CONTENT.text('local_scene_return_2')
    return ''
