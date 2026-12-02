"""An original Gray Harbor case about authority, pressure and disclosure."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
TOLL = 'fd_bg_r06'
ARCHIVE = 'fd_bg_r07'
TEMPLE = 'fd_bg_temple_porch'
PIER = 'fd_bg_r09'
COMPLAINTS = 'fd_bg_r08'
COURT = 'fd_bg_r15'

PUBLIC = (CONTENT.text('public'))
PRIVATE = (CONTENT.text('private'))

STAGES = (
    Stage(
        'harbor_charge:authority', CONTENT.text('stages_1_title'), 'B1', TOLL,
        (
            Source('onderzoek het losse heffingsbriefje',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het reglement van de haven',
                   CONTENT.text('1_sources_2_text'),
                   ARCHIVE, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'harbor_charge:authority', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aantekening bij het betaalbewijs',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'harbor_charge:pressure', CONTENT.text('stages_2_title'), 'B2', TEMPLE,
        (
            Source('praat allandra over het briefje',
                   CONTENT.text('2_sources_1_text')),
            Source('praat liv over de losbeurt',
                   CONTENT.text('stages_sources_2_text'),
                   PIER, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'harbor_charge:pressure', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='verklaring over de gift',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'harbor_charge:distribution', CONTENT.text('stages_3_title'), 'B2', COMPLAINTS,
        (
            Source('praat selma over de klacht',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de brief van keene',
                   CONTENT.text('3_sources_2_text'),
                   COURT, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        PUBLIC,
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'harbor_charge:distribution', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='besluit over de heffingsklacht',
        alternatives=((CONTENT.answers('stages_3_alternatives_1_answers'), PRIVATE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (CONTENT.text('3_writing_model_1'),
             CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
)


def observe_public_result(game, command):
    room = game.s['room']
    public_board = room == TOLL and command in {
        'onderzoek het tariefbericht', 'onderzoek tariefbericht', 'bekijk het tariefbericht', 'bekijk tariefbericht',
    }
    municipal_file = room == COMPLAINTS and command == 'praat selma over het heffingsdossier'
    if not (public_board or municipal_file):
        return False
    choice = STAGES[-1].state(game.s)
    public = choice.get('complete') and STAGES[-1].outcome_text(choice) == PUBLIC
    if public_board:
        print(CONTENT.text('observe_public_result_print')
              if public else CONTENT.text('observe_public_result_print_2'))
    elif not choice.get('complete'):
        print(spoken_line(CONTENT.text('observe_public_result_print_spoken_line')))
    elif public:
        print(spoken_line(CONTENT.text('observe_public_result_print_spoken_line_2')))
    else:
        print(spoken_line(CONTENT.text('observe_public_result_print_spoken_line_3')))
    return True
