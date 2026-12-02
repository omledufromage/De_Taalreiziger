"""A Southbank rehearsal and the return of a borrowed instrument."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

CITY = CONTENT.text('city')
TITLE = CONTENT.title
DESK = 'fd_sm_music_desk'
STOCK = 'fd_sm_music_stock'
PASSAGE = 'fd_sm_music_passage'
RETURN = 'fd_sm_music_return'
WORKSHOP = 'fd_sm_music_workshop'
COATS = 'fd_sm_music_coats'
REHEARSAL = 'fd_sm_music_rehearsal'
CASES = 'fd_sm_music_cases'

STAGES = (
    Stage(
        'southbank_music:loan', CONTENT.text('stages_1_title'), 'A2', DESK,
        (
            Source('praat sam over de repetitie',
                   CONTENT.text('stages_sources_1_text')),
            Source('onderzoek de uitleenlijst',
                   CONTENT.text('1_sources_2_text'),
                   STOCK, CONTENT.text('1_sources_2_location')),
        ),
        CONTENT.text('stages_1_goal'),
        CONTENT.text('stages_1_prompt'),
        CONTENT.answers('stages_1_answers'),
        CONTENT.feedback('stages_1_feedback'),
        CONTENT.feedback('stages_1_result'),
        CONTENT.text('stages_1_followup'),
        economy_amount('quests', 'southbank_music:loan', 'reward'), CONTENT.text('stages_1_location'), outcome_fixture='uitleenkaart', profession='handelaar',
    ),
    Stage(
        'southbank_music:return', CONTENT.text('stages_2_title'), 'B1', RETURN,
        (
            Source('praat nela over de snaar',
                   CONTENT.text('2_sources_1_text')),
            Source('onderzoek de werkplaatsafspraken',
                   CONTENT.text('stages_sources_2_text'),
                   WORKSHOP, CONTENT.text('stages_sources_2_location')),
        ),
        CONTENT.text('stages_2_goal'),
        CONTENT.text('stages_2_prompt'),
        CONTENT.answers('stages_2_answers'),
        CONTENT.feedback('stages_2_feedback'),
        CONTENT.feedback('stages_2_result'),
        CONTENT.text('stages_2_followup'),
        economy_amount('quests', 'southbank_music:return', 'reward'), CONTENT.text('stages_2_location'),
        CONTENT.text('stages_2_self_check'),
        outcome_fixture='terugbrengkaart', profession='geleerde',
    ),
)
