"""Three linked Dutch quests in Neverwinter’s rebuilding quarter."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage


TITLE = CONTENT.title
CITY = CONTENT.text('city')
STAGES = (
    Stage(
        'workshop:loan', CONTENT.text('stages_1_title'), 'A1', 'fd_nw_loan_counter',
        (
            Source('praat elin over de hamer',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de leenlijst',
                   CONTENT.text('1_sources_2_text')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'workshop:loan', 'reward'), CONTENT.text('stages_1_location'), profession='handelaar',
    ),
    Stage(
        'workshop:return', CONTENT.text('stages_2_title'), 'A2', 'fd_nw_loan_office',
        (
            Source('onderzoek de openingsuren',
                   CONTENT.text('2_sources_1_text')),
            Source('praat joris over terugbrengen',
                   CONTENT.text('stages_sources_2_text')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'workshop:return', 'reward'), CONTENT.text('stages_2_location'), profession='koerier',
    ),
    Stage(
        'workshop:reopen', CONTENT.text('stages_3_title'), 'B1', 'fd_nw_loan_workroom',
        (
            Source('onderzoek het controlerapport',
                   CONTENT.text('3_sources_1_text')),
            Source('praat aïda over de werkzaal',
                   CONTENT.text('3_sources_2_text')),
        ),
        CONTENT.text('stages_3_goal'),
        CONTENT.text('stages_3_prompt'),
        CONTENT.answers('stages_3_answers'),
        CONTENT.feedback('stages_3_feedback'),
        CONTENT.feedback('stages_3_result'),
        CONTENT.text('stages_3_followup'),
        economy_amount('quests', 'workshop:reopen', 'reward'), CONTENT.text('stages_3_location'),
        CONTENT.text('stages_3_self_check'),
    ),
)
