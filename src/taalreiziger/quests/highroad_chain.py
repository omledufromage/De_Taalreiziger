"""Four linked walking assignments on the High Road through Leilon."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

TITLE = CONTENT.title
CITY = CONTENT.text('city')
STAGES = (
    Stage(
        'highroad:signs', CONTENT.text('stages_1_title'), 'A1', 'walk_hoge_wd_fence',
        (
            Source('onderzoek het wandelbord',
                   CONTENT.text('stages_sources_1_text'),
                   location=CONTENT.text('stages_sources_1_location')),
            Source('onderzoek de wegpaal',
                   CONTENT.text('1_sources_2_text'),
                   'walk_hoge_wd_post', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'highroad:signs', 'reward'), CONTENT.text('stages_1_location'),
        outcome_fixture='doorverwijsbriefje', profession='koerier',
    ),
    Stage(
        'highroad:detour', CONTENT.text('stages_2_title'), 'A2', 'walk_hoge_reed',
        (
            Source('onderzoek de routekaart',
                   CONTENT.text('2_sources_1_text'),
                   location=CONTENT.text('2_sources_1_location')),
            Source('onderzoek de dieptemeter',
                   CONTENT.text('stages_sources_2_text'),
                   'walk_hoge_plank', CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'highroad:detour', 'reward'), CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        'routeaanvulling', 'koerier',
    ),
    Stage(
        'highroad:bridge', CONTENT.text('stages_3_title'), 'B1', 'walk_hoge_ll_bench',
        (
            Source('onderzoek het ochtendbericht',
                   CONTENT.text('3_sources_1_text'),
                   location=CONTENT.text('3_sources_1_location')),
            Source('onderzoek de brugregel',
                   CONTENT.text('3_sources_2_text'),
                   'walk_hoge_cross', CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'highroad:bridge', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
        'brugaanvulling', 'koerier',
    ),
    Stage(
        'highroad:report', CONTENT.text('stages_4_title'), 'B2', 'walk_hoge_nw_post',
        (
            Source('onderzoek het meldbord',
                   CONTENT.text('4_sources_1_text'),
                   location=CONTENT.text('4_sources_1_location')),
            Source('onderzoek het tuinbord',
                   CONTENT.text('4_sources_2_text'),
                   'walk_hoge_nw_edge', CONTENT.text('4_sources_2_location')),
        ),
        CONTENT.text('stages_4_goal'),
        CONTENT.text('stages_4_prompt'),
        CONTENT.answers('stages_4_answers'),
        CONTENT.feedback('stages_4_feedback'),
        CONTENT.feedback('stages_4_result'),
        CONTENT.text('stages_4_followup'),
        economy_amount('quests', 'highroad:report', 'reward'), CONTENT.text('stages_4_location'),
        CONTENT.text('stages_4_self_check'),
        'eindbericht', 'koerier',
    ),
)
