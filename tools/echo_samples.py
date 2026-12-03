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
                   'indef': 'een portie drinkwater', 'plural': 'porties drinkwater'},
    'brood': {'id': 'brood', 'nl': 'het brood', 'number': 'sg', 'countable': True, 'pronoun': 'het'},
    'appel': {'id': 'appel', 'nl': 'de appel', 'number': 'sg', 'countable': True, 'pronoun': 'hem'},
    'soep': {'id': 'groentesoep', 'nl': 'de groentesoep', 'number': 'sg', 'countable': False, 'pronoun': 'ze',
             'indef': 'een portie groentesoep'},
    'lampolie': {'id': 'lampolie', 'nl': 'de lampolie', 'number': 'sg', 'countable': False, 'pronoun': 'ze',
                 'indef': 'een flesje lampolie'},
    'speld': {'id': 'speld', 'nl': 'de Speld van Twee Vakken', 'number': 'sg', 'pronoun': 'ze', 'proper': True},
    'paard': {'id': 'owned_horse', 'nl': 'het paard', 'number': 'sg', 'countable': True, 'pronoun': 'het'},   # B4: the exclusive horse
    'zijdeur': {'id': 'community_side_door', 'nl': 'de zijdeur', 'number': 'sg', 'countable': True, 'pronoun': 'ze'},   # B4: door fixtures
    'binnendeur': {'id': 'community_interior_door', 'nl': 'de binnendeur', 'number': 'sg', 'countable': True, 'pronoun': 'ze'},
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
    # B4: the three stable residents (fd_wd_hire_stable, fd_ll_hire_stable, fd_nw_high_stable)
    'liesbeth': {'npc': 'Liesbeth', 'npc_pronoun': 'zij'},
    'bram': {'npc': 'Bram', 'npc_pronoun': 'hij'},
    'maya': {'npc': 'Stalhouder Maya', 'npc_short_name': 'Maya', 'npc_pronoun': 'zij'},
}
# Typed samples (spec 03, 3.3): the price is an amount, `left` the purse after the payment, `count` a number.
SAMPLE_PRICE = money(12, 'koper')
SAMPLE_LEFT = purse(0, 2, 15)
SAMPLE_COUNT = number(2)
SAMPLE_COUNTS = (1, 3, 12)      # a variant with {count} or {item_count} is shown for each (singular, plural, two digits)
DEFAULT_ITEM = 'folder'
DEFAULT_PERSON = 'bas'


def uses(template, fields):
    return any(name in fields for name, _ in echo.parse_fields(template))


def render(template, item, person, count=None):
    return echo.fill(template, item, person, {'price': SAMPLE_PRICE, 'left': SAMPLE_LEFT,
                                              'count': SAMPLE_COUNT if count is None else number(count)})


def show_variants(key, templates, lines, *, person_actions=False, only=None):
    for number, entry in enumerate(templates, 1):
        template = echo.variant_text(entry)
        if template is None:
            lines.append(f'[{key} #{number}] (not a usable variant: {entry!r})')
            continue
        tags = entry.get('tags') if isinstance(entry, dict) else None
        lines.append(f'[{key} #{number}] {template}' + (f'   tags: {", ".join(tags)}' if tags else ''))
        with_person = uses(template, echo.PERSON_FIELDS | {'p'}) or person_actions
        with_item = uses(template, echo.ITEM_FIELDS | {'n', 'item_count'})
        counts = SAMPLE_COUNTS if uses(template, echo.COUNT_FIELDS) else (None,)
        items = SAMPLE_ITEMS if with_item else {DEFAULT_ITEM: SAMPLE_ITEMS[DEFAULT_ITEM]}
        if only:       # an item-only action (`vul`): shown with its own item only
            items = {name: item for name, item in items.items() if item.get('id') == only} or items
        people = SAMPLE_PEOPLE if with_person else {DEFAULT_PERSON: SAMPLE_PEOPLE[DEFAULT_PERSON]}
        for item_name, item in items.items():
            for person_name, person in people.items():
                for count in counts:
                    text = render(template, item, person, count)
                    label = item_name if not with_person else f'{item_name} / {person_name}' if with_item else person_name
                    if not with_item and not with_person:
                        label = 'always'
                    if count is not None:
                        label += f' x{count}'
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
            show_variants(key, templates, lines, person_actions=echo.ACTIONS[action].person)
    for item_id, actions in sorted((echo.content().get('item') or {}).items()):
        for action, templates in sorted(actions.items()):
            key = f'item.{item_id}.{action}'
            if key_filter in key:
                lines.append('')
                show_variants(key, templates, lines, person_actions=getattr(echo.ACTIONS.get(action), 'person', False),
                              only=item_id if getattr(echo.ACTIONS.get(action), 'items', None)
                              or item_id in getattr(echo.ACTIONS.get(action), 'exclusive', ()) else None)
    for name, group in sorted((echo.content().get('item_group') or {}).items()):
        for action, templates in sorted((group if isinstance(group, dict) else {}).items()):
            key = f'item_group.{name}.{action}'
            if action != 'items' and key_filter in key:
                lines.append('')
                show_variants(key, templates, lines, person_actions=getattr(echo.ACTIONS.get(action), 'person', False))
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
