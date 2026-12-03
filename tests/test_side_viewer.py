"""The side-column viewer and its launchers (docs/design/04, phase 1 part B; spec 7.4 to 7.8 and 9.4).

The side file and the terminal size are faked. The viewer's Dutch is the writer's:
the tests take messages from `side_viewer.messages()`, never from literals."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import launcher, terminal_colors
from taalreiziger.engine import side_column, side_viewer
from taalreiziger.engine.side_viewer import Viewer
from tools.project_copy import copy_project

SAY = side_viewer.messages()
CHECKS = 0


def flat(text):
    return ' '.join(text.split())


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


ROWS = [['Koop', 'Buy'], ['', ''], ['  koop <ding>: je koopt iets in een winkel van de handelaar daar', '  koop <thing>: you buy something in a shop from the trader there']]
PAGE_ROWS = {'command': 'help koop', 'kind': 'rows', 'rows': ROWS}
PAGE_LINES = {'command': 'woorden', 'kind': 'lines', 'lines': ['Woorden:', '    een heel lang woord ' * 6, '', 'einde']}


def payload(**changes):
    data = {'format': 'de-taalreiziger-zijkolom', 'version': 1, 'state': 'running', 'character': 'Marcio',
            'room': 'De karavaanhalte', 'updated': '2026-12-03T14:02:11', 'verbs': [], 'verbs_note': None,
            'page': PAGE_ROWS}
    data.update(changes)
    return data


class Window:
    """A fake terminal: its width can change, its output is collected."""
    encoding = 'utf-8'

    def __init__(self, width=100, tty=False):
        self.width, self.tty, self.buffer = width, tty, io.StringIO()

    def write(self, text):
        return self.buffer.write(text)

    def flush(self):
        pass

    def isatty(self):
        return self.tty

    def take(self):
        value = self.buffer.getvalue()
        self.buffer.seek(0); self.buffer.truncate()
        return value


with TemporaryDirectory() as temp:
    BASE = Path(temp)
    SIDE = BASE / 'zijkolom'
    FILE = SIDE / side_column.FILE_NAME
    counter = [0]

    def put(data=None, raw=None):
        SIDE.mkdir(exist_ok=True)
        counter[0] += 1
        temp_file = SIDE / '.t'
        temp_file.write_text(raw if raw is not None else json.dumps(data if data is not None else payload(), ensure_ascii=False),
                             encoding='utf-8')
        os.replace(temp_file, FILE)
        stamp = 1_800_000_000 + counter[0]          # distinct mtimes, whatever the file system's resolution
        os.utime(FILE, (stamp, stamp))

    def viewer(width=100, tty=False, term='xterm', directory=SIDE):
        window = Window(width, tty)
        return Viewer(directory, out=window, size=lambda: window.width, is_tty=tty, term=term), window

    # --- no side file: waiting; the folder is made for the heartbeat -------------------------------------------------
    v, w = viewer()
    check(v.poll() and flat(w.take()) == flat(SAY['waiting']()))
    check(not v.poll() and w.take() == '', 'nothing changed: no redraw')
    v.beat()
    check((SIDE / side_column.HEARTBEAT_NAME).is_file())

    # --- running: two columns at 100, stacked at 60, too narrow at 29 --------------------------------------------------
    put()
    check(v.poll())
    out = w.take()
    check('\x1b' not in out and '=====' in out, 'non-TTY: no escape codes, a separator between redraws')
    check(SAY['header'](character='Marcio', room='De karavaanhalte') in out and 'help koop' in out)
    check(SAY['footer'](time='14:02') in out, out)
    check('│' in out and 'Koop' in out and 'Buy' in out, 'two columns at 100')
    check(max(len(line) for line in out.splitlines()) <= 100)
    w.width = 60
    check(v.poll())
    out = w.take()
    check('│' not in out and 'Koop' in out and 'Buy' in out, 'stacked at 60')
    check(max(len(line) for line in out.splitlines()) <= 60, [line for line in out.splitlines() if len(line) > 60])
    check(out.index('Koop') < out.index('Buy'))
    check('=====' in out, 'a redraw after a resize')
    w.width = 29
    check(v.poll())
    check(w.take().strip().splitlines()[-1] == SAY['too_narrow']())
    check(not v.poll())
    w.width = 30
    check(v.poll() and SAY['too_narrow']() not in w.take(), '30 columns is enough')
    w.width = 100

    # --- a page of lines is wrapped, keeping its indentation ----------------------------------------------------------
    put(payload(page=PAGE_LINES))
    w.width = 40
    v.poll()
    out = w.take()
    long_lines = [line for line in out.splitlines() if 'heel lang' in line]
    check(len(long_lines) >= 3 and all(line.startswith('    ') and not line.startswith('     ') and len(line) <= 40 for line in long_lines), long_lines)
    check('einde' in out and '\n\n' in out, 'blank lines kept')
    w.width = 100

    # --- verbs and the verbs note ----------------------------------------------------------------------------------
    put(payload(verbs=[{'inf': 'vergelijken', 'en': 'to compare', 'line': 'vergelijkt · vergeleek · heeft vergeleken', 'flags': []}]))
    v.poll()
    out = w.take()
    check(SAY['verbs_heading']() in out and 'vergelijken (to compare)' in out and '  vergelijkt' in out, out)
    check(out.index('Koop') < out.index(SAY['verbs_heading']()) < out.index(SAY['footer'](time='14:02')), 'verbs after the page')
    put(payload(verbs_note='Geen werkwoorden hier.'))
    v.poll()
    check('Geen werkwoorden hier.' in w.take())
    put(payload(page=None))
    v.poll()
    out = w.take()
    check('help koop' not in out and SAY['footer'](time='14:02') in out)

    # --- stopped keeps the last content, with its own header line -----------------------------------------------------
    put(payload(state='stopped'))
    v.poll()
    out = w.take()
    check(flat(SAY['stopped']()) in flat(out) and 'Marcio' in out)
    put(payload(state='running'))
    v.poll()
    check(flat(SAY['stopped']()) not in flat(w.take()))

    # --- invalid JSON keeps the previous screen; after 10 failed polls one message; it recovers ------------------------------
    put(payload())
    v.poll(); w.take()
    put(raw='{"format": "de-taalr')
    for _ in range(9):
        check(not v.poll() and w.take() == '', 'previous screen stays')
    check(v.poll())
    out = w.take()
    check(SAY['header'](character='Marcio', room='De karavaanhalte') in out and 'cannot be read' in out.lower() or
          SAY['unreadable'](reason='x').split('x')[0].strip() in out, out)
    for _ in range(5):
        check(not v.poll() and w.take() == '', 'the message is shown once')
    put(payload(room='Nieuwe plek'))
    check(v.poll())
    out = w.take()
    check('Nieuwe plek' in out and SAY['unreadable'](reason='x').split('x')[0].strip() not in out)
    put(raw='[1, 2]')                       # valid JSON, not a side file
    check(not v.poll())
    put(payload(room='Nieuwe plek'))
    v.poll(); w.take()

    # --- a newer version -------------------------------------------------------------------------------------------
    put(payload(version=2, anything='new'))
    v.poll()
    check(flat(SAY['newer']()) in flat(w.take()))
    put(payload())
    v.poll()
    check(flat(SAY['newer']()) not in flat(w.take()))

    # --- no change, no redraw; the file vanishing shows the waiting message -----------------------------------------
    check(not v.poll())
    FILE.unlink()
    check(v.poll() and flat(SAY['waiting']()) in flat(w.take()))
    check(not v.poll())

    # --- TTY: clear codes, colour and bold; NO_COLOR and a dumb terminal ----------------------------------------------
    put()
    class FakeStdout:
        def isatty(self):
            return True
    with patch.object(sys, 'stdout', FakeStdout()), patch.dict(os.environ, {}, clear=False):
        os.environ.pop('NO_COLOR', None)
        v, w = viewer(tty=True)
        v.poll()
        out = w.take()
        check(out.startswith('\x1b[H\x1b[2J') and '\x1b[3J' not in out, 'clears, never the scrollback')
        check('\x1b[1m' in out, 'headings are bold on a TTY')
        check('=====' not in out)
        v.window = None
        v.poll()
        check(w.take().startswith('\x1b[H\x1b[2J'), 'every redraw clears')
        os.environ['NO_COLOR'] = '1'
        v, w = viewer(tty=True)
        v.poll()
        out = w.take()
        check(out.startswith('\x1b[H\x1b[2J') and '\x1b[1m' not in out and '\x1b[0m' not in out, 'NO_COLOR: clears, no styling')
        v, w = viewer(tty=True, term='dumb')
        v.poll()
        check('\x1b' not in w.take(), 'dumb terminal: no escape codes')
    # not a TTY: no styling even when NO_COLOR is unset
    v, w = viewer()
    v.poll()
    check('\x1b' not in w.take())

    # --- an output that cannot encode the box characters gets ASCII ----------------------------------------------------
    window = Window(100)
    window.encoding = 'ascii'
    v = Viewer(SIDE, out=window, size=lambda: 100, is_tty=False)
    v.poll()
    out = window.take()
    check(all(ord(char) < 128 for char in out) and '─' not in out and '|' in out, out)

    # --- heartbeat: touched, seen by the game, removed on exit ---------------------------------------------------------
    for item in SIDE.iterdir():
        item.unlink()
    side_column.enable(SIDE)
    try:
        check(not side_column.viewer_alive())
        v, w = viewer()
        v.beat()
        check(side_column.viewer_alive(), 'the game sees a fresh heartbeat')
        beat_file = SIDE / side_column.HEARTBEAT_NAME
        old = time.time() - side_column.HEARTBEAT_SECONDS - 1
        os.utime(beat_file, (old, old))
        check(not side_column.viewer_alive(), 'a stale heartbeat counts as not running')
        v.beat()
        check(side_column.viewer_alive())
        v.close()
        check(not beat_file.exists() and not side_column.viewer_alive())
        v.close()               # twice is fine
    finally:
        side_column.disable()

    # --- main(): beats about every 2 s, redraws, Ctrl+C removes the heartbeat and exits 0 -----------------------------
    put()
    clock = [1000.0]
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds
        if len(sleeps) == 9:
            raise KeyboardInterrupt

    touches = []
    real_beat = Viewer.beat

    def spy_beat(self):
        touches.append(clock[0])
        real_beat(self)
        self.last_beat = clock[0]

    window = Window(100)
    real_init = Viewer.__init__

    def fake_init(self, directory=None, out=None, size=None, clock=None, is_tty=None, term=None):
        real_init(self, SIDE, out=window, size=lambda: 100, clock=lambda: globals()['clock'][0], is_tty=False, term='xterm')

    with patch.object(side_viewer.time, 'sleep', fake_sleep), patch.object(Viewer, 'beat', spy_beat), \
            patch.object(Viewer, '__init__', fake_init):
        code = side_viewer.main([])
    check(code == 0 and not (SIDE / side_column.HEARTBEAT_NAME).exists(), 'exit 0, heartbeat removed')
    check(sleeps == [side_viewer.POLL_SECONDS] * 9 and 3 <= len(touches) <= 4, (sleeps, touches))
    check(all(later - earlier <= side_viewer.BEAT_SECONDS + 1e-9 for earlier, later in zip(touches, touches[1:])))
    check(window.take().count('Marcio') >= 1)
    check(side_viewer.BEAT_SECONDS * 3 <= side_column.HEARTBEAT_SECONDS + 1e-9 or side_viewer.BEAT_SECONDS < side_column.HEARTBEAT_SECONDS)

    # --- launcher: `zijkolom` never imports the game; --slot and --list are the game's, unchanged ----------------------------
    COPY = BASE / 'copy'
    copy_project(COPY, source=ROOT)
    (COPY / 'zijkolom').mkdir()
    (COPY / 'zijkolom' / 'zijkolom.json').write_text(json.dumps(payload()), encoding='utf-8')
    driver = BASE / 'driver.py'
    driver.write_text('''
import runpy, sys, time
sys.path.insert(0, sys.argv[1] + '/src')
import taalreiziger.engine.side_viewer as viewer
def stop(_):
    raise KeyboardInterrupt
viewer.time.sleep = stop
sys.argv = [sys.argv[1] + '/terminal.py', 'zijkolom']
code = 'no exit'
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
except SystemExit as error:
    code = error.code
loaded = sorted(name for name in sys.modules if name == 'taalreiziger.terminal' or name == 'taalreiziger.world')
print('RESULT', code, loaded)
''', encoding='utf-8')
    env = {key: value for key, value in os.environ.items() if not key.startswith('PYTHON')}
    env['NO_COLOR'] = '1'
    result = subprocess.run([sys.executable, '-E', '-s', str(driver), str(COPY)], cwd=COPY, env=env, capture_output=True,
                            text=True, stdin=subprocess.DEVNULL)
    check(result.returncode == 0 and 'RESULT 0 []' in result.stdout, result)
    check('Marcio' in result.stdout and not (COPY / 'zijkolom' / side_column.HEARTBEAT_NAME).exists(), result.stdout)
    check(launcher.COMMAND == 'zijkolom')
    with patch.object(side_viewer, 'main', lambda argv: 'viewer'), redirect_stdout(io.StringIO()):
        check(launcher.main(['zijkolom']) == 'viewer')
    MODULE_RUN = "import sys, runpy; sys.path.insert(0, 'src'); sys.argv = ['taalreiziger', 'zijkolom']; runpy.run_module('taalreiziger', run_name='__main__')"   # python3 -m taalreiziger zijkolom
    # a real process: SIGINT ends it with code 0 and the heartbeat is gone; `python3 -m taalreiziger zijkolom` too
    for command in (['terminal.py', 'zijkolom'], ['-c', MODULE_RUN]):
        process = subprocess.Popen([sys.executable, '-E', '-s', *command], cwd=COPY, env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
        heartbeat = COPY / 'zijkolom' / side_column.HEARTBEAT_NAME
        for _ in range(100):
            if heartbeat.exists():
                break
            time.sleep(0.1)
        check(heartbeat.exists(), command)
        time.sleep(0.8)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=15)
        check(process.returncode == 0 and 'Marcio' in out and 'Traceback' not in err and not heartbeat.exists(),
              command, process.returncode, err)
    process = subprocess.Popen([sys.executable, '-E', '-s', 'terminal.py', 'zijkolom'], cwd=COPY, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
    heartbeat = COPY / 'zijkolom' / side_column.HEARTBEAT_NAME
    for _ in range(100):
        if heartbeat.exists():
            break
        time.sleep(0.1)
    process.send_signal(signal.SIGTERM)             # closing the window
    process.communicate(timeout=15)
    check(process.returncode == 0 and not heartbeat.exists(), process.returncode)

    # the game's own arguments are unchanged: --list prints nothing for an empty folder; an unknown --slot is a usage error
    run = lambda *args: subprocess.run([sys.executable, '-E', '-s', 'terminal.py', *args], cwd=COPY, env=env,
                                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    result = run('--list')
    check(result.returncode == 0 and result.stdout.strip() == '', result)
    result = run('--slot', 'bestaat-niet')
    check(result.returncode == 2 and 'usage' in result.stderr, result)
    result = run('--help')
    check(result.returncode == 0 and '--slot' in result.stdout and '--list' in result.stdout and 'zijkolom' in result.stdout, result.stdout)
    check(not (COPY / 'saves' / 'x').exists())

print(f'PASS side viewer: {CHECKS} checks (render at 100/60/29 columns, states, TTY and NO_COLOR, heartbeat, launchers)')
