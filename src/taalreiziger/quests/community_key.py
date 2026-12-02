"""Read access rules to earn the key for a shortcut to the community centre."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine.doors import KEY_QUEST
from taalreiziger.quests.linked_quest import Source, Stage


START = 'r0_1_1'
STAGE = Stage(
    KEY_QUEST, CONTENT.text('stage_title'), 'A2', START,
    (
        Source('onderzoek het openingsbord',
               CONTENT.text('stage_sources_1_text'),
               'r0_1_0', CONTENT.text('stage_sources_1_location')),
        Source('onderzoek het uitgiftebriefje',
               CONTENT.text('stage_sources_2_text'),
               START, CONTENT.text('stage_sources_2_location')),
    ),
    CONTENT.text('stage_goal'),
    CONTENT.text('stage_prompt'),
    CONTENT.answers('stage_answers'),
    CONTENT.feedback('stage_feedback'),
    CONTENT.feedback('stage_result'),
    CONTENT.text('stage_followup'),
    economy_amount('quests', 'community_key:door', 'reward'), CONTENT.text('stage_location'), profession='geleerde',
    vocabulary=((CONTENT.text('stage_vocabulary_1'), CONTENT.text('stage_vocabulary_1_2')), (CONTENT.text('stage_vocabulary_2_1'), CONTENT.text('stage_vocabulary_2')),
                (CONTENT.text('stage_vocabulary_3_1'), CONTENT.text('stage_vocabulary_3_2')), (CONTENT.text('stage_vocabulary_4_1'), CONTENT.text('stage_vocabulary_4_2')), (CONTENT.text('stage_vocabulary_5_1'), CONTENT.text('stage_vocabulary_5_2'))),
)
