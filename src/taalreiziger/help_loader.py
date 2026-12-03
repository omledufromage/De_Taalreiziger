"""Bilingual terminal help with one editable JSON file per topic."""

import json
from itertools import zip_longest
from pathlib import Path
from shutil import get_terminal_size
from textwrap import wrap

from taalreiziger.paths import HELP_DIR


ROOT = HELP_DIR
LANGUAGES = ('Nederlands', 'English')
COMMAND_ALIASES = {'winkel': 'prijzen', 'meld': 'fout', 'report': 'fout',
                   'meldingen': 'fout', 'reports': 'fout'}
CREATION_ALIASES = {
    'ras': 'rassen', 'klasse': 'klassen',
    'specialisatie': 'klassen', 'specialisaties': 'klassen',
}


def load_page(path):
    return json.loads(path.read_text(encoding='utf-8'))


def render(rows, width):
    """Keep equivalent passages aligned when two readable columns fit."""
    if width < 88:
        sections = ['\n'.join((language, *(row[i] for row in rows)))
                    for i, language in enumerate(LANGUAGES)]
        return '\n\n'.join(sections)

    column = (width - 3) // 2
    lines = []
    for left, right in (LANGUAGES, *rows):
        if not left and not right:
            lines.append('')
            continue
        left_lines = wrap(left, column, break_long_words=False, break_on_hyphens=False)
        right_lines = wrap(right, column, break_long_words=False, break_on_hyphens=False)
        for first, second in zip_longest(left_lines, right_lines, fillvalue=''):
            lines.append(f'{first:<{column}} │ {second}'.rstrip())
    return '\n'.join(lines)


def page_rows(page):
    rows = [page['title'], ('', '')]
    if 'intro' in page:
        rows.append(page['intro'])
    def add_entries(entries):
        rows.extend((f'  {command}: {nl}', f'  {command}: {en}')
                    for command, nl, en in entries)

    add_entries(page.get('entries', ()))
    for section in page.get('sections', ()):
        rows.extend((('', ''), section['title']))
        add_entries(section['entries'])
    if notes := page.get('notes'):
        if 'entries' in page or 'sections' in page:
            rows.append(('', ''))
        rows.extend(notes)
    if related := page.get('related'):
        commands = ', '.join(related) + '.'
        rows.extend((('', ''), (f'Zie ook: {commands}', f'See also: {commands}')))
    return rows


RECORD = None   # a list while the side column captures a page (engine/side_column.py): `show` adds its rows


def show(rows):
    print(render(rows, get_terminal_size(fallback=(80, 24)).columns))
    if RECORD is not None:
        RECORD.append(rows)


def command(topic):
    directory = ROOT / 'commands'
    index = load_page(directory / '_index.json')
    categories = index['categories']
    base, _, _ = topic.partition(' ')
    if base == 'getallen':      # generated page, see src/taalreiziger/engine/numbers_help.py
        from taalreiziger.engine import numbers_help
        numbers_help.show_page()
        return
    base = COMMAND_ALIASES.get(base, base)
    if base in categories:
        show(page_rows(categories[base]))
        return
    if not base:
        entries = [['help ' + name, *page['title']] for name, page in categories.items()]
        show(page_rows({**index, 'entries': entries}))
        return
    path = directory / (base + '.json')
    if base.isalpha() and path.is_file():
        show(page_rows(load_page(path)))
        return
    print('Geen hulppagina voor dit commando. Typ help voor de categorieën.')


def creation(topic, subject):
    guides = {name: load_page(ROOT / 'creation' / f'{name}.json')
              for name in ('rassen', 'klassen')}
    subject = CREATION_ALIASES.get(subject, subject)
    if not subject or subject in guides:
        print()
        show(page_rows(guides[subject or topic]))
        print()
        return
    for guide in guides.values():
        for name, nl, en in guide['entries']:
            if name == subject:
                show([(f'{name}: {nl}', f'{name}: {en}')])
                return
    print('Geen uitleg voor die naam. Typ help voor de keuzes.')
