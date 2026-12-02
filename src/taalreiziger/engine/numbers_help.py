"""`getallen`, `help getallen` and `getal <n>` (spec docs/design/03-numbers-and-coins.md, section 6).

The page is generated, not static: the number words come from src/taalreiziger/language/numbers.py, the coin rates from
economy.json (through the purse module), the coin nouns and symbols from the money formatter. Headings, rules, coin
lines and English glosses are content (resources/content/engine/numbers_help.json). Nothing here keeps state.
"""
from shutil import get_terminal_size

from taalreiziger.content_loader import load_content
from taalreiziger.engine import purse as purse_rules
from taalreiziger.engine.money import money, noun, purse as purse_value, symbol
from taalreiziger.language.numbers import _plain, MAX_NUMBER, diagnose_number, format_digits, number_word, parse_number

CONTENT = load_content(__name__)

TABLE_ROWS = 26        # 0..100 in four columns of 26 lines
TABLE_COLUMNS = 4
HUNDREDS = tuple(range(100, 1001, 100))
COMPOUNDS = (101, 155, 288, 1250)
PURSE_EXAMPLE = (3, 2, 15)   # gold, silver, copper


def table_lines(width=None):
    """0..100 filled downwards in as many columns (4, 3, 2, 1) as fit the width; every line is <= width."""
    cells = [f'{n:>3} {number_word(n)}' for n in range(101)]
    cell = max(len(c) for c in cells)
    gap = 3
    columns = 1
    for c in (TABLE_COLUMNS, 3, 2):
        if width is None or c * cell + (c - 1) * gap <= width:
            columns = c
            break
    rows = -(-len(cells) // columns)
    lines = []
    for r in range(rows):
        parts = [cells[c * rows + r] for c in range(columns) if c * rows + r < len(cells)]
        lines.append((' ' * gap).join(p.ljust(cell) for p in parts).rstrip())
    return lines


def _clean(text, limit=40):
    """Printable, bounded echo of player input."""
    text = ''.join(ch if ch.isprintable() else ' ' for ch in text)
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[:limit] + chr(0x2026)


def pair_line(n):
    return f'{format_digits(n)} {number_word(n)}'


def _round_values():
    return ', '.join(pair_line(n) for n in HUNDREDS)


def _compound_values():
    return ', '.join(pair_line(n) for n in COMPOUNDS)


def _coin_rows():
    """The three coin lines (Dutch, English), values read from the rates."""
    zilver, goud = purse_rules.rate('zilver'), purse_rules.rate('goud')
    in_koper = money(zilver, 'koper')
    in_zilver = money(goud // zilver, 'zilver')
    in_copper = money(goud, 'koper')
    k, z, g = (noun('koper', 1), noun('koper', 2), symbol('koper')), (noun('zilver', 1), noun('zilver', 2), symbol('zilver')), \
        (noun('goud', 1), noun('goud', 2), symbol('goud'))
    art_k, art_z, art_g = CONTENT.text('article_koper'), CONTENT.text('article_zilver'), CONTENT.text('article_goud')
    return [
        (CONTENT.text('coin_line_koper', article=art_k, one=k[0], many=k[1], symbol=k[2]),
         CONTENT.text('coin_line_koper_en', article=art_k, one=k[0], many=k[1], symbol=k[2])),
        (CONTENT.text('coin_line_zilver', article=art_z, one=z[0], many=z[1], symbol=z[2], value=in_koper),
         CONTENT.text('coin_line_zilver_en', article=art_z, one=z[0], many=z[1], symbol=z[2], value=in_koper)),
        (CONTENT.text('coin_line_goud', article=art_g, one=g[0], many=g[1], symbol=g[2], value=in_zilver, copper=in_copper),
         CONTENT.text('coin_line_goud_en', article=art_g, one=g[0], many=g[1], symbol=g[2], value=in_zilver, copper=in_copper)),
    ]


def _example_row():
    g, s, c = PURSE_EXAMPLE
    value = purse_value(g, s, c)
    short, digits, words = f'{value:kort}', f'{value:cijfer}', f'{value:woord}'
    return (CONTENT.text('purse_example', short=short, digits=digits, words=words),
            CONTENT.text('purse_example_en', short=short, digits=digits, words=words))


def rows_before_table():
    return [(CONTENT.text('title'), CONTENT.text('title_en')), ('', ''),
            (CONTENT.text('intro'), CONTENT.text('intro_en')), ('', ''),
            (CONTENT.text('heading_table'), CONTENT.text('heading_table_en'))]


def rows_after_table():
    rows = [('', ''), (CONTENT.text('heading_hundreds'), CONTENT.text('heading_hundreds_en')),
            (_round_values(), _round_values()),
            (CONTENT.text('compounds_intro', list=_compound_values()), CONTENT.text('compounds_intro_en', list=_compound_values())),
            ('', ''), (CONTENT.text('heading_rules'), CONTENT.text('heading_rules_en')),
            (CONTENT.text('rule_1'), CONTENT.text('rule_1_en')),
            (CONTENT.text('rule_2'), CONTENT.text('rule_2_en')),
            (CONTENT.text('rule_3'), CONTENT.text('rule_3_en')),
            ('', ''), (CONTENT.text('heading_coins'), CONTENT.text('heading_coins_en'))]
    rows.extend(_coin_rows())
    rows.append((CONTENT.text('symbols_rule'), CONTENT.text('symbols_rule_en')))
    rows.append(_example_row())
    rows.append((CONTENT.text('display_rule'), CONTENT.text('display_rule_en')))
    rows.append((CONTENT.text('payment_rule'), CONTENT.text('payment_rule_en')))
    rows.append((CONTENT.text('bank_rule'), CONTENT.text('bank_rule_en')))
    rows.append((CONTENT.text('words_rule'), CONTENT.text('words_rule_en')))
    rows.extend((('', ''), (CONTENT.text('getal_pointer'), CONTENT.text('getal_pointer_en'))))
    return rows


def show_page(width=None):
    """Print the page. Two columns from 88 wide: the table sits between the passages, full width. Narrower:
    the Dutch page (intro, table, rest), then the English page."""
    from taalreiziger import help_loader as game_help
    width = width or get_terminal_size(fallback=(80, 24)).columns
    before, after = rows_before_table(), rows_after_table()
    table = '\n'.join(table_lines(width))
    if width >= 88:
        print(game_help.render(before, width))
        print(table)
        print(game_help.render(after, width))
        return
    dutch, english = game_help.LANGUAGES
    print('\n'.join((dutch, *(r[0] for r in before), table, *(r[0] for r in after))))
    print()
    # the table is repeated under the English heading, so each heading keeps its table
    print('\n'.join((english, *(r[1] for r in before), table, *(r[1] for r in after))))


def _refusal(reason, text):
    if reason == 'hyphen':
        return CONTENT.text('refuse_hyphen'), CONTENT.text('refuse_hyphen_en')
    if reason == 'spacing':
        return CONTENT.text('refuse_spacing'), CONTENT.text('refuse_spacing_en')
    if reason == 'comma':
        return CONTENT.text('refuse_comma'), CONTENT.text('refuse_comma_en')
    if reason == 'range':
        return CONTENT.text('refuse_range'), CONTENT.text('refuse_range_en')
    return CONTENT.text('refuse_none', text=_clean(text)), CONTENT.text('refuse_none_en', text=_clean(text))


def convert(argument):
    """The lines `getal <argument>` prints."""
    text = argument.strip()
    if not text:
        return [CONTENT.text('getal_usage'), CONTENT.text('getal_usage_en')]
    n = parse_number(text)
    if n is None:
        return list(_refusal(diagnose_number(text), text))
    word = number_word(n)
    if text[0].isdigit():
        return [CONTENT.text('getal_to_word', digits=format_digits(n), word=word)]
    lines = [CONTENT.text('getal_to_digits', word=text, digits=format_digits(n))]
    if ' '.join(text.split()).casefold() != word.casefold():   # a capital alone is no remark
        # a slip differs from the standard form only in accents, trema or case; anything else is a correct variant
        if _plain(text) == _plain(word):
            lines.extend((CONTENT.text('getal_slip', word=word), CONTENT.text('getal_slip_en', word=word)))
        else:
            lines.extend((CONTENT.text('getal_variant', word=word), CONTENT.text('getal_variant_en', word=word)))
    return lines


def handle(s):
    """`getallen`, `help getallen`, `getal <n>` (s is the normalised command). False: not ours."""
    if s in {'getallen', 'help getallen', 'hulp getallen', '? getallen'}:
        show_page()
        return True
    verb, _, rest = s.partition(' ')
    if verb == 'getal':
        print('\n'.join(convert(rest)))
        return True
    return False
