"""Two honest memories of Sundabar and an original family landmark."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, WritingPractice, chosen

BANK = 'fd_sm_r09'
WATCH = 'fd_sm_r11'
AUVANDELL = 'fd_av_beekbank'
SUNDABAR = 'fd_su_exchange'
HEARTH = 'marches_sundabar_hearth'

RELIEF = 'marches:silverymoon'
HEARTH_TRACE = 'marches:sundabar'
AUVANDELL_COMMAND = 'praat meren over sundabar'

RELIEF_RESULT = CONTENT.text('relief_result')
SUNDABAR_PRIVATE = CONTENT.text('sundabar_private')
SUNDABAR_SHARED = CONTENT.text('sundabar_shared')


def stages(stage_class):
    return (
        stage_class(
            RELIEF, CONTENT.text('stages_return_1'), 'B1', BANK,
            (
                Source('praat ana over de rit',
                       CONTENT.text('stages_return_1_text')),
                Source('praat ilse over het sein',
                       CONTENT.text('return_1_2_text'),
                       WATCH, CONTENT.text('return_1_2_location')),
            ),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            RELIEF_RESULT,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:silverymoon', 'reward'), CONTENT.text('stages_return_1_6'),
            outcome_fixture='spoor van de hulp', profession='koerier',
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                CONTENT.text('return_1_writing_model'),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
            ),
        ),
        stage_class(
            HEARTH_TRACE, CONTENT.text('stages_return_2'), 'B1–B2', SUNDABAR,
            (
                Source('praat runa over het wachten',
                       CONTENT.text('return_2_1_text')),
                Source('praat eske over de oven',
                       CONTENT.text('stages_return_2_text'),
                       HEARTH, CONTENT.text('stages_return_2_location')),
            ),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            SUNDABAR_PRIVATE,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:sundabar', 'reward'), CONTENT.text('stages_return_2_6'),
            outcome_fixture='plek voor de volgende groep', profession='koerier',
            alternatives=((CONTENT.answers('return_2_alternatives_1_answers'), SUNDABAR_SHARED),),
            writing=WritingPractice(
                CONTENT.text('return_2_writing_prompt'),
                CONTENT.text('return_2_writing_checklist'),
                CONTENT.text('return_2_writing_model'),
                ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('return_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
            ),
        ),
    )


def observe(game, command):
    if game.s['room'] != AUVANDELL or command != AUVANDELL_COMMAND:
        return False
    print(spoken_line(CONTENT.text('observe_print_spoken_line')))
    return True


def local_scene(room, state):
    task = state.get(HEARTH_TRACE, {})
    if not task.get('complete'):
        return ''
    if room == HEARTH and chosen(task, HEARTH_TRACE) == SUNDABAR_SHARED:
        return CONTENT.text('local_scene_return')
    if room == 'fd_su_gatehouse' and chosen(task, HEARTH_TRACE) == SUNDABAR_PRIVATE:
        return CONTENT.text('local_scene_return_2')
    return ''
