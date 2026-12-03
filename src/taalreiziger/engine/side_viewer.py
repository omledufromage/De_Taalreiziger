"""The side-column viewer (docs/design/04-verb-help-and-side-column.md, sections 7.4 to 7.8): `taalreiziger zijkolom`.

A second window that shows `zijkolom/zijkolom.json`, which the game writes (engine/side_column.py): the last help page and
(from phase 2) the room's less common verbs. It imports no world data, so it starts at once, and it never writes anything
but the heartbeat file `zijkolom/kijker`, which the game reads to see that a viewer is open.

- `Viewer.poll()` looks at the side file and the window size and redraws when something changed (every 0.5 s).
- `Viewer.beat()` touches the heartbeat (every 2 s); `Viewer.close()` removes it.
- `main()` is the loop; Ctrl+C, SIGTERM and SIGHUP end it cleanly with exit code 0.
"""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time
from textwrap import wrap

from taalreiziger import help_loader, terminal_colors
from taalreiziger.engine.side_column import FILE_NAME, HEARTBEAT_NAME
from taalreiziger.paths import SIDE_DIR

POLL_SECONDS = 0.5
BEAT_SECONDS = 2
MIN_WIDTH = 30
TWO_COLUMNS = 88            # help_loader.render switches at this width
FAILED_POLLS = 10
FORMAT = 'de-taalreiziger-zijkolom'
VERSION = 1                 # the side-file version this viewer knows
SEPARATOR = '====='


def messages():
    """Every text the viewer shows, by key: `header`, `waiting`, `stopped`, `too_narrow`, `unreadable`, `newer`,
    `verbs_heading`, `footer`, `no_page`."""
    return {
        'header': lambda **f: CONTENT.text('header', character=f['character'], room=f['room']),
        'waiting': lambda: CONTENT.text('waiting'),
        'stopped': lambda: CONTENT.text('stopped'),
        'too_narrow': lambda: CONTENT.text('too_narrow'),
        'unreadable': lambda **f: CONTENT.text('unreadable', reason=f['reason']),
        'newer': lambda: CONTENT.text('newer'),
        'verbs_heading': lambda: CONTENT.text('verbs_heading'),
        'footer': lambda **f: CONTENT.text('footer', time=f['time']),
        'no_page': lambda: CONTENT.text('no_page'),
    }


class Glyphs:
    """The characters the window uses, with ASCII fallbacks for an output that cannot encode them."""
    FALLBACKS = {'─': '-', '│': '|', '·': '-', '—': '-', '–': '-', '’': "'", '‘': "'", '“': '"', '”': '"', '…': '...',
                 '→': '->'}

    def __init__(self, encoding):
        self.encoding = encoding or 'ascii'

    def encodable(self, char):
        try:
            char.encode(self.encoding)
            return True
        except (UnicodeEncodeError, LookupError):
            return False

    @property
    def rule(self):
        return '─' if self.encodable('─') else '-'

    def fix(self, text):
        """`text` with each character this output cannot show replaced by its ASCII look-alike."""
        for char, plain in self.FALLBACKS.items():
            if char in text and not self.encodable(char):
                text = text.replace(char, plain)
        return text


def wrap_line(line, width):
    """Wrap one line at `width`, keeping its own indentation on every continuation."""
    if len(line) <= width:
        return [line]
    indent = line[:len(line) - len(line.lstrip())]
    indent = indent if len(indent) < width // 2 else ''
    return wrap(line.lstrip(), width, initial_indent=indent, subsequent_indent=indent, break_long_words=True,
                break_on_hyphens=False, drop_whitespace=True) or ['']


def wrap_all(lines, width):
    result = []
    for line in lines:
        result.extend(wrap_line(line, width))
    return result


def page_lines(page, width, glyphs):
    """The lines of a page at `width`: rows through help_loader.render (two columns from 88, else stacked)."""
    if not isinstance(page, dict):
        return []
    if page.get('kind') == 'rows':
        rows = [(str(row[0]), str(row[1])) for row in page.get('rows', ()) if isinstance(row, (list, tuple)) and len(row) == 2]
        text = help_loader.render(rows, width)
        lines = text.split('\n')
        return lines if width >= TWO_COLUMNS else wrap_all(lines, width)
    if page.get('kind') == 'lines':
        return wrap_all([str(line) for line in page.get('lines', ())], width)
    return []


def updated_time(stamp):
    try:
        return datetime.fromisoformat(stamp).strftime('%H:%M')
    except (TypeError, ValueError):
        return str(stamp or '')


def compose(data, width, glyphs, say):
    """The whole screen for `data` (a valid side file) as a list of lines, at `width` (at least MIN_WIDTH)."""
    rule = glyphs.rule * width
    header = say['header'](character=data.get('character') or '', room=data.get('room') or '')
    lines = [terminal_colors.bold(line) for line in wrap_line(header, width)]
    if data.get('state') == 'stopped':
        lines += wrap_line(say['stopped'](), width)
    lines.append(rule)
    page = data.get('page')
    body = page_lines(page, width, glyphs)
    if body:
        lines.append(terminal_colors.bold(str(page.get('command', ''))))
        lines += body
    else:
        lines += wrap_line(say['no_page'](), width)
    verbs = data.get('verbs')
    note = data.get('verbs_note')
    if isinstance(verbs, list) and verbs or note:
        lines.append(rule)
        if isinstance(verbs, list) and verbs:
            lines.append(terminal_colors.bold(say['verbs_heading']()))
            for verb in verbs:
                if not isinstance(verb, dict):
                    continue
                lines += wrap_line(f'  {verb.get("inf", "")} ({verb.get("en", "")})', width)
                if verb.get('line'):
                    lines += wrap_line(f'    {verb["line"]}', width)
        else:
            lines += wrap_line(str(note), width)
    lines.append(rule)
    lines += wrap_line(say['footer'](time=updated_time(data.get('updated'))), width)
    return lines


