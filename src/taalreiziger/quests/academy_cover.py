"""Contemporary Belgian Dutch practice for changing a lesson schedule."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice, chosen

CITY = CONTENT.text('city')
TITLE = CONTENT.title
DESK = 'be_academy_cover_desk'
PLANNING = 'be_academy_cover_planning'
SCHOOL = 'fd_wd_school_desk'
NOTICE = 'fd_wd_school_notice'

FULL = CONTENT.text('full')
SPLIT = CONTENT.text('split')
FULL_NOTICE = CONTENT.text('full_notice')
SPLIT_NOTICE = CONTENT.text('split_notice')
FULL_ANSWERS = CONTENT.answers('full_answers')
SPLIT_ANSWERS = CONTENT.answers('split_answers')


class PublishCover(ConditionalUpdate):
    predecessor = 'academy_cover:plan'
    default_choice = FULL
    update_fixture = 'concept voor de lesmededeling'
    updates = {
        FULL: (CONTENT.text('updates_1'), FULL_ANSWERS),
        SPLIT: (CONTENT.text('updates_1_2'), SPLIT_ANSWERS),
    }
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')


STAGES = (
    Stage(
        'academy_cover:request', CONTENT.text('stages_1_title'), 'A2', DESK,
        (Source('onderzoek het bestaande lesrooster',
                CONTENT.text('stages_sources_1_text')),
         Source('onderzoek het afwezigheidsbericht voor de academie',
                CONTENT.text('1_sources_2_text'),
                SCHOOL, CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'academy_cover:request', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='aanvraag voor woensdag', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
        ),
    ),
    Stage(
        'academy_cover:plan', CONTENT.text('stages_2_title'), 'B1', PLANNING,
        (Source('onderzoek de reacties van de vervangers',
                CONTENT.text('2_sources_1_text')),
         Source('onderzoek de afspraken voor de vervanging',
                CONTENT.text('stages_sources_2_text'),
                DESK, CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        FULL, CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'academy_cover:plan', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='bevestigde lesvervanging', profession='handelaar',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), SPLIT),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    PublishCover(
        'academy_cover:publish', CONTENT.text('stages_3_title'), 'B2', NOTICE,
        (Source('onderzoek het concept voor de lesmededeling',
                CONTENT.text('3_sources_1_text')),
         Source('onderzoek de regel voor het bericht aan leerlingen',
                CONTENT.text('3_sources_2_text'),
                PLANNING, CONTENT.text('3_sources_2_location'))),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        FULL_ANSWERS,
        CONTENT.feedback('stages_3_feedback'),
        FULL_NOTICE,
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'academy_cover:publish', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='gepubliceerde lesmededeling', profession='geleerde',
        alternatives=((SPLIT_ANSWERS, SPLIT_NOTICE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (FULL_NOTICE + CONTENT.text('3_writing_model_1'), SPLIT_NOTICE + CONTENT.text('3_writing_model_2')),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)


def observe_notice(game, command):
    verb, _, subject = command.partition(' ')
    if (game.s['room'] not in {DESK, NOTICE} or verb not in {'onderzoek', 'bekijk'}
            or strip_article(subject) != 'aangepast lesrooster'):
        return False
    state = game.s['foundation'].get(STAGES[-1].KEY, {})
    if state.get('complete'):
        print(chosen(state, STAGES[-1].KEY, FULL_NOTICE))
    else:
        print(CONTENT.text('observe_notice_print'))
    return True
