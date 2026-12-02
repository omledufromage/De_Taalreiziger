"""Which named stall can trade under the covered entrance."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

RULE_TEXT = CONTENT.text('rule_text')

STALL = 'fd_bg_awning_stall'
FINAL = 'awning_market:publish'
COTTON = CONTENT.text('cotton')
CANVAS = CONTENT.text('canvas')
WARES = {COTTON: CONTENT.text('wares'), CANVAS: 'zeildoek'}


def stock(foundation):
    from taalreiziger.quests.linked_quest import chosen  # linked_quest imports foundation, which imports this module

    outcome = foundation.get(FINAL, {})
    if outcome.get('complete'):
        return WARES.get(chosen(outcome, FINAL, COTTON))
    return None
