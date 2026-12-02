"""Consistent terminal price lists for merchants and stablekeepers."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine.money import FORMS, KINDS, money
from taalreiziger.terminal_colors import bold


class _Price:
    """A price field in a list: the money value, right-aligned to the widest price of the list in the form used."""

    def __init__(self, value, width):
        self.value, self.width = value, width

    def __format__(self, spec):
        return format(self.value, spec).rjust(self.width.get(spec, 0))

    __str__ = lambda self: format(self, '')


def show_prices(seller, rows):
    """Print a price list. Each price (copper, an int) reaches the text as a money value, so the text chooses the form
    (`{price:kort}`); a bare `{price}` still prints the count."""
    print(bold(CONTENT.text('show_prices_print', seller=seller)))
    name_width = max((len(name) for name, _, _ in rows), default=0)
    name_width = max(18, name_width)
    values = [money(price, KINDS[-1]) for _, price, _ in rows]
    width = {spec: max((len(format(v, spec)) for v in values), default=0) for spec in ('',) + FORMS}
    for (name, _, note), value in zip(rows, values):
        print(CONTENT.text('show_prices_print_2', name=f'{name:<{name_width}}', price=_Price(value, width), note=note))
