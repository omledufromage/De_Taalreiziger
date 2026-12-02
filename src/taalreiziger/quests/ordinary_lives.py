"""Local stories with no dependence on the Silver Marches campaign."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from dataclasses import dataclass
from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen

ROW_HOUSES = 'fd_wd_civic_entry'
BENCH = 'ordinary_waterdeep_shared_bench'
GARDEN = 'everyday_nw_garden'
SHED = 'ordinary_neverwinter_garden_shed'

CONTACT = 'ordinary:contact'
INVITATION = 'ordinary:invitation'
PAW = 'ordinary:paw'
DOG_HOME = 'ordinary:dog_home'
AT_BENCH = CONTENT.text('at_bench')
AT_DOOR = CONTENT.text('at_door')
FOUND = CONTENT.text('found')
REUNITED = CONTENT.text('reunited')


@dataclass(frozen=True)
class Story:
    CITY: str
    TITLE: str
    STAGES: tuple[Stage, ...]


FRIENDS = Story(CONTENT.text('friends'), CONTENT.text('friends_2'), (
    Stage(
        CONTACT, CONTENT.text('friends_1_title'), 'A2–B1', BENCH,
        (
            Source('praat sanne over nadia',
                   CONTENT.text('friends_sources_1_text')),
            Source('praat nadia over het zitten',
                   CONTENT.text('1_sources_2_text'),
                   ROW_HOUSES, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('friends_1_goal'),
        CONTENT.text('friends_1_prompt'),
        CONTENT.answers('friends_1_answers'),
        CONTENT.feedback('friends_1_feedback'),
        CONTENT.feedback('friends_1_result'),
        CONTENT.text('friends_1_followup'),
        economy_amount('quests', 'ordinary:contact', 'reward'), CONTENT.text('friends_1_location'), outcome_fixture='afspraak met sanne', profession='koerier',
        vocabulary=((CONTENT.text('friends_vocabulary_1'), CONTENT.text('friends_vocabulary_1_2')), (CONTENT.text('friends_vocabulary_2_1'), CONTENT.text('friends_1_vocabulary_2')), (CONTENT.text('friends_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
    ),
    Stage(
        INVITATION, CONTENT.text('friends_2_title'), 'B1', BENCH,
        (
            Source('praat nadia over een kort bezoek',
                   CONTENT.text('2_sources_1_text'),
                   ROW_HOUSES, CONTENT.text('2_sources_1_location')),
            Source('praat sanne over de uitnodiging',
                   CONTENT.text('friends_sources_2_text')),
        ),
        CONTENT.text('friends_2_goal'),
        CONTENT.text('friends_2_prompt'),
        CONTENT.answers('friends_2_answers'),
        CONTENT.feedback('friends_2_feedback'),
        AT_BENCH,
        CONTENT.text('friends_2_followup'),
        economy_amount('quests', 'ordinary:invitation', 'reward'), CONTENT.text('friends_2_location'), outcome_fixture='uitkomst van de uitnodiging', profession='koerier',
        alternatives=((CONTENT.answers('friends_2_alternatives_1_answers'), AT_DOOR),),
        writing=WritingPractice(
            CONTENT.text('friends_2_writing_prompt'),
            CONTENT.text('friends_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('friends_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('friends_writing_vocabulary_2'))),
        ),
    ),
))

LOST_DOG = Story(CONTENT.text('lost_dog'), CONTENT.text('lost_dog_2'), (
    Stage(
        PAW, CONTENT.text('lost_dog_1_title'), 'A1–A2', GARDEN,
        (
            Source('praat naima over haar hond',
                   CONTENT.text('lost_dog_sources_1_text'),
                   english=CONTENT.text('lost_dog_sources_1_english')),
            Source('onderzoek de hond bij het tuinhok',
                   CONTENT.text('1_sources_2_text_2'),
                   SHED, CONTENT.text('1_sources_2_location_2'),
                   CONTENT.text('1_sources_2_english')),
        ),
        CONTENT.text('lost_dog_1_goal'),
        CONTENT.text('lost_dog_1_prompt'),
        CONTENT.answers('lost_dog_1_answers'),
        CONTENT.feedback('lost_dog_1_feedback'),
        FOUND,
        CONTENT.text('lost_dog_1_followup'),
        economy_amount('quests', 'ordinary:paw', 'reward'), CONTENT.text('lost_dog_1_location'), outcome_fixture='spoor van de kleine hond', profession='koerier',
        vocabulary=((CONTENT.text('lost_dog_vocabulary_1'), CONTENT.text('lost_dog_vocabulary_1_2')), (CONTENT.text('lost_dog_vocabulary_2_1'), CONTENT.text('lost_dog_1_vocabulary_2')), (CONTENT.text('lost_dog_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2_2'))),
    ),
    Stage(
        DOG_HOME, CONTENT.text('lost_dog_2_title'), 'A2', SHED,
        (
            Source('praat naima over de halsband',
                   CONTENT.text('2_sources_1_text_2'),
                   GARDEN, CONTENT.text('2_sources_1_location_2'),
                   CONTENT.text('2_sources_1_english')),
            Source('onderzoek de plek bij de hond',
                   CONTENT.text('lost_dog_sources_2_text'),
                   english=CONTENT.text('lost_dog_sources_2_english')),
        ),
        CONTENT.text('lost_dog_2_goal'),
        CONTENT.text('lost_dog_2_prompt'),
        CONTENT.answers('lost_dog_2_answers'),
        CONTENT.feedback('lost_dog_2_feedback'),
        REUNITED,
        CONTENT.text('lost_dog_2_followup'),
        economy_amount('quests', 'ordinary:dog_home', 'reward'), CONTENT.text('lost_dog_2_location'), outcome_fixture='terugkeer van de hond', profession='koerier',
        writing=WritingPractice(
            CONTENT.text('lost_dog_2_writing_prompt'),
            CONTENT.text('lost_dog_2_writing_checklist'),
            CONTENT.text('lost_dog_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1_2'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('lost_dog_writing_vocabulary_2'))),
        ),
    ),
))
ARCS = (FRIENDS, LOST_DOG)
STAGES = tuple(stage for story in ARCS for stage in story.STAGES)


def local_scene(room, state):
    if room in {BENCH, ROW_HOUSES} and state.get(INVITATION, {}).get('complete'):
        choice = chosen(state[INVITATION], INVITATION)
        if (room, choice) in {(BENCH, AT_BENCH), (ROW_HOUSES, AT_DOOR)}:
            return choice
    if state.get(DOG_HOME, {}).get('complete'):
        if room == GARDEN:
            return CONTENT.text('local_scene_return')
        if room == SHED:
            return CONTENT.text('local_scene_return_2')
    return ''

def observe(game, command):
    verb, _, target = command.partition(' ')
    if (game.s['room'] == SHED and verb in {'onderzoek', 'bekijk'}
            and strip_article(target) in {'hond bij het tuinhok', 'plek bij de hond'}
            and game.s['foundation'].get(DOG_HOME, {}).get('complete')):
        print(CONTENT.text('observe_print'))
        return True
    return False
