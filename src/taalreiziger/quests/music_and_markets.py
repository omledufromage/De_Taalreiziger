"""Performing, sharing food and welcoming people in three independent stories."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen
from taalreiziger.quests.ordinary_lives import Story

RETURN = 'fd_sm_music_return'
HALL = 'fd_sm_music_rehearsal'
CLOAKS = 'fd_sm_music_coats'
LUSKAN = 'fd_ls_market'
LUSKAN_QUAY = 'fd_ls_quay'
LEILON = 'fd_ll_inn'
LEILON_MARKET = 'fd_ll_market'
REHEARSE = 'local_lives:rehearse'
PERFORM = 'local_lives:perform'
LUSKAN_MEAL = 'local_lives:luskan_meal'
LEILON_TABLE = 'local_lives:leilon_table'

DUET = CONTENT.text('duet')
LATER = CONTENT.text('later')
MARKET_MEAL = CONTENT.text('market_meal')
QUAY_MEAL = CONTENT.text('quay_meal')
INDOOR_TABLE = CONTENT.text('indoor_table')
OUTDOOR_TABLE = CONTENT.text('outdoor_table')

MUSIC = Story(CONTENT.text('music'), CONTENT.text('music_2'), (
    Stage(
        REHEARSE, CONTENT.text('music_1_title'), 'A2–B1', RETURN,
        (
            Source('praat nela over weer spelen',
                   CONTENT.text('music_sources_1_text')),
            Source('praat sam over de lege zaal',
                   CONTENT.text('1_sources_2_text'),
                   'fd_sm_music_desk', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('music_1_goal'),
        CONTENT.text('music_1_prompt'),
        CONTENT.answers('music_1_answers'),
        CONTENT.feedback('music_1_feedback'),
        CONTENT.feedback('music_1_result'),
        CONTENT.text('music_1_followup'),
        economy_amount('quests', 'local_lives:rehearse', 'reward'), CONTENT.text('music_1_location'), outcome_fixture='afspraak voor de repetitie',
        vocabulary=((CONTENT.text('music_vocabulary_1'), CONTENT.text('music_vocabulary_1_2')), (CONTENT.text('music_vocabulary_2_1'), CONTENT.text('music_1_vocabulary_2')), (CONTENT.text('music_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
    ),
    Stage(
        PERFORM, CONTENT.text('music_2_title'), 'B1', HALL,
        (
            Source('praat nela over het optreden',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de stoelen in de zaal',
                   CONTENT.text('music_sources_2_text')),
        ),
        CONTENT.text('music_2_goal'),
        CONTENT.text('music_2_prompt'),
        CONTENT.answers('music_2_answers'),
        CONTENT.feedback('music_2_feedback'),
        DUET, CONTENT.text('music_2_followup'),
        economy_amount('quests', 'local_lives:perform', 'reward'), CONTENT.text('music_2_location'), outcome_fixture='nela’s besluit',
        alternatives=((CONTENT.answers('music_2_alternatives_1_answers'), LATER),),
        writing=WritingPractice(
            CONTENT.text('music_2_writing_prompt'),
            CONTENT.text('music_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('music_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('music_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2'))),
        ),
    ),
))

LUSKAN_STORY = Story(CONTENT.text('luskan_story'), CONTENT.text('luskan_story_2'), (
    Stage(
        LUSKAN_MEAL, CONTENT.text('luskan_story_1_title'), 'A2', LUSKAN,
        (
            Source('praat elin over jelles laatste les',
                   CONTENT.text('luskan_story_sources_1_text')),
            Source('praat havenwerker jelle over het afscheid',
                   CONTENT.text('1_sources_2_text_2'),
                   LUSKAN_QUAY, CONTENT.text('1_sources_2_location_2')),
        ),
        CONTENT.text('luskan_story_1_goal'),
        CONTENT.text('luskan_story_1_prompt'),
        CONTENT.answers('luskan_story_1_answers'),
        CONTENT.feedback('luskan_story_1_feedback'),
        QUAY_MEAL, CONTENT.text('luskan_story_1_followup'),
        economy_amount('quests', 'local_lives:luskan_meal', 'reward'), CONTENT.text('luskan_story_1_location'), outcome_fixture='plek voor het afscheid', profession='koerier',
        vocabulary=((CONTENT.text('luskan_story_vocabulary_1'), CONTENT.text('luskan_story_vocabulary_1_2')), (CONTENT.text('luskan_story_vocabulary_2_1'), CONTENT.text('luskan_story_1_vocabulary_2')), (CONTENT.text('luskan_story_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2_2'))),
        alternatives=((CONTENT.answers('luskan_story_alternatives_1_answers'), MARKET_MEAL),),
    ),
))

LEILON_STORY = Story(CONTENT.text('leilon_story'), CONTENT.text('leilon_story_2'), (
    Stage(
        LEILON_TABLE, CONTENT.text('leilon_story_1_title'), 'A2–B1', LEILON,
        (
            Source('praat nienke over de gezamenlijke tafel',
                   CONTENT.text('leilon_story_sources_1_text')),
            Source('praat janna over wie er komt',
                   CONTENT.text('1_sources_2_text_3'),
                   LEILON_MARKET, CONTENT.text('1_sources_2_location_3')),
        ),
        CONTENT.text('leilon_story_1_goal'),
        CONTENT.text('leilon_story_1_prompt'),
        CONTENT.answers('leilon_story_1_answers'),
        CONTENT.feedback('leilon_story_1_feedback'),
        INDOOR_TABLE, CONTENT.text('leilon_story_1_followup'),
        economy_amount('quests', 'local_lives:leilon_table', 'reward'), CONTENT.text('leilon_story_1_location'), outcome_fixture='afspraak voor de tafel', profession='koerier',
        vocabulary=((CONTENT.text('leilon_story_vocabulary_1'), CONTENT.text('leilon_story_vocabulary_1_2')), (CONTENT.text('leilon_story_vocabulary_2_1'), CONTENT.text('leilon_story_1_vocabulary_2')), (CONTENT.text('leilon_story_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2_3'))),
        alternatives=((CONTENT.answers('leilon_story_alternatives_1_answers'), OUTDOOR_TABLE),),
    ),
))

ARCS = (MUSIC, LUSKAN_STORY, LEILON_STORY)
STAGES = tuple(stage for story in ARCS for stage in story.STAGES)
SCENES = (
    (PERFORM, HALL, DUET, CONTENT.text('scenes_1_4')),
    (PERFORM, HALL, LATER, CONTENT.text('scenes_2_4')),
    (PERFORM, CLOAKS, DUET, CONTENT.text('scenes_3_4')),
    (PERFORM, CLOAKS, LATER, CONTENT.text('scenes_4')),
    (LUSKAN_MEAL, LUSKAN_QUAY, QUAY_MEAL, QUAY_MEAL),
    (LUSKAN_MEAL, LUSKAN, MARKET_MEAL, MARKET_MEAL),
    (LEILON_TABLE, LEILON, INDOOR_TABLE, INDOOR_TABLE),
    (LEILON_TABLE, LEILON, OUTDOOR_TABLE, OUTDOOR_TABLE),
)


def local_scene(room, state):
    for key, location, outcome, scene in SCENES:
        progress = state.get(key, {})
        if location == room and progress.get('complete') and chosen(progress, key) == outcome:
            return scene
    return ''
