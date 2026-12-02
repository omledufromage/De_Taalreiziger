"""A local appeal crosses the political line between Sundabar and Silverymoon."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

CITY = CONTENT.text('city')
TITLE = CONTENT.title
POST = 'fd_sm_notice_desk'
STUDY = 'fd_sm_r07'
GATE = 'fd_su_gatehouse'
EXCHANGE = 'fd_su_exchange'
CIRCLE = 'fd_su_circle'
READING = 'fd_sm_r12'
BOARD = 'fd_sm_programme_board'

PUBLIC = (CONTENT.text('public'))
FORWARD = (CONTENT.text('forward'))

STAGES = (
    Stage(
        'unsealed_letter:arrival', CONTENT.text('stages_1_title'), 'B1', STUDY,
        (
            Source('praat ibe over de brief zonder zegel',
                   CONTENT.text('stages_sources_1_text'),
                   POST, CONTENT.text('stages_sources_1_location')),
            Source('onderzoek het afschrift zonder zegel',
                   CONTENT.text('1_sources_2_text')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'unsealed_letter:arrival', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='notitie over verspreiding',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2'))),
        ),
    ),
    Stage(
        'unsealed_letter:request', CONTENT.text('stages_2_title'), 'B1', GATE,
        (
            Source('praat sef over de hulpvraag',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het blad met de leenafspraak',
                   CONTENT.text('stages_sources_2_text'),
                   CIRCLE, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'unsealed_letter:request', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='aantekening bij de leenafspraak',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1_2'), CONTENT.text('writing_vocabulary_5_2_2'))),
        ),
    ),
    Stage(
        'unsealed_letter:voice', CONTENT.text('stages_3_title'), 'B2', EXCHANGE,
        (
            Source('praat runa over haar toestemming',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek het voorstel voor de kop',
                   CONTENT.text('3_sources_2_text'),
                   CIRCLE, CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'unsealed_letter:voice', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='toelating voor de aangepaste kop',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3')), (CONTENT.text('writing_vocabulary_5_1_3'), CONTENT.text('writing_vocabulary_5_2_3'))),
        ),
    ),
    Stage(
        'unsealed_letter:circulation', CONTENT.text('stages_4_title'), 'C1', READING,
        (
            Source('praat ada over de samenvatting',
                   CONTENT.text('4_sources_1_text')),
            Source('onderzoek het begeleidend blad van taern',
                   CONTENT.text('4_sources_2_text'),
                   POST, CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        PUBLIC,
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'unsealed_letter:circulation', 'reward'), CONTENT.text('stages_4_location'), outcome_fixture='besluit over de verspreiding',
        alternatives=((CONTENT.answers('stages_4_alternatives_1_answers'), FORWARD),),
        writing=WritingPractice(
            CONTENT.text('stages_4_writing_prompt'),
            CONTENT.text('stages_4_writing_checklist'),
            (CONTENT.text('4_writing_model_1'),
             CONTENT.text('4_writing_model_2')),
            ((CONTENT.text('4_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_4')), (CONTENT.text('writing_vocabulary_2_1_4'), CONTENT.text('4_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_4'), CONTENT.text('writing_vocabulary_3_2_4')),
             (CONTENT.text('writing_vocabulary_4_1_4'), CONTENT.text('writing_vocabulary_4_2_4')), (CONTENT.text('writing_vocabulary_5_1_4'), CONTENT.text('writing_vocabulary_5_2_4'))),
        ),
    ),
)


def observe_letter_circulation(game, command):
    room = game.s['room']
    board = room == BOARD and command in {
        'onderzoek de leenvraag', 'onderzoek leenvraag', 'bekijk de leenvraag', 'bekijk leenvraag',
    }
    reply = room == POST and command == 'praat ibe over de doorgestuurde brief'
    sender = room == EXCHANGE and command == 'praat runa over de verspreiding'
    if not (board or reply or sender):
        return False
    state = STAGES[-1].state(game.s)
    if sender:
        if not state.get('complete'):
            print(spoken_line(CONTENT.text('observe_letter_circulation_print_spoken_line')))
        elif STAGES[-1].outcome_text(state) == PUBLIC:
            print(spoken_line(CONTENT.text('observe_letter_circulation_print_spoken_line_2')))
        else:
            print(spoken_line(CONTENT.text('observe_letter_circulation_print_spoken_line_3')))
    elif not state.get('complete'):
        print(CONTENT.text('observe_letter_circulation_print') if board else spoken_line(CONTENT.text('observe_letter_circulation_print_spoken_line_4')))
    elif STAGES[-1].outcome_text(state) == PUBLIC:
        print(CONTENT.text('observe_letter_circulation_print_2') if board else
              CONTENT.text('observe_letter_circulation_print_3'))
    else:
        print(CONTENT.text('observe_letter_circulation_print_4') if board else
              CONTENT.text('observe_letter_circulation_print_5'))
    return True
