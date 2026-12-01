"""Consistent terminal price lists for merchants and stablekeepers."""
from game.content import load_content

CONTENT = load_content(__name__)

from game.terminal_colors import bold


def show_prices(seller, rows):
    print(bold(CONTENT.text('show_prices_print', seller=seller)))
    name_width = max((len(name) for name, _, _ in rows), default=0)
    name_width = max(18, name_width)
    price_width = max((len(str(price)) for _, price, _ in rows), default=0)
    for name, price, note in rows:
        print(CONTENT.text('show_prices_print_2', name=f'{name:<{name_width}}', price=f'{price:>{price_width}}', note=note))
