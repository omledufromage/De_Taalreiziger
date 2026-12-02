"""Three small reasons to use the existing Long Road and Evermoor Way on foot."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice, chosen
from taalreiziger.quests.ordinary_lives import Story

AMPHAIL = 'fd_am_roadside'
CROSSING = 'walk_cross_k'
TRIBOAR = 'fd_tr_r07'
YARTAR = 'fd_yt_r07'
WILLOWS = 'walk_river_wood'
LONGSADDLE = 'fd_lo_r08'
OAK = 'walk_fields_tree'

FIND_BROTHER = 'approaches:brother'
PASS_ON = 'approaches:pass_on'
WILLOW_CALL = 'approaches:willows'
OAK_BENCH = 'approaches:oak'

AT_MARKET = CONTENT.text('at_market')
AT_TURN = CONTENT.text('at_turn')
WILLOW_PATH = CONTENT.text('willow_path')
OAK_REPAIRED = CONTENT.text('oak_repaired')

MEET = Story(CONTENT.text('meet'), CONTENT.text('meet_2'), (
    Stage(
        FIND_BROTHER, CONTENT.text('meet_1_title'), 'A2', AMPHAIL,
        (
            Source('praat bente over haar broer',
                   CONTENT.text('meet_sources_1_text')),
            Source('onderzoek witte steen bij de knotbomen',
                   CONTENT.text('1_sources_2_text'),
                   CROSSING, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('meet_1_goal'),
        CONTENT.text('meet_1_prompt'),
        CONTENT.answers('meet_1_answers'),
        CONTENT.feedback('meet_1_feedback'),
        CONTENT.feedback('meet_1_result'),
        CONTENT.text('meet_1_followup'),
        economy_amount('quests', 'approaches:brother', 'reward'), CONTENT.text('meet_1_location'), outcome_fixture='plek onder de knotbomen', profession='koerier',
        vocabulary=((CONTENT.text('meet_vocabulary_1'), CONTENT.text('meet_vocabulary_1_2')), (CONTENT.text('meet_vocabulary_2_1'), CONTENT.text('meet_1_vocabulary_2')), (CONTENT.text('meet_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2'))),
    ),
    Stage(
        PASS_ON, CONTENT.text('meet_2_title'), 'A2–B1', TRIBOAR,
        (
            Source('praat lev over bente',
                   CONTENT.text('2_sources_1_text')),
            Source('praat bente over waar ze wacht',
                   CONTENT.text('meet_sources_2_text'),
                   AMPHAIL, CONTENT.text('meet_sources_2_location')),
        ),
        CONTENT.text('meet_2_goal'),
        CONTENT.text('meet_2_prompt'),
        CONTENT.answers('meet_2_answers'),
        CONTENT.feedback('meet_2_feedback'),
        AT_MARKET, CONTENT.text('meet_2_followup'),
        economy_amount('quests', 'approaches:pass_on', 'reward'), CONTENT.text('meet_2_location'), outcome_fixture='afspraak tussen bente en lev', profession='koerier',
        alternatives=((CONTENT.answers('meet_2_alternatives_1_answers'), AT_TURN),),
        writing=WritingPractice(
            CONTENT.text('meet_2_writing_prompt'),
            CONTENT.text('meet_2_writing_checklist'),
            (CONTENT.text('2_writing_model_1'),
             CONTENT.text('meet_writing_model_2')),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('meet_writing_vocabulary_2'))),
        ),
    ),
))

WALK_WILLOWS = Story(CONTENT.text('walk_willows'), CONTENT.text('walk_willows_2'), (
    Stage(
        WILLOW_CALL, CONTENT.text('walk_willows_1_title'), 'A2', YARTAR,
        (
            Source('praat merel over het pad naar triboar',
                   CONTENT.text('walk_willows_sources_1_text')),
            Source('onderzoek doorgang tussen de wilgen',
                   CONTENT.text('1_sources_2_text_2'),
                   WILLOWS, CONTENT.text('1_sources_2_location_2')),
        ),
        CONTENT.text('walk_willows_1_goal'),
        CONTENT.text('walk_willows_1_prompt'),
        CONTENT.answers('walk_willows_1_answers'),
        CONTENT.feedback('walk_willows_1_feedback'),
        WILLOW_PATH, CONTENT.text('walk_willows_1_followup'),
        economy_amount('quests', 'approaches:willows', 'reward'), CONTENT.text('walk_willows_1_location'), outcome_fixture='afspraak bij de wilgen', profession='koerier',
        vocabulary=((CONTENT.text('walk_willows_vocabulary_1'), CONTENT.text('walk_willows_vocabulary_1_2')), (CONTENT.text('walk_willows_vocabulary_2_1'), CONTENT.text('walk_willows_1_vocabulary_2')), (CONTENT.text('walk_willows_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2_2'))),
    ),
))

FIX_BENCH = Story(CONTENT.text('fix_bench'), CONTENT.text('fix_bench_2'), (
    Stage(
        OAK_BENCH, CONTENT.text('fix_bench_1_title'), 'A1–A2', LONGSADDLE,
        (
            Source('praat jef over de bank onder de eik',
                   CONTENT.text('fix_bench_sources_1_text'),
                   english=CONTENT.text('fix_bench_sources_1_english')),
            Source('onderzoek bank onder de dikke eik',
                   CONTENT.text('1_sources_2_text_3'),
                   OAK, CONTENT.text('1_sources_2_location_3'),
                   CONTENT.text('1_sources_2_english')),
        ),
        CONTENT.text('fix_bench_1_goal'),
        CONTENT.text('fix_bench_1_prompt'),
        CONTENT.answers('fix_bench_1_answers'),
        CONTENT.feedback('fix_bench_1_feedback'),
        OAK_REPAIRED, CONTENT.text('fix_bench_1_followup'),
        economy_amount('quests', 'approaches:oak', 'reward'), CONTENT.text('fix_bench_1_location'), outcome_fixture='afspraak over de bank', profession='koerier',
        vocabulary=((CONTENT.text('fix_bench_vocabulary_1'), CONTENT.text('fix_bench_vocabulary_1_2')), (CONTENT.text('fix_bench_vocabulary_2_1'), CONTENT.text('fix_bench_1_vocabulary_2')), (CONTENT.text('fix_bench_vocabulary_3_1'), CONTENT.text('1_vocabulary_3_2_3'))),
    ),
))

ARCS = (MEET, WALK_WILLOWS, FIX_BENCH)
STAGES = tuple(stage for story in ARCS for stage in story.STAGES)


def local_scene(room, state):
    meeting = state.get(PASS_ON, {})
    if meeting.get('complete'):
        outcome = chosen(meeting, PASS_ON)
        if (room, outcome) in {(TRIBOAR, AT_MARKET), (CROSSING, AT_TURN)}:
            return outcome
    if room == WILLOWS and state.get(WILLOW_CALL, {}).get('complete'):
        return WILLOW_PATH
    if room == OAK and state.get(OAK_BENCH, {}).get('complete'):
        return OAK_REPAIRED
    return ''


def observe(game, command):
    if (game.s['room'] == OAK and command in {'onderzoek bank onder de dikke eik', 'bekijk bank onder de dikke eik'}
            and game.s['foundation'].get(OAK_BENCH, {}).get('complete')):
        print(CONTENT.text('observe_print'))
        return True
    return False
