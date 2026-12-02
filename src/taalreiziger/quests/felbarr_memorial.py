"""The contested wording of an original memorial in Citadel Felbarr."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.adbar_chain import INSPECTION as ADBAR_INSPECTION
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title

READING = 'fd_sm_r12'
COMPARE = 'routebook_sm_compare'
AUV_GATE = 'fd_av_stop'
AUV_WITNESS = 'fd_av_beekbank'
SUND_TRADE = 'fd_su_exchange'
SUND_DESK = 'fd_su_gatehouse'
FEL_ARCHIVE = 'fd_fe_archive'
FEL_FAMILIES = 'fd_fe_families'
FEL_COURT = 'fd_fe_court'
FEL_AUDIENCE = 'fd_fe_audience'
FEL_MEMORIAL = 'fd_fe_monument'

JOINT_INSCRIPTION = (CONTENT.text('joint_inscription'))
ATTRIBUTED_INSCRIPTION = (CONTENT.text('attributed_inscription'))
JOINT = (CONTENT.text('joint'))
ATTRIBUTED = (CONTENT.text('attributed'))

STAGES = (
    Stage(
        'felbarr_memory:copy', CONTENT.text('stages_1_title'), 'B1', READING,
        (
            Source('praat ada over de gedenktekst',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het oude afschrift',
                   CONTENT.text('1_sources_2_text'),
                   COMPARE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'felbarr_memory:copy', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='notitie bij het voorstel',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'felbarr_memory:waybill', CONTENT.text('stages_2_title'), 'B1', AUV_WITNESS,
        (
            Source('praat meren over de terugtocht',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het reisblad',
                   CONTENT.text('stages_sources_2_text'),
                   AUV_GATE, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'felbarr_memory:waybill', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='toelichting bij het reisblad',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'felbarr_memory:shelter', CONTENT.text('stages_3_title'), 'B2', SUND_TRADE,
        (
            Source('praat runa over de namen',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de opvanglijst',
                   CONTENT.text('3_sources_2_text'),
                   SUND_DESK, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'felbarr_memory:shelter', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='samenvatting van de opvanglijst',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
    Stage(
        'felbarr_memory:compare', CONTENT.text('stages_4_title'), 'B2', FEL_ARCHIVE,
        (
            Source('onderzoek het verslag van de poort',
                   CONTENT.text('4_sources_1_text')),
            Source('praat bera over het woord allen',
                   CONTENT.text('4_sources_2_text'),
                   FEL_FAMILIES, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'felbarr_memory:compare', 'reward'), CONTENT.text('stages_4_location'), outcome_fixture='dossier over de poort',
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            CONTENT.text('stages_4_writing_model'),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4')),
             (CONTENT.text('writing_vocabulary_4_1_4'), CONTENT.text('writing_vocabulary_4_2_4')), (CONTENT.text('writing_vocabulary_5_1_4'), CONTENT.text('writing_vocabulary_5_2_4'))),
        ),
    ),
    Stage(
        'felbarr_memory:inscription', CONTENT.text('stages_5_title'), 'C1', FEL_COURT,
        (
            Source('onderzoek de beschikking van morinn',
                   CONTENT.text('5_sources_1_text')),
            Source('praat tithmel over de gedenksteen',
                   CONTENT.text('5_sources_2_text'),
                   FEL_AUDIENCE, CONTENT.text('5_sources_2_location')),
        ),
        CONTENT.text('stages_5_goal'),
        CONTENT.text('stages_5_prompt'),
        CONTENT.answers('stages_5_answers'),
        CONTENT.feedback('stages_5_feedback'),
        JOINT,
        CONTENT.text('stages_5_followup'),
        economy_amount('quests', 'felbarr_memory:inscription', 'reward'), CONTENT.text('stages_5_location'), outcome_fixture='besluit over de gedenktekst',
        alternatives=((CONTENT.answers('stages_5_alternatives_1_answers'), ATTRIBUTED),),
        writing=WritingPractice(
            CONTENT.text('stages_5_writing_prompt'),
            CONTENT.text('stages_5_writing_checklist'),
            (JOINT_INSCRIPTION, ATTRIBUTED_INSCRIPTION),
            ((CONTENT.text('5_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_5')), (CONTENT.text('writing_vocabulary_2_1_5'), CONTENT.text('5_writing_vocabulary_2')),
             (CONTENT.text('writing_vocabulary_3_1_5'), CONTENT.text('writing_vocabulary_3_2_5')), (CONTENT.text('writing_vocabulary_4_1_5'), CONTENT.text('writing_vocabulary_4_2_5')), (CONTENT.text('writing_vocabulary_5_1_5'), CONTENT.text('writing_vocabulary_5_2_5'))),
        ),
    ),
)


def observe_memorial(game, command):
    room = game.s['room']
    if room == FEL_ARCHIVE and command in {
        'onderzoek het eerdere voorstel', 'onderzoek eerdere voorstel',
        'bekijk het eerdere voorstel', 'bekijk eerdere voorstel',
    }:
        print(CONTENT.text('observe_memorial_print'))
        return True
    if room == FEL_FAMILIES and command == 'praat bera over drorn':
        print(spoken_line(CONTENT.text('observe_memorial_print_spoken_line')))
        return True
    if room == ADBAR_INSPECTION and command == 'praat drorn over de gedenksteen':
        outcome = STAGES[-1].state(game.s)
        print(spoken_line(CONTENT.text('observe_memorial_print_spoken_line_2')))
        if outcome.get('complete'):
            if STAGES[-1].outcome_text(outcome) == JOINT:
                print(spoken_line(CONTENT.text('observe_memorial_print_spoken_line_3')))
            else:
                print(spoken_line(CONTENT.text('observe_memorial_print_spoken_line_4')))
        return True
    monument = room == FEL_MEMORIAL and command in {
        'onderzoek de gedenksteen', 'onderzoek gedenksteen', 'bekijk de gedenksteen', 'bekijk gedenksteen',
    }
    reply = room == FEL_FAMILIES and command == 'praat bera over de afgewerkte tekst'
    if not (monument or reply):
        return False
    outcome = STAGES[-1].state(game.s)
    if not outcome.get('complete'):
        print(CONTENT.text('observe_memorial_print_2') if monument else
              CONTENT.text('observe_memorial_print_3'))
    elif STAGES[-1].outcome_text(outcome) == JOINT:
        print(JOINT_INSCRIPTION if monument else
              CONTENT.text('observe_memorial_print_4'))
    else:
        print(ATTRIBUTED_INSCRIPTION if monument else
              CONTENT.text('observe_memorial_print_5'))
    return True
