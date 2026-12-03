"""The game side of the side column (docs/design/04-verb-help-and-side-column.md, phase 1 part A): the side file, the
pages (`hier`, `ernaast`, the heartbeat), the `zijkolom` commands and the save setting `magicSettings.sidePages`.

The Dutch of the messages is the writer's: the tests compare with what the content gives
for the same key (`CONTENT.text`), never with a literal text. The viewer (part B) is not tested here."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.engine import player_reports, side_column
from taalreiziger.paths import PROJECT_ROOT, SIDE_DIR

CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


def text_of(key, **fields):
    return side_column.CONTENT.text(key, **fields)


TEMP = TemporaryDirectory()
BASE = Path(TEMP.name)
SAVES = BASE / 'saves'
SIDE = BASE / 'zijkolom'
FILE = SIDE / 'zijkolom.json'
PATCH = patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups')
PATCH.start()
check(SIDE_DIR == PROJECT_ROOT / 'zijkolom')


def new_game(slot, **settings):
    save = terminal.fresh()
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def read():
    return json.loads(FILE.read_text(encoding='utf-8'))


def beat(age=0):
    SIDE.mkdir(exist_ok=True)
    heartbeat = SIDE / side_column.HEARTBEAT_NAME
    heartbeat.write_text('')
    when = time.time() - age
    os.utime(heartbeat, (when, when))


def unbeat():
    (SIDE / side_column.HEARTBEAT_NAME).unlink(missing_ok=True)


# --- not enabled: nothing is written, and the pages print as before ------------------------------------------------
side_column.disable()
game = new_game('eerste')
plain = {command: say(game, command) for command in ('help koop', 'woorden', 'handboek lidwoorden', 'getal 12')}
say(game, 'kijk'); say(game, 'oost')
check(not SIDE.exists(), 'Game without main() writes nothing')
check(side_column.update(game) is False and not SIDE.exists())
check(side_column.current_command() is None)
check(say(game, 'zijkolom').strip())                                 # the status works without a window
check(side_column.handle(game, 'iets anders') is False)

# --- the side file: written when enabled, content, only on change ---------------------------------------------------
game = new_game('tweede')
side_column.enable(SIDE)
check(not SIDE.exists(), 'enable alone writes nothing')
check(side_column.update(game) is True)
data = read()
check(data['format'] == 'de-taalreiziger-zijkolom' and data['version'] == 1 and data['state'] == 'running')
check(data['character'] == (game.s['profile'].get('name') or 'tweede') and data['room'] == game.room['name'])
check(data['verbs'] == [] and data['page'] is None)
check(data['verbs_note'] == text_of('verbs_note_later'))
check(isinstance(data['updated'], str) and data['updated'][:4].isdigit())
check(sorted(path.name for path in SIDE.iterdir()) == ['zijkolom.json'], 'no temporary file left')

writes = []
real_write = side_column._write
with patch.object(side_column, '_write', side_effect=lambda payload: writes.append(payload) or real_write(payload)):
    say(game, 'kijk'); say(game, 'kijk')
    check(writes == [], 'an unchanged room writes nothing')
    say(game, 'oost')
    check(len(writes) == 1 and read()['room'] == game.room['name'], 'a new room writes once')
    say(game, 'kijk')
    check(len(writes) == 1)

# atomic: temporary file in the same folder, then os.replace; a failure half-way leaves the old file whole
replaced = []
real_replace = os.replace
with patch('os.replace', side_effect=lambda src, dst: replaced.append((Path(src), Path(dst))) or real_replace(src, dst)):
    say(game, 'west')
ours = [pair for pair in replaced if pair[1] == FILE]
check(len(ours) == 1 and ours[0][0].parent == SIDE and ours[0][0] != FILE, replaced)
before = FILE.read_text(encoding='utf-8')
real_dump = json.dump


def dump_or_fail(payload, handle, **options):
    if Path(handle.name).parent == SIDE:        # only the side file; the game's own save must work
        handle.write('{"half')
        raise OSError(28, 'No space left on device')
    return real_dump(payload, handle, **options)


with patch('json.dump', dump_or_fail):
    say(game, 'oost')
check(FILE.read_text(encoding='utf-8') == before and sorted(p.name for p in SIDE.iterdir()) == ['zijkolom.json'],
      'a failed write leaves the old file and no temporary file')

# an OSError prints nothing and the game continues; retried at the next command; given up after a second failure
game = new_game('derde')
side_column.enable(SIDE)
side_column.update(game)
attempts = []


def replace_or_fail(src, dst):
    if Path(dst) != FILE:       # the game's own save must work
        return real_replace(src, dst)
    attempts.append(dst)
    raise PermissionError(13, 'Permission denied')


with patch('os.replace', replace_or_fail):
    out = say(game, 'oost')
    check(game.room['name'] in out and 'denied' not in out and 'ermission' not in out, out)
    check(len(attempts) == 1)
    say(game, 'west')                                   # retried at the next command
    check(len(attempts) == 2)
    say(game, 'oost'); say(game, 'west')
    check(len(attempts) == 2, 'given up for the session after the second failure', attempts)
status = say(game, 'zijkolom')
check('Permission denied' in status, status)            # `zijkolom` names the reason
side_column.enable(SIDE)
check(side_column.update(game) is True and read()['room'] == game.room['name'])

# the page persists across moves; `zijkolom leeg` clears it
game = new_game('vijfde')
side_column.enable(SIDE)
side_column.update(game)
say(game, 'help koop')
check(read()['page']['command'] == 'help koop')
say(game, 'oost'); say(game, 'oost')
check(read()['page']['command'] == 'help koop' and read()['room'] == game.room['name'], 'moving keeps the page')
say(game, 'zijkolom leeg')
check(read()['page'] is None, 'leeg clears it')
check(say(game, 'zijkolom leeg').strip() == text_of('cleared'))

# state: stopped
side_column.stop()
check(read()['state'] == 'stopped' and read()['room'] == game.room['name'])
size = FILE.stat().st_mtime_ns
side_column.stop()
check(FILE.stat().st_mtime_ns == size, 'stopped once')

# --- main(): enabled by main, stopped on a normal exit, EOF and Ctrl+C ---------------------------------------------
def run_main(inputs, slot):
    save = terminal.fresh()
    terminal.persist(slot, save)
    feed = iter(inputs)

    def fake_input(prompt=''):
        value = next(feed)
        if isinstance(value, BaseException):
            raise value
        return value

    states = []
    with patch.multiple(terminal, SIDE_DIR=SIDE), patch('builtins.input', fake_input), \
            patch.object(sys, 'argv', ['terminal.py', '--slot', slot]), patch.object(terminal, 'confirm_save', lambda: False), \
            redirect_stdout(StringIO()):
        if FILE.exists():
            FILE.unlink()
        original = side_column.update

        def spy(game, state='running'):
            result = original(game, state)
            if FILE.exists():
                states.append(read()['state'])
            return result
        with patch.object(side_column, 'update', spy):
            terminal.main()
    return states


for label, ending in (('quit', 'stop'), ('EOF', EOFError()), ('Ctrl+C', KeyboardInterrupt())):
    states = run_main(['help koop', 'oost', ending], 'main_' + label.replace('+', '').lower())
    check(states and set(states) == {'running'}, label, states)
    data = read()
    check(data['state'] == 'stopped' and data['page']['command'] == 'help koop' and FILE.exists(), label, data['state'])

# --- pages ------------------------------------------------------------------------------------------------------------
game = new_game('zesde')
side_column.enable(SIDE)
side_column.update(game)
unbeat()
for command, kind in (('help koop', 'rows'), ('hulp koop', 'rows'), ('help', 'rows'), ('woorden', 'lines'),
                      ('handboek lidwoorden', 'lines'), ('handboek', 'lines'), ('woordenboek betalen', 'lines'),
                      ('help getallen', 'lines'), ('getallen', 'lines'), ('getal 12', 'lines')):
    out = say(game, command)
    page = read()['page']
    check(page and page['command'] == command and page['kind'] == kind, command, page and page['kind'])
    if kind == 'rows':
        check(page['rows'] and all(isinstance(row, list) and len(row) == 2 and all(isinstance(x, str) for x in row)
                                   for row in page['rows']), command)
    else:
        check(isinstance(page['lines'], list) and all(isinstance(x, str) and '\x1b' not in x for x in page['lines']),
              command)
        check(out.strip() == '\n'.join(page['lines']).strip(), command)
    check('\x1b' not in json.dumps(page))
# a command that is not a page does not touch the page
say(game, 'help koop')
say(game, 'kijk')
check(read()['page']['command'] == 'help koop')
check(player_reports.build(game, terminal.quest_lookup, 'x', 'test', [], [], None)['side_page'] == 'help koop')
side_column._state['page'] = None
check('side_page' not in player_reports.build(game, terminal.quest_lookup, 'x', 'test', [], [], None))

# `hier` (the default): printed in the main window as without the side column, and in the side file
check(side_column.mode_of(game.s) == 'hier')
for command in ('help koop', 'woorden', 'handboek lidwoorden', 'getal 12'):
    check(say(game, command) == plain[command], command)
    check(read()['page']['command'] == command)

# `ernaast` with a live viewer: only the pointer line; the page is in the side file
say(game, 'zijkolom ernaast')
check(game.s['magicSettings']['sidePages'] == 'ernaast')
beat()
for command in ('help koop', 'woorden', 'handboek lidwoorden', 'woordenboek betalen', 'help getallen'):
    out = say(game, command)
    check(out.strip() == text_of('pointer', command=command) and out.count('\n') == 1,
          command, out)
    check(read()['page']['command'] == command)
check(say(game, 'zijkolom ernaast').strip() == text_of('set_ernaast'))
status = say(game, 'zijkolom')           # the status names the mode and the window
check(text_of('mode_ernaast') in status and text_of('window_open') in status, status)
unbeat()
status = say(game, 'zijkolom')
check(text_of('mode_ernaast') in status and text_of('window_closed') in status, status)

# `ernaast` with a stale or missing heartbeat: the page in the main window, and the notice once per session
notice = text_of('not_open_notice')
side_column.enable(SIDE)                    # a new session: the notice has not been shown yet
side_column.update(game)
beat(age=side_column.HEARTBEAT_SECONDS + 5)
check(not side_column.viewer_alive())
out = say(game, 'help koop')
check(out.startswith(plain['help koop'].rstrip('\n')) and out.rstrip('\n').endswith(notice), out[-200:])
out = say(game, 'help koop')
check(notice not in out and out == plain['help koop'], 'the notice is shown once per session')
unbeat()
check(not side_column.viewer_alive() and notice not in say(game, 'getal 12'))
side_column.enable(SIDE)
side_column.update(game)
check(say(game, 'getal 12').rstrip('\n').endswith(notice) and notice not in say(game, 'getal 12'))
beat(age=1)
check(side_column.viewer_alive())
check(say(game, 'getal 12').strip() == text_of('pointer', command='getal 12'))
check(side_column.viewer_alive(now=time.time() + 100) is False)

# back to `hier`
check(say(game, 'zijkolom hier').strip() == text_of('set_hier'))
check(game.s['magicSettings']['sidePages'] == 'hier' and say(game, 'help koop') == plain['help koop'])
check(say(game, 'zijkolom nonsens').strip() == text_of('usage'))

# --- save: the setting ------------------------------------------------------------------------------------------------
save = terminal.fresh()
save['magicSettings'].pop('sidePages', None)
terminal.persist('oud', save)
check(terminal.load('oud')['magicSettings']['sidePages'] == 'hier', 'an old save gets hier')
save['magicSettings']['sidePages'] = 'zijkant'
terminal.persist('slecht', save)
check(terminal.load('slecht')['magicSettings']['sidePages'] == 'hier', 'a bad value is reset')
save['magicSettings']['sidePages'] = ['ernaast']
terminal.persist('lijst', save)
check(terminal.load('lijst')['magicSettings']['sidePages'] == 'hier')
game = new_game('kies')
say(game, 'zijkolom ernaast')
reloaded = terminal.Game('kies')
check(reloaded.s['magicSettings']['sidePages'] == 'ernaast', 'a reload keeps ernaast')
envelope = json.loads((SAVES / 'kies.json').read_text(encoding='utf-8')) if (SAVES / 'kies.json').exists() else None
if envelope is None:
    envelope = json.loads(next(SAVES.glob('kies*')).read_text(encoding='utf-8'))
check(envelope['version'] == 6, 'the save envelope stays version 6')
check(side_column.mode_of({'magicSettings': {'sidePages': 'x'}}) == 'hier' and side_column.mode_of({}) == 'hier')

side_column.disable()
print(f'ok: {CHECKS} checks')
