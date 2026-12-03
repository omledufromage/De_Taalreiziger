"""Narrated echo, phase 2b brief E3: usage lines for the wear verbs ([R34] [R35], docs/design/02-narrated-echo.md 10.2 E3;
TAAL4-3, CR4-1, CR4-2). Each form prints `wear_usage` and changes nothing; commands that are not clothing fall through."""
from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.engine import appearance, magic_items

CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups').start()


def new_game(slot, goods=()):
    save = terminal.fresh()
    for key in goods:
        save['foundation']['goods'][key] = 1
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        result = game.run(command)
    return result, out.getvalue()


def snap(game):
    return copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})


USAGE = appearance.CONTENT.text('wear_usage') + '\n'
game = new_game('wear-usage', goods=('sjaal', 'muts'))
game.s['wear'][appearance.wardrobe(game.s)['sjaal']['slot']] = 'sjaal'

# TAAL4-3: bare `trek` and bare `doe`; other bare verbs unchanged
for command in ('trek', 'doe'):
    before = snap(game)
    ok, text = say(game, command)
    check(ok and text == USAGE and snap(game) == before, command, text)
for command in ('zet', 'gesp', 'speld'):
    ok, text = say(game, command)
    check(ok and text != USAGE, command, text)

# a wear verb with a garment but no particle (owned and not owned, with article or possessive)
for command in ('doe muts', 'trek koeriersjas', 'trek sjaal', 'zet muts', 'gesp riem', 'speld insigne', 'doe de muts', 'doe je muts',
                'trek mijn sjaal', 'doe gebreide muts'):
    before = snap(game)
    ok, text = say(game, command)
    check(ok and text == USAGE and snap(game) == before, command, text)

# CR1-3: a three-letter garment noun (`jas`) after a wear verb gets the usage line; short nouns elsewhere still fall through
for command in ('trek jas', 'doe jas', 'zet jas', 'doe de jas', 'trek mijn jas'):
    before = snap(game)
    ok, text = say(game, command)
    check(ok and text == USAGE and snap(game) == before, command, text)
for command in ('trek aan de bel', 'trek touw', 'doe licht', 'zet pot', 'doe pak', 'zet jam'):
    ok, text = say(game, command)
    check(text != USAGE, command, text)
check(appearance.head_noun_matches(game, 'draag', 'jas', appearance.wardrobe(game.s)) == [])       # not for `draag`
check(appearance.head_noun_matches(game, 'doe', 'ja', appearance.wardrobe(game.s)) == [])          # two letters: never
check(appearance.article_only('de') and appearance.article_only('je de') and not appearance.article_only('muts'))

# objects that are not a garment fall through to their own handlers
check(appearance.handle(game, 'doe deur open') is False)
check(appearance.handle(game, 'doe de deur open') is False)
check(appearance.handle(game, 'doe deur dicht') is False)
check(appearance.handle(game, 'zet koers naar noord') is False)
check(appearance.handle(game, 'speld klasse op') is False)
for label in ('krijger', 'tovenaar'):
    check(appearance.handle(game, f'speld {label}') is False, label)
ok, text = say(game, 'doe deur open')
check(ok and text != USAGE, text)
# `haal ... los` and `maak ... af` are not accepted ([R34], decision E option a)
for command in ('haal sjaal los', 'maak sjaal af'):
    before = snap(game)
    check(appearance.handle(game, command) is False and snap(game) == before, command)
# the particle forms still work
ok, text = say(game, 'doe muts aan')
check(ok and game.s['wear'].get(appearance.wardrobe(game.s)['muts']['slot']) == 'muts', text)
ok, text = say(game, 'doe muts af')
check(ok and 'muts' not in game.s['wear'].values(), text)

# CR4-1: bare `draag` always prints the usage line, with or without a wardrobe
for slot_name in ('wear-draag-empty', 'wear-draag-full'):
    other = new_game(slot_name, goods=('sjaal',) if slot_name.endswith('full') else ())
    before = snap(other)
    ok, text = say(other, 'draag')
    check(ok and text == USAGE and snap(other) == before, slot_name, text)
# `draag <thing>` that is no clothing keeps the refusal
ok, text = say(game, 'draag zwaard')
check(ok and text == appearance.CONTENT.text('wear_not_clothing', thing='zwaard') + '\n', text)
# CR4-1: no room item has a wearable slot (the legacy bare-`draag` branch is dead)
slots = {room['item'].get('slot') for room in terminal.ROOMS.values() if isinstance(room.get('item'), dict)}
check(slots <= {'vast', 'voorwerp'}, slots)

# CR4-2: only an article or possessive as the object
for command in ('draag het', 'draag de', 'draag een', 'draag je', 'draag de het', 'trek de aan', 'trek het aan', 'doe de om', 'zet je op',
                'trek de uit', 'doe het af'):
    before = snap(game)
    ok, text = say(game, command)
    check(ok and text == USAGE and snap(game) == before, command, text)
# a real object after the article still resolves as before
ok, text = say(game, 'draag de muts')
check(ok and 'muts' in game.s['wear'].values(), text)

print(f'test_phase2b_wear: {CHECKS} checks passed')
