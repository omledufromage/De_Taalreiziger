"""Short practical Dutch quests at the three new northern stops."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage, WritingPractice

STAGES = (
    Stage(
        'northern_everyday:water', CONTENT.text('stages_1_title'), 'A1', 'fd_av_rest',
        (
            Source('praat veerle over het water',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek het briefje voor reizigers',
                   CONTENT.text('1_sources_2_text'),
                   'fd_av_stop', CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'northern_everyday:water', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='waterbriefje',
        writing=WritingPractice(
            CONTENT.text('stages_1_writing_prompt'),
            CONTENT.text('stages_1_writing_checklist'),
            CONTENT.text('stages_1_writing_model'),
            ((CONTENT.text('stages_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2')), (CONTENT.text('writing_vocabulary_2_1'), CONTENT.text('1_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1'), CONTENT.text('writing_vocabulary_3_2')),
             (CONTENT.text('writing_vocabulary_4_1'), CONTENT.text('writing_vocabulary_4_2'))),
        ),
        profession='handelaar',
    ),
    Stage(
        'northern_everyday:threshold', CONTENT.text('stages_2_title'), 'A2', 'fd_su_stop',
        (
            Source('praat ors over de doos',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek het bezoekersschema',
                   CONTENT.text('stages_sources_2_text'),
                   'fd_su_gatehouse', CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'northern_everyday:threshold', 'reward'), CONTENT.text('stages_2_location'), outcome_fixture='routekaart voor de doos',
        writing=WritingPractice(
            CONTENT.text('stages_2_writing_prompt'),
            CONTENT.text('stages_2_writing_checklist'),
            CONTENT.text('stages_2_writing_model'),
            ((CONTENT.text('2_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_2')), (CONTENT.text('writing_vocabulary_2_1_2'), CONTENT.text('stages_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_2'), CONTENT.text('writing_vocabulary_3_2_2')),
             (CONTENT.text('writing_vocabulary_4_1_2'), CONTENT.text('writing_vocabulary_4_2_2')), (CONTENT.text('writing_vocabulary_5_1'), CONTENT.text('writing_vocabulary_5_2')),
             (CONTENT.text('writing_vocabulary_6_1'), CONTENT.text('writing_vocabulary_6_2')), (CONTENT.text('writing_vocabulary_7_1'), CONTENT.text('writing_vocabulary_7_2'))),
        ),
        profession='koerier',
    ),
    Stage(
        'northern_everyday:proofboard', CONTENT.text('stages_3_title'), 'A2', 'fd_fe_workbench',
        (
            Source('praat rim over het proefbord',
                   CONTENT.text('3_sources_1_text')),
            Source('onderzoek de leesmaat aan de wand',
                   CONTENT.text('3_sources_2_text'),
                   'fd_fe_notice', CONTENT.text('3_sources_2_location')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'northern_everyday:proofboard', 'reward'), CONTENT.text('stages_3_location'), outcome_fixture='keuze voor het proefbord',
        writing=WritingPractice(
            CONTENT.text('stages_3_writing_prompt'),
            CONTENT.text('stages_3_writing_checklist'),
            CONTENT.text('stages_3_writing_model'),
            ((CONTENT.text('3_writing_vocabulary_1'), CONTENT.text('writing_vocabulary_1_2_3')), (CONTENT.text('writing_vocabulary_2_1_3'), CONTENT.text('3_writing_vocabulary_2')), (CONTENT.text('writing_vocabulary_3_1_3'), CONTENT.text('writing_vocabulary_3_2_3')),
             (CONTENT.text('writing_vocabulary_4_1_3'), CONTENT.text('writing_vocabulary_4_2_3'))),
        ),
    ),
)
