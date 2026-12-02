#!/usr/bin/env python3
"""Print every narrated-echo variant filled with a fixed sample set, for the taalcoach (spec 02-narrated-echo, 9.4).

    python3 tools/echo_samples.py                  # everything in resources/content/engine/echo.json
    python3 tools/echo_samples.py --key koop       # only keys containing "koop"
    python3 tools/echo_samples.py --content FILE   # another content file (a copy to try, a test fixture)

The price, `left` and `count` are typed samples (money 12 koper, purse 0/2/15, number 2), so `{price:woord}`, `{left:kort}` and
`{count:woord}` print as in the game.

A variant that cannot be filled for a sample (unknown data) shows `-` for it: that is the engine dropping the
variant for that item or person, never half-filled Dutch. The sample set holds the cases the rules were written
for: de- and het-nouns, a plural with `indef` (`indef_number: sg`), a het-noun with an inflected adjective
(`indef`), a mass noun, a proper name, an item with missing data, and NPCs with and without short name, title,
pronoun and register.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger.engine import echo
from taalreiziger.engine.money import money, number, purse
from taalreiziger.content_loader import read_content
from taalreiziger.paths import CONTENT_DIR, PROJECT_ROOT

ECHO_FILE = (CONTENT_DIR / 'engine' / 'echo.json').relative_to(PROJECT_ROOT).as_posix()

SAMPLE_ITEMS = {
    'folder': {'id': 'folder', 'nl': 'de folder', 'number': 'sg', 'countable': True, 'pronoun': 'hem'},
    'mes': {'id': 'mes', 'nl': 'het mes', 'number': 'sg', 'countable': True, 'pronoun': 'het'},
    'laarzen': {'id': 'laarzen', 'nl': 'de leren laarzen', 'number': 'pl', 'countable': True, 'pronoun': 'ze',
                'indef': 'een paar leren laarzen', 'indef_number': 'sg'},
    'vest': {'id': 'vest', 'nl': 'het groene handelaarsvest', 'number': 'sg', 'countable': True, 'pronoun': 'het',
             'indef': 'een groen handelaarsvest'},
    'drinkwater': {'id': 'drinkwater', 'nl': 'het drinkwater', 'number': 'sg', 'countable': False, 'pronoun': 'het',
                   'indef': 'een portie drinkwater'},
    'speld': {'id': 'speld', 'nl': 'de Speld van Twee Vakken', 'number': 'sg', 'pronoun': 'ze', 'proper': True},
    'onbekend': {'id': 'onbekend', 'nl': 'de sleutel'},                      # missing data: only {item} works
    'lang': {'id': 'lang', 'nl': 'de afgestempelde bruikleenfiche van de bibliothecaris', 'number': 'sg',
             'countable': True, 'pronoun': 'ze'},                            # the longest name, for the length limits
}
SAMPLE_PEOPLE = {
    'fien': {'npc': 'Bibliothecaris Fien', 'npc_short_name': 'Fien', 'npc_pronoun': 'zij', 'npc_manner': 'formeel'},
    'bas': {'npc': 'Handelaar Bas', 'npc_short_name': 'Bas', 'npc_pronoun': 'hij', 'npc_register': 'je',
            'npc_manner': 'druk'},
    'titel': {'npc': 'Koopvrouw Linde', 'npc_pronoun': 'zij', 'npc_register': 'u', 'npc_manner': 'vriendelijk'},
    'onbekende_titel': {'npc': 'Stalmeester Joris', 'npc_pronoun': 'hij', 'npc_register': 'u', 'npc_manner': 'nors'},
    'zonder_voornaamwoord': {'npc': 'Liesbeth'},
}
# Typed samples (spec 03, 3.3): the price is an amount, `left` the purse after the payment, `count` a number.
SAMPLE_PRICE = money(12, 'koper')
SAMPLE_LEFT = purse(0, 2, 15)
SAMPLE_COUNT = number(2)
DEFAULT_ITEM = 'folder'
DEFAULT_PERSON = 'bas'


def uses(template, fields):
    return any(name in fields for name, _ in echo.parse_fields(template))


def render(template, item, person):
    return echo.fill(template, item, person, {'price': SAMPLE_PRICE, 'left': SAMPLE_LEFT, 'count': SAMPLE_COUNT})


def show_variants(key, templates, lines, *, person_actions=False):
    for number, entry in enumerate(templates, 1):
        template = echo.variant_text(entry)
        if template is None:
            lines.append(f'[{key} #{number}] (not a usable variant: {entry!r})')
            continue
        tags = entry.get('tags') if isinstance(entry, dict) else None
        lines.append(f'[{key} #{number}] {template}' + (f'   tags: {", ".join(tags)}' if tags else ''))
        with_person = uses(template, echo.PERSON_FIELDS | {'p'}) or person_actions
        with_item = uses(template, echo.ITEM_FIELDS | {'n'})
        items = SAMPLE_ITEMS if with_item else {DEFAULT_ITEM: SAMPLE_ITEMS[DEFAULT_ITEM]}
        people = SAMPLE_PEOPLE if with_person else {DEFAULT_PERSON: SAMPLE_PEOPLE[DEFAULT_PERSON]}
        for item_name, item in items.items():
            for person_name, person in people.items():
                text = render(template, item, person)
                label = item_name if not with_person else f'{item_name} / {person_name}' if with_item else person_name
                if not with_item and not with_person:
                    label = 'always'
                lines.append(f'      {label:>34}: ' + (text if text is not None else '-'))
                if not with_person:
                    break


def sample_lines(key_filter=''):
    lines = []
    for action in echo.ACTIONS:
        templates = (echo.content().get('echo') or {}).get(action) or []
        key = f'echo.{action}'
        if key_filter in key and templates:
            lines.append('')
            show_variants(key, templates, lines, person_actions=echo.ACTIONS[action][1])
    for item_id, actions in sorted((echo.content().get('item') or {}).items()):
        for action, templates in sorted(actions.items()):
            key = f'item.{item_id}.{action}'
            if key_filter in key:
                lines.append('')
                show_variants(key, templates, lines, person_actions=echo.ACTIONS.get(action, (0, False))[1])
    for name, group in sorted((echo.content().get('item_group') or {}).items()):
        for action, templates in sorted((group if isinstance(group, dict) else {}).items()):
            key = f'item_group.{name}.{action}'
            if action != 'items' and key_filter in key:
                lines.append('')
                show_variants(key, templates, lines, person_actions=echo.ACTIONS.get(action, (0, False))[1])
    for event, manners in sorted((echo.content().get('reaction') or {}).items()):
        for manner, templates in sorted(manners.items()):
            key = f'reaction.{event}.{manner}'
            if key_filter in key:
                lines.append('')
                show_variants(key, templates, lines, person_actions=True)
    for name, template in sorted((echo.content().get('status') or {}).items()):
        key = f'status.{name}'
        if key_filter in key:
            lines.append('')
            show_variants(key, [template], lines)
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--key', default='', help='only keys containing this text')
    parser.add_argument('--content', type=Path, help=f'use this content file instead of {ECHO_FILE}')
    args = parser.parse_args(argv)
    if args.content:
        echo.use_content(read_content(args.content))
    if not echo.content():
        print(f'No echo content: {ECHO_FILE} is missing or empty (the echo is off).')
        return 0
    titles = echo.content().get('person_titles') or []
    print(f'# Narrated echo samples. person_titles: {", ".join(titles) if titles else "(none)"}')
    print('# Items: ' + '; '.join(f'{name} = {item["nl"]}' for name, item in SAMPLE_ITEMS.items()))
    print('# People: ' + '; '.join(f'{name} = {person["npc"]}' for name, person in SAMPLE_PEOPLE.items()))
    print('\n'.join(sample_lines(args.key)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
