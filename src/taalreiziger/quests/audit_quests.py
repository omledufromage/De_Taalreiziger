"""Short and demanding assignments in existing city rooms."""

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Source, Stage

WATERDEEP = Stage(
    'audit:waterdeep_hours', CONTENT.text('waterdeep_title'), 'A1', 'fd_wd_ext05',
    (
        Source('praat lotte over wachten', CONTENT.text('waterdeep_sources_1_text')),
        Source('onderzoek de openingstijden', CONTENT.text('waterdeep_sources_2_text')),
    ),
    CONTENT.text('waterdeep_goal'),
    CONTENT.text('waterdeep_prompt'),
    CONTENT.answers('waterdeep_answers'),
    CONTENT.feedback('waterdeep_feedback'),
    CONTENT.feedback('waterdeep_result'),
    CONTENT.text('waterdeep_followup'),
    economy_amount('quests', 'audit:waterdeep_hours', 'reward'), CONTENT.text('waterdeep_location'), outcome_fixture='routekaartje', profession='koerier',
)

BALDURS_GATE = Stage(
    'audit:harbor_disclosure', CONTENT.text('baldurs_gate_title'), 'B2', 'fd_bg_r07',
    (
        Source('onderzoek het aankomstboek',
               CONTENT.text('baldurs_gate_sources_1_text')),
        Source('onderzoek het toegangsbericht',
               CONTENT.text('baldurs_gate_sources_2_text'),
               'fd_bg_r02', CONTENT.text('baldurs_gate_sources_2_location')),
    ),
    CONTENT.text('baldurs_gate_goal'),
    CONTENT.text('baldurs_gate_prompt'),
    CONTENT.answers('baldurs_gate_answers'),
    CONTENT.feedback('baldurs_gate_feedback'),
    CONTENT.feedback('baldurs_gate_result'),
    CONTENT.text('baldurs_gate_followup'),
    economy_amount('quests', 'audit:harbor_disclosure', 'reward'), CONTENT.text('baldurs_gate_location'),
    CONTENT.text('baldurs_gate_self_check'),
    outcome_fixture='openbare verslag', profession='geleerde',
)

ASSIGNMENTS = (WATERDEEP, BALDURS_GATE)
