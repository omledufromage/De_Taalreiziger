"""The five quest texts that carry economy fields render the approved amounts, with no field left over."""
from pathlib import Path
import sys, importlib
p = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(p)); sys.path.insert(0, str(p / 'src'))

def mod(name):
    return importlib.import_module('taalreiziger.quests.' + name)

dock = mod('dock_neighbourhood'); yard = mod('rebuilding_yard')
coast = mod('coastal_handoff'); stable = mod('stable_hire'); ferry = mod('silverymoon_ferry')
cases = (
    (dock.CONTENT.text('perform_print_13', REWARD=dock.REWARD_MONEY), '24 koperstukken'),
    (yard.CONTENT.text('perform_print_9', REWARD=yard.REWARD_MONEY), '25 koperstukken'),
    (stable.CONTENT.text('stages_sources_1_text', BUDGET=stable.BUDGET), 'vijfenzeventig koperstukken'),
    (coast.STAGES[0].sources[1].text, 'Budget: 45 koperstukken'),
    (ferry.CONTENT.text('1_sources_2_text', BUDGET=ferry.BUDGET), 'vijf koperstukken'),
)
for text, expected in cases:
    assert expected in text, (expected, text)
    assert '{' not in text and '}' not in text, text
print('ok')
