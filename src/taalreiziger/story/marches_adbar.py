"""What Adbar can actually do for the next travellers."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, WritingPractice, choice_code, chosen

DINING = 'fd_ca_r10'
FENN = 'fd_ca_r06'
RECEPTION = 'fd_ca_reception'
INSPECTION = 'fd_ca_inspection'
AWNING = 'marches_adbar_loading_awning'
OFFER = 'marches:adbar_offer'
HANDOFF = 'marches:adbar_handoff'

LAMP = CONTENT.text('lamp')
GUIDE = CONTENT.text('guide')
DELIVERED_LAMP = CONTENT.text('delivered_lamp')
DELIVERED_GUIDE = CONTENT.text('delivered_guide')


def offer_choice(state):
    return choice_code(state.get(OFFER, {}), OFFER, {'lamp': LAMP, 'guide': GUIDE})


def stages(source_stage, handoff_stage):
    return (
        source_stage(
            OFFER, CONTENT.text('stages_return_1'), 'B1', DINING,
            (
                Source('praat dagna over de woonhal',
                       CONTENT.text('stages_return_1_text')),
                Source('praat fenn over de wachtstrook',
                       CONTENT.text('return_1_2_text'),
                       FENN, CONTENT.text('return_1_2_location')),
            ),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            LAMP,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:adbar_offer', 'reward'), CONTENT.text('stages_return_1_6'),
            outcome_fixture='aanbod van adbar', profession='koerier',
            choice_codes=('lamp', 'guide'),
            alternatives=((CONTENT.answers('stages_return_alternatives_1_answers'), GUIDE),),
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                (CONTENT.text('return_writing_model_1'),
                 CONTENT.text('1_writing_model_2')),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        handoff_stage(
            HANDOFF, CONTENT.text('stages_return_2'), 'B1–B2', AWNING,
            (
                Source('praat roan over de aankomst',
                       CONTENT.text('return_2_1_text')),
                Source('praat brina over de grens',
                       CONTENT.text('stages_return_2_text'),
                       RECEPTION, CONTENT.text('stages_return_2_location')),
            ),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            DELIVERED_LAMP,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:adbar_handoff', 'reward'), CONTENT.text('stages_return_2_6'),
            outcome_fixture='hulp van adbar', profession='koerier',
            alternatives=((CONTENT.answers('return_2_alternatives_1_answers'), DELIVERED_GUIDE),),
            writing=WritingPractice(
                CONTENT.text('return_2_writing_prompt'),
                CONTENT.text('return_2_writing_checklist'),
                (CONTENT.text('2_writing_model_1'),
                 CONTENT.text('return_writing_model_2')),
                ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('return_writing_vocabulary_2'))),
            ),
        ),
    )


def observe(game, command):
    if game.s['room'] == INSPECTION and command == 'praat drorn over luruar':
        print(spoken_line(CONTENT.text('observe_print_spoken_line')))
    elif game.s['room'] == FENN and command == 'onderzoek de woorden van drorn':
        print(spoken_line(CONTENT.text('observe_print_spoken_line_2')))
    else:
        return False
    return True


def local_scene(room, state):
    if room != AWNING:
        return ''
    task = state.get(HANDOFF, {})
    return chosen(task, HANDOFF, DELIVERED_LAMP) if task.get('complete') else ''