class Viewer:
    """One viewer on one side folder; `out`, `size`, `clock`, `is_tty` and `term` can be faked in tests."""

    def __init__(self, directory=None, out=None, size=None, clock=time.time, is_tty=None, term=None):
        self.directory = Path(SIDE_DIR if directory is None else directory)
        self.out = out if out is not None else sys.stdout
        self.size = size or (lambda: shutil.get_terminal_size((80, 24)).columns)
        self.clock = clock
        tty = getattr(self.out, 'isatty', lambda: False)() if is_tty is None else is_tty
        env_term = os.environ.get('TERM', '') if term is None else term
        self.clear_screen = bool(tty) and env_term != 'dumb'
        self.use_cls = False        # Windows console without escape codes: clear with `cls`
        self.glyphs = Glyphs(getattr(self.out, 'encoding', None))
        self.say = messages()
        self.signature = None       # (mtime_ns, size) of the side file as last read
        self.window = None          # width as last drawn
        self.data = None            # the last valid side file
        self.newer = False          # that file is from a newer game version
        self.failures = 0
        self.reported = False       # the "cannot be read" line was shown for the current run of failures
        self.drawn = 0
        self.last_beat = None

    # --- heartbeat ---------------------------------------------------------------------------------------------------
    def beat(self):
        try:
            self.directory.mkdir(exist_ok=True)
            (self.directory / HEARTBEAT_NAME).touch()
        except OSError:
            pass            # a failed touch only means the game prints pages in its own window
        self.last_beat = self.clock()

    def close(self):
        try:
            (self.directory / HEARTBEAT_NAME).unlink()
        except OSError:
            pass

    # --- drawing -----------------------------------------------------------------------------------------------------
    def draw(self, lines):
        text = self.glyphs.fix('\n'.join(lines)) + '\n'
        if self.clear_screen and self.use_cls:
            os.system('cls')
        elif self.clear_screen:
            text = clear_codes() + text
        elif self.drawn:
            text = SEPARATOR + '\n' + text
        self.out.write(text)
        self.out.flush()
        self.drawn += 1

    def screen(self, width, extra=None):
        if width < MIN_WIDTH:
            return [self.say['too_narrow']()]
        if self.newer:
            lines = wrap_line(self.say['newer'](), width)
        elif self.data:
            lines = compose(self.data, width, self.glyphs, self.say)
        else:
            lines = wrap_line(self.say['waiting'](), width)
        return lines + (wrap_line(extra, width) if extra else [])

    # --- one poll ----------------------------------------------------------------------------------------------------
    def poll(self):
        """Look at the window and the side file; redraw when either changed. True when something was drawn."""
        width = self.size()
        resized = width != self.window
        try:
            stat = (self.directory / FILE_NAME).stat()
            signature = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            signature = None
        extra = None
        if signature is None:
            if self.drawn and self.data is None and not self.newer and not resized:
                return False
            self.data, self.newer, self.signature = None, False, None
            self.failures, self.reported = 0, False
        else:
            if signature == self.signature and not resized:
                return False
            if signature != self.signature:
                reason = self.read(signature)
                if reason:
                    self.failures += 1
                    shown = self.failures >= FAILED_POLLS and not self.reported
                    self.reported = self.reported or shown
                    if not shown and not (resized and self.drawn):
                        self.window = width
                        return False
                    extra = self.say['unreadable'](reason=reason) if shown else None
                else:
                    self.failures, self.reported = 0, False
        self.window = width
        self.draw(self.screen(width, extra))
        return True

    def read(self, signature):
        """Read the side file. None when good (stored in self); else the reason, and the previous screen stays."""
        try:
            data = json.loads((self.directory / FILE_NAME).read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            self.signature = None       # try again at the next poll, whatever the stat says
            return getattr(error, 'strerror', None) or str(error)
        if not isinstance(data, dict) or data.get('format') != FORMAT or type(data.get('version')) is not int:
            self.signature = None
            return FORMAT
        self.signature = signature
        self.newer = data['version'] > VERSION
        self.data = None if self.newer else data
        return None


def clear_codes():
    return '\x1b[H\x1b[2J'


def enable_virtual_terminal():
    """Windows 10 and later: switch on escape-code handling for the console; False when that fails."""
    if os.name != 'nt':
        return True
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        return bool(kernel.GetConsoleMode(handle, ctypes.byref(mode))
                    and kernel.SetConsoleMode(handle, mode.value | 0x0004))
    except (AttributeError, OSError):
        return False


def main(argv=None):
    """Run until Ctrl+C. Exit code 0; the heartbeat is removed on the way out."""
    viewer = Viewer()
    viewer.use_cls = viewer.clear_screen and not enable_virtual_terminal()
    def stop(*_):
        raise KeyboardInterrupt
    for name in ('SIGTERM', 'SIGHUP'):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    try:
        viewer.beat()
        while True:
            viewer.poll()
            time.sleep(POLL_SECONDS)
            if viewer.clock() - viewer.last_beat >= BEAT_SECONDS:
                viewer.beat()
    except KeyboardInterrupt:
        pass
    finally:
        viewer.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
