"""Coastal witness chapters in Wie komt er deze keer?"""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, WritingPractice, remember_alternative

WATERDEEP = 'fd_wd_ext05'
HARBOR_OFFICE = 'fd_wd_ext01'
QUAY = 'fd_wd_ext00'
LUSKAN = 'fd_ls_coast_pier'
LUSKAN_QUAY = 'fd_ls_quay'
WITNESS = 'marches:lotte'
TRACE = 'marches:luskan'
PUBLIC_QUESTION = 'praat havenwerker over de reiziger'

PORT_HANDOFF = CONTENT.text('port_handoff')
INLAND_LEAD = CONTENT.text('inland_lead')

LOTTE = Source(
    'praat lotte over de reiziger',
    CONTENT.text('lotte_text'),
)
NELE = Source(
    'praat nele over de boot van lotte',
    CONTENT.text('nele_text'),
    HARBOR_OFFICE, CONTENT.text('nele_location'),
)
PUBLIC_SOURCE = (
    CONTENT.text('public_source')
)
MARIT = Source(
    'praat marit over de groep uit sundabar',
    CONTENT.text('marit_text'),
)
JELLE = Source(
    'praat jelle over de man met de jas',
    CONTENT.text('jelle_text'),
    LUSKAN_QUAY, CONTENT.text('jelle_location'),
)


def stages(stage_class):
    return (
        stage_class(
            WITNESS, CONTENT.text('stages_return_1'), 'B1', WATERDEEP, (LOTTE, NELE),
            CONTENT.text('stages_return_1_2'),
            CONTENT.text('stages_return_1_3'),
            CONTENT.answers('stages_return_1_7_answers'),
            CONTENT.text('stages_return_1_4'),
            PORT_HANDOFF,
            CONTENT.text('stages_return_1_5'),
            economy_amount('quests', 'marches:lotte', 'reward'), CONTENT.text('stages_return_1_6'), outcome_fixture='spoor van de boot', profession='koerier',
            writing=WritingPractice(
                CONTENT.text('return_1_writing_prompt'),
                CONTENT.text('return_1_writing_checklist'),
                CONTENT.text('return_1_writing_model'),
                ((CONTENT.text('return_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
            ),
        ),
        stage_class(
            TRACE, CONTENT.text('stages_return_2'), 'B1', LUSKAN, (MARIT, JELLE),
            CONTENT.text('stages_return_2_2'),
            CONTENT.text('stages_return_2_3'),
            CONTENT.answers('stages_return_2_1_answers'),
            CONTENT.text('stages_return_2_4'),
            INLAND_LEAD,
            CONTENT.text('stages_return_2_5'),
            economy_amount('quests', 'marches:luskan', 'reward'), CONTENT.text('stages_return_2_6'), outcome_fixture='spoor naar mirabar', profession='koerier',
            writing=WritingPractice(
                CONTENT.text('return_2_writing_prompt'),
                CONTENT.text('return_2_writing_checklist'),
                CONTENT.text('return_2_writing_model'),
                ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('return_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
            ),
        ),
    )


def public_tip(game, command, public):
    if command != PUBLIC_QUESTION or game.s['room'] != QUAY:
        return False
    if not public or WITNESS not in game.s['acceptedQuests']:
        print(CONTENT.text('public_tip_print'))
    else:
        task = game.s['foundation'].get(WITNESS, {})
        if LOTTE.command in task.get('sources', ()) and LOTTE.command not in task.get('alternative_sources', {}):
            print(CONTENT.text('public_tip_print_2'))
        else:
            print(PUBLIC_SOURCE)
            remember_alternative(game, WITNESS, LOTTE.command, 'havenwerker', PUBLIC_SOURCE)
    return True
