"""Capacity of loose items. Backpacks and key rings have separate capacities."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine import lighting

LIMIT = 16


def used(save):
    trade = save.get('foundation', {})
    worn = set(save.get('wear', {}).values())
    purchases = sum(max(0, count - (key in worn)) for key, count in trade.get('goods', {}).items())
    carried = sum(key not in worn for key in save.get('inventory', ()))
    return (carried + purchases + len(trade.get('found', ()))
            + save.get('wilderness', {}).get('apples', 0)
            + (lighting.active(save) == lighting.TORCH))


def room_for(save):
    count = used(save)
    if count < LIMIT:
        return True
    print(CONTENT.text('room_for_print', count=count, LIMIT=LIMIT))
    return False
