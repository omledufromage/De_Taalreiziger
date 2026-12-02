"""Mirabar's absent colleague and Everlund's first observed promise."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import RequiredAction, Source, WritingPractice, chosen

WORKBENCH = 'fd_mi_r14'
SHED = 'marches_mirabar_repair_shed'
LODGE = 'walk_rauvin_lodge'
FORK = 'walk_rauvin_access_fork'
BENCH = 'walk_rauvin_ramp_bench'
REFUGE = 'marches_rauvin_refuge'

WORKSHOP = 'marches:workshop'
ROLL_CART = CONTENT.text('roll_cart')
CROSSING = 'marches:crossing'
REFUGE_HANDOFF = 'marches:refuge'

TAREK_LEAD = CONTENT.text('tarek_lead')
SAFE_ROUTE = CONTENT.text('safe_route')
FAMILY_WARM = CONTENT.text('family_warm')
FAMILY_TOGETHER = CONTENT.text('family_together')


def stages(stage_class):
    return (
        stage_class(
            WORKSHOP, CONTENT.text('stages_return_1'), 'B1', WORKBENCH,
            (
                Source('praat neleke over tarek',
                       CONTENT.text('stages_return_1_text')),
                Source('praat tarek over het werk',
                       CONTENT.text('return_1_2_text'),
                       SHED, CONTENT.text('return_1_2_location')),
            ),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            TAREK_LEAD,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:workshop', 'reward'), CONTENT.text('stages_return_1_6'), outcome_fixture='afspraak met tarek', profession='koerier',
            required_action=RequiredAction(
                'cart_set', ROLL_CART, SHED, CONTENT.text('return_1_required_action_location'),
                CONTENT.text('return_1_required_action_before'),
                CONTENT.text('return_1_required_action_done'),
                CONTENT.text('return_1_required_action_repeated'),
            ),
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                CONTENT.text('return_1_writing_model'),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        stage_class(
            CROSSING, CONTENT.text('stages_return_2'), 'A2–B1', LODGE,
            (
                Source('praat hedda over oma',
                       CONTENT.text('return_2_1_text')),
                Source('onderzoek het pad vanaf de rustbank',
                       CONTENT.text('stages_return_2_text'),
                       BENCH, CONTENT.text('stages_return_2_location')),
            ),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            SAFE_ROUTE,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:crossing', 'reward'), CONTENT.text('stages_return_2_6'), outcome_fixture='route voor de familie', profession='koerier',
            vocabulary=((CONTENT.text('return_2_vocabulary_1'), CONTENT.text('return_vocabulary_1_2')), (CONTENT.text('return_vocabulary_2_1'), CONTENT.text('stages_return_vocabulary_2')), (CONTENT.text('2_vocabulary_3_1'), CONTENT.text('return_vocabulary_3_2'))),
        ),
        stage_class(
            REFUGE_HANDOFF, CONTENT.text('stages_return_3'), 'B1', REFUGE,
            (
                Source('praat nemi over de aankomst',
                       CONTENT.text('return_3_1_text')),
                Source('onderzoek de familietafel',
                       CONTENT.text('return_3_2_text')),
            ),
            CONTENT.text('stages_return_3_2'),
            CONTENT.text('stages_return_3_3'),
            CONTENT.answers('stages_return_3_1_answers'),
            CONTENT.text('stages_return_3_4'),
            FAMILY_WARM,
            CONTENT.text('stages_return_3_5'),
            economy_amount('quests', 'marches:refuge', 'reward'), CONTENT.text('stages_return_3_6'), outcome_fixture='plek voor de familie', profession='koerier',
            alternatives=((CONTENT.answers('return_3_alternatives_1_answers'), FAMILY_TOGETHER),),
            writing=WritingPractice(
                CONTENT.text('return_3_writing_prompt'),
                CONTENT.text('return_3_writing_checklist'),
                (CONTENT.text('3_writing_model_1'),
                 CONTENT.text('3_writing_model_2')),
                ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('3_writing_vocabulary_2'))),
            ),
        ),
    )


def local_scene(room, state):
    if room == SHED and state.get(WORKSHOP, {}).get('complete'):
        return CONTENT.text('local_scene_return')
    if room == WORKBENCH and state.get(WORKSHOP, {}).get('cart_set') and not state[WORKSHOP].get('complete'):
        return CONTENT.text('local_scene_return_2')
    if room == SHED and state.get(WORKSHOP, {}).get('checked') and not state[WORKSHOP].get('cart_set'):
        return CONTENT.text('local_scene_return_3') + ROLL_CART + '.'
    if room == REFUGE and state.get(REFUGE_HANDOFF, {}).get('complete'):
        return chosen(state[REFUGE_HANDOFF], REFUGE_HANDOFF, FAMILY_WARM)
    return ''
