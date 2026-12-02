"""An original Luskan cargo agreement shaped by two High Captains' roles."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
FREIGHT = 'fd_ls_guild'
MARKET = 'fd_ls_market'
QUAY = 'fd_ls_quay'
MANIFEST = 'fd_ls_manifest'

STAGES = (
    Stage(
        'high_captain_commitment:cargo', CONTENT.text('stages_1_title'), 'B1', FREIGHT,
        (
            Source('onderzoek het aanbod van baram',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de vrachtlabels van elin',
                   CONTENT.text('1_sources_2_text'),
                   MARKET, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'high_captain_commitment:cargo', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aantekening bij het aanbod',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'high_captain_commitment:berth', CONTENT.text('stages_2_title'), 'B2', QUAY,
        (
            Source('praat jelle over de ligplaats',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het antwoord van kurth',
                   CONTENT.text('stages_sources_2_text'),
                   MANIFEST, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'high_captain_commitment:berth', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='notitie over de ligplaats',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'high_captain_commitment:acceptance', CONTENT.text('stages_3_title'), 'B2', FREIGHT,
        (
            Source('praat arno over het antwoord',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de instructie voor de afzender',
                   CONTENT.text('3_sources_2_text'),
                   MANIFEST, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'high_captain_commitment:acceptance', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='instructie voor de visploeg',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
)


def observe_freight_commitment(game, command):
    room = game.s['room']
    record = room == MANIFEST and command in {
        'onderzoek het vrachtbericht', 'onderzoek vrachtbericht', 'bekijk het vrachtbericht', 'bekijk vrachtbericht',
    }
    reply = room == QUAY and command == 'praat jelle over het vertrek'
    if not (record or reply):
        return False
    submitted = STAGES[-1].state(game.s).get('complete')
    if submitted:
        print(CONTENT.text('observe_freight_commitment_print')
              if record else CONTENT.text('observe_freight_commitment_print_2'))
    else:
        print(CONTENT.text('observe_freight_commitment_print_3') if record else
              CONTENT.text('observe_freight_commitment_print_4'))
    return True
