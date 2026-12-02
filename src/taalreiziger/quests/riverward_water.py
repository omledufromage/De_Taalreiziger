"""Municipal water collection in Neverwinter's original river ward."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import ConditionalUpdate, Source, Stage, WritingPractice, chosen
from taalreiziger.engine.world_clock import clean_clock

CITY = CONTENT.text('city')
TITLE = CONTENT.title
GARDEN = 'fd_nw_ext06'
WATER_POINT = 'fd_nw_water_point'
WORK_TERRACE = 'fd_nw_works_terrace'
RESIDENTS_DESK = 'fd_nw_residents_desk'

MORNING = CONTENT.text('morning')
AFTERNOON = CONTENT.text('afternoon')
EARLY_NOTICE = CONTENT.text('early_notice')
LATE_NOTICE = CONTENT.text('late_notice')
EARLY_ANSWERS = CONTENT.answers('early_answers')
LATE_ANSWERS = CONTENT.answers('late_answers')
WINDOWS = {
    EARLY_NOTICE: (8 * 60, 10 * 60),
    LATE_NOTICE: (16 * 60, 18 * 60),
}


class PublishHours(ConditionalUpdate):
    predecessor = 'riverwater:schedule'
    default_choice = MORNING
    update_fixture = 'conceptbericht voor de bewoners'
    updates = {
        MORNING: (CONTENT.text('updates_1'), EARLY_ANSWERS),
        AFTERNOON: (CONTENT.text('updates_1_2'), LATE_ANSWERS),
    }
    wrong_branch_feedback = CONTENT.feedback('wrong_branch_feedback')


STAGES = (
    Stage(
        'riverwater:address', CONTENT.text('stages_1_title'), 'A2', GARDEN,
        (Source('onderzoek het briefje aan het tuinhek',
                CONTENT.text('stages_sources_1_text')),
         Source('praat jo over het tijdelijke waterpunt',
                CONTENT.text('1_sources_2_text'),
                WATER_POINT, CONTENT.text('1_sources_2_location'))),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'riverwater:address', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='wegwijzer voor de achterstraat', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2'))),
        ),
    ),
    Stage(
        'riverwater:schedule', CONTENT.text('stages_2_title'), 'B1', WORK_TERRACE,
        (Source('onderzoek het rooster van de waterploeg', CONTENT.text('2_sources_1_text')),
         Source('onderzoek de vragen van de buren', CONTENT.text('stages_sources_2_text'),
                WATER_POINT, CONTENT.text('stages_sources_2_location'))),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        MORNING, CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'riverwater:schedule', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='bevestigd waterrooster', profession='handelaar',
        alternatives=((CONTENT.answers('stages_2_alternatives_1_answers'), AFTERNOON),),
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('stages_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
    PublishHours(
        'riverwater:publish', CONTENT.text('stages_3_title'), 'B2', RESIDENTS_DESK,
        (Source('onderzoek het conceptbericht voor de bewoners',
                CONTENT.text('3_sources_1_text')),
         Source('praat jo over het bord aan de tuin',
                CONTENT.text('3_sources_2_text'),
                WATER_POINT, CONTENT.text('3_sources_2_location'))),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        EARLY_ANSWERS,
        CONTENT.feedback('stages_3_feedback'),
        EARLY_NOTICE, CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'riverwater:publish', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='goedgekeurd waterbericht', profession='geleerde',
        alternatives=((LATE_ANSWERS, LATE_NOTICE),),
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            (EARLY_NOTICE, LATE_NOTICE),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2'))),
        ),
    ),
)


def water_service(game, command):
    if game.s['room'] != WATER_POINT:
        return False
    verb, _, object_name = command.partition(' ')
    notice = verb in {'onderzoek', 'bekijk'} and strip_article(object_name) == 'openingstijden van het waterpunt'
    filling = command in {'vul fles', 'vul de fles', 'vul water'}
    if not (notice or filling):
        return False
    state = game.s['foundation'].get(STAGES[-1].KEY, {})
    plan = chosen(state, STAGES[-1].KEY) if state.get('complete') else None
    if plan not in WINDOWS:
        print(CONTENT.text('water_service_print_2'))
        return True
    print(plan)
    if notice:
        return True
    start, end = WINDOWS[plan]
    now = clean_clock(game.s['worldClock'])['minute']
    if not start <= now < end:
        print(CONTENT.text('water_service_print_3'))
        return True
    if game.s['wilderness']['water']:
        print(CONTENT.text('water_service_print_4'))
        return True
    game.s['wilderness']['water'] = 1
    game.save()
    print(CONTENT.text('water_service_print'))
    return True
