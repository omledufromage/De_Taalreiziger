"""Hunger and thirst, what the player sees and what a save holds (spec docs/design/05, tests 10, 12, 13, 14)."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import needs

C = needs.CONTENT

# 12. content: every key the code asks for exists with its variants; stage 3 lines name the state
data = json.loads((ROOT / 'resources/content/engine/needs.json').read_text(encoding='utf8'))['texts']
used = set(re.findall(r"CONTENT\.text\('(needs\.[^']+)'", (ROOT / 'src/taalreiziger/engine/needs.py').read_text(encoding='utf8')))
assert used and used <= data.keys() and used == data.keys(), sorted(used ^ data.keys())
for need, word in (('hunger', 'uitgehongerd'), ('thirst', 'uitgedroogd')):
    for level in (1, 2, 3):
        assert all(f'needs.{need}.{level}.v{v}' in data for v in (1, 2, 3))
    for v in (1, 2, 3):
        assert word in data[f'needs.{need}.3.v{v}']
    assert all(f'needs.stage_word.{need}.{n}' in data for n in range(4)) and word == data[f'needs.stage_word.{need}.3']
    assert all(f'needs.greedy.{need}.v{v}' in data for v in (1, 2))
for level in (2, 3):
    for kind in ('hunger', 'thirst', 'both'):
        assert all(f'needs.remind.{level}.{kind}.v{v}' in data for v in (1, 2))
assert all(f'needs.broke_hint.v{v}' in data for v in (1, 2))
for key, text in data.items():                                    # no digit and no % in any need text
    if key != 'needs.prompt.both':
        assert not re.search(r'[\d%{}]', text), key

room_of = lambda s: terminal.ROOMS[s['room']]
WORDS = {need: [C.text(f'needs.stage_word.{need}.{n}') for n in range(4)] for n in range(1) for need in ('hunger', 'thirst')}
stage = needs.stage

# stage edges: 39/40, 64/65, 84/85
assert [stage(v) for v in (0, 39, 40, 64, 65, 84, 85, 100)] == [0, 0, 1, 1, 2, 2, 3, 3]

# 13. prompt
for mode in ('minimaal', 'standaard', 'uitgebreid'):
    for label_state in (False, True):
        for hunger in range(0, 101):
            for thirst in (0, 10, hunger, 100 - hunger):
                s = terminal.fresh()
                s['promptMode'] = mode
                s['wilderness'].update(hunger=hunger, thirst=thirst)
                if label_state:
                    s['trackedQuest'] = sorted(terminal.quest_system.all_ids(terminal.ROOMS))[0]       # a tracked quest label
                text = terminal.prompt_text(s, room_of(s))
                need_part = text.split('\n')[1] if mode != 'minimaal' else ''
                if mode != 'minimaal' and mode != 'uitgebreid':
                    assert not re.search(r'\d|%', need_part.split('Opdracht')[0]), (hunger, thirst, need_part)
                assert '%' not in text
                if mode == 'minimaal':
                    continue
                h, t = stage(hunger), stage(thirst)
                expected = ' | '.join(w for w in ([WORDS['thirst'][t]] if t else []) + ([WORDS['hunger'][h]] if h else []))
                assert need_part.startswith(expected + ' | Opdracht: ') if expected else need_part.startswith('Opdracht: '), (hunger, thirst, need_part)
                assert not need_part.startswith('|') and ' |  ' not in need_part
s = terminal.fresh()
s['wilderness'].update(hunger=70, thirst=10)
line = terminal.prompt_text(s, room_of(s)).split('\n')[1]
assert line == f'{WORDS["hunger"][2]} | Opdracht: Geen opdracht' and WORDS['thirst'][0] not in line and WORDS['hunger'][0] not in line
s['wilderness'].update(hunger=45, thirst=90)
assert terminal.prompt_text(s, room_of(s)).split('\n')[1].startswith(f'{WORDS["thirst"][3]} | {WORDS["hunger"][1]} | ')
s['promptMode'] = 'uit'
assert terminal.prompt_text(s, room_of(s)) == '>> '
s['promptMode'] = 'minimaal'
assert '|' in terminal.prompt_text(s, room_of(s)) and not re.search(r'honger|dorst|uitgedroogd', terminal.prompt_text(s, room_of(s)))
s['promptMode'] = 'standaard'
s['wilderness'].update(hunger=0, thirst=0)
quiet = terminal.prompt_text(s, room_of(s))
assert quiet.split('\n')[1].startswith('Opdracht: ') and ' | |' not in quiet

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    def run(game, command):
        out = StringIO()
        with redirect_stdout(out):
            assert game.run(command), command
        return out.getvalue()

    # 14. personage shows words, never numbers or percentages for the needs
    for hunger, thirst in ((0, 0), (45, 70), (100, 90)):
        save = terminal.fresh()
        save['wilderness'].update(hunger=hunger, thirst=thirst, hunger_stage=stage(hunger), thirst_stage=stage(thirst))
        terminal.persist('p', save)
        game = terminal.Game('p')
        text = run(game, 'personage')
        assert WORDS['hunger'][stage(hunger)] in text and WORDS['thirst'][stage(thirst)] in text, text
        assert f'· {WORDS["hunger"][stage(hunger)]}' in text and f'· {WORDS["thirst"][stage(thirst)]}' in text
        assert 'Honger:' not in text and 'Dorst:' not in text
        line = next(l for l in text.splitlines() if WORDS['hunger'][stage(hunger)] in l)
        assert line.endswith(f'· {WORDS["thirst"][stage(thirst)]} · {WORDS["hunger"][stage(hunger)]}') and '%' not in line, line
    # a scripted run: no percentage attached to a need in any prompt or personage output
    game = terminal.Game('p')
    for command in ('wacht 6', 'n', 's', 'personage', 'wacht 12'):
        out = run(game, command)
        assert not re.search(r'(honger|dorst)\D{0,12}\d+ ?%|\d+ ?%\D{0,12}(honger|dorst)', out, re.I), out
        assert '%' not in terminal.prompt_text(game.s, room_of(game.s))

    # 10. an old save: no new keys, a high need; it loads, announces nothing and holds no window
    old = terminal.fresh()
    for key in needs.DEFAULTS:
        del old['wilderness'][key]
    old['wilderness'].update(hunger=90, thirst=70)
    terminal.persist('old', old)
    assert not set(needs.DEFAULTS) & json.loads((Path(tmp) / 'old.json').read_text())['state']['wilderness'].keys()
    game = terminal.Game('old')
    w = game.s['wilderness']
    assert w['hunger_fast_until'] == 0 and w['thirst_fast_until'] == 0 and (w['hunger_stage'], w['thirst_stage']) == (3, 2), w
    for command in ('kijk', 'wacht 1', 'kijk'):
        text = run(game, command)
        assert not re.search(r'uitgehongerd|uitgedroogd|honger|dorst|maag|mond', text), (command, text)
    # a save with a bad type for a new key is repaired to the default, not refused
    bad = terminal.fresh()
    bad['wilderness'].update(hunger=50, hunger_fast_until='x', thirst_fast_until=-3, hunger_stage='high', thirst_stage=9,
                             need_note_at=1.5, need_note_cmds=None, hunger_rem='x', thirst_rem=10 ** 6)
    terminal.persist('bad', bad)
    game = terminal.Game('bad')
    w = game.s['wilderness']
    assert (w['hunger_fast_until'], w['thirst_fast_until'], w['hunger_stage'], w['thirst_stage']) == (0, 0, 1, 0), w
    assert (w['need_note_at'], w['need_note_cmds'], w['hunger_rem'], w['thirst_rem']) == (0, 0, 0, 0), w
    assert 'honger' not in run(game, 'kijk').lower()
    # the envelope is unchanged
    assert json.loads((Path(tmp) / 'p.json').read_text())['version'] == 6

print('needs display: ok')
