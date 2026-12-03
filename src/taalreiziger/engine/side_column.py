"""The game side of the side column (docs/design/04-verb-help-and-side-column.md, sections 6.3 and 7).

A second window (`taalreiziger zijkolom`, part B) shows what this module writes to `zijkolom/zijkolom.json`: the room's
less common verbs (empty until phase 2) and the last help page the player asked for. The game never needs the window.

- `enable(directory)` is called by `main()` only; a `Game` built anywhere else writes nothing.
- `update(game)` runs after every command: it builds the content and writes it, atomically, only when it changed.
- `page(game, command, action)` runs a page command (`help`, `handboek`, ...), keeps what it printed as the side page and
  prints it in the main window or only a pointer line, by the setting `magicSettings.sidePages` and the viewer heartbeat.
- `stop()` writes `state: stopped`. Any `OSError` is swallowed: the player never sees a failed write.
"""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from contextlib import redirect_stdout
from datetime import datetime
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time

from taalreiziger import help_loader

COMMAND = 'zijkolom'
MODES = ('hier', 'ernaast')
DEFAULT_MODE = 'hier'
FILE_NAME = 'zijkolom.json'
HEARTBEAT_NAME = 'kijker'
HEARTBEAT_SECONDS = 6          # the viewer touches the heartbeat every 2 s; older than this counts as not running
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-_]')

_state = {}


def _reset():
    _state.clear()
    _state.update(directory=None, last=None, payload=None, page=None, notified=False, error=None, failures=0, dead=False)


_reset()


def enable(directory):
    """Switch the side file on for this process, in `directory`. Only `main()` calls it."""
    _reset()
    _state['directory'] = Path(directory)


def disable():
    _reset()


def enabled():
    return _state['directory'] is not None


def mode_of(save):
    settings = save.get('magicSettings')
    mode = settings.get('sidePages') if isinstance(settings, dict) else None
    return mode if mode in MODES else DEFAULT_MODE


def viewer_alive(now=None):
    """The viewer touches `kijker` every 2 s: alive when the file exists and is younger than HEARTBEAT_SECONDS."""
    directory = _state['directory']
    if directory is None:
        return False
    try:
        age = (time.time() if now is None else now) - (directory / HEARTBEAT_NAME).stat().st_mtime
    except OSError:
        return False
    return age < HEARTBEAT_SECONDS


def current_command():
    """The command of the page now in the side column, or None (added to a `meld fout` report)."""
    page = _state['page']
    return page['command'] if page else None


# --- content ---------------------------------------------------------------------------------------------------------

def build(game, state='running'):
    """The side content as a dict (without the `updated` stamp)."""
    save = game.s
    profile = save.get('profile') if isinstance(save.get('profile'), dict) else {}
    return {
        'format': 'de-taalreiziger-zijkolom', 'version': 1,
        'state': state,
        'character': profile.get('name') or game.slot,
        'room': game.room['name'],
        # phase 2 fills `verbs` ({inf, en, line, flags}); until then the list is empty, with its note
        'verbs': [],
        'verbs_note': CONTENT.text('verbs_note_later'),
        'page': _state['page'],
    }


def _key(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False)


def _write(payload):
    directory = _state['directory']
    temp = None
    try:
        directory.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=directory, prefix='.zijkolom-', suffix='.tmp',
                                         delete=False) as handle:
            temp = handle.name
            json.dump({**payload, 'updated': datetime.now().isoformat(timespec='seconds')}, handle,
                      ensure_ascii=False, indent=1)
        os.replace(temp, directory / FILE_NAME)
        temp = None
        _state['error'] = None
        _state['failures'] = 0
        return True
    except OSError as error:
        _state['error'] = error.strerror or str(error)
        _state['failures'] += 1
        _state['dead'] = _state['failures'] >= 2     # tried again at the next command; then given up for the session
        return False
    finally:
        if temp is not None:
            try:
                os.unlink(temp)
            except OSError:
                pass


def update(game, state='running'):
    """Build the side content and write it when it differs from what was last written."""
    if not enabled() or _state['dead']:
        return False
    try:
        payload = build(game, state)
    except (KeyError, TypeError, AttributeError):       # no room yet: nothing to show
        return False
    key = _key(payload)
    if key == _state['last']:
        return False
    _state['payload'] = payload
    if _write(payload):
        _state['last'] = key
        return True
    _state['last'] = None
    return False


def stop():
    """Write `state: stopped` once, with the last content (exit, EOF, Ctrl+C)."""
    payload = _state['payload']
    if not enabled() or payload is None or _state['dead'] or payload['state'] == 'stopped':
        return
    payload = {**payload, 'state': 'stopped', 'page': _state['page']}
    _state['payload'] = payload
    if _write(payload):
        _state['last'] = _key(payload)


# --- pages -----------------------------------------------------------------------------------------------------------

def _lines(text):
    lines = ANSI.sub('', text).replace('\r', '').split('\n')
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def page(game, command, action):
    """Run `action` (a command that prints a page) and return its result. When the side column is on and the command
    was handled, what it printed becomes the side page, and goes to the main window as the setting says."""
    if not enabled():
        return action()
    captured = io.StringIO()
    records = []
    previous, help_loader.RECORD = help_loader.RECORD, records
    try:
        with redirect_stdout(captured):
            result = action()
    except BaseException:
        help_loader.RECORD = previous
        print(captured.getvalue(), end='')
        raise
    help_loader.RECORD = previous
    text = captured.getvalue()
    if not result:
        print(text, end='')
        return result
    if len(records) == 1:
        _state['page'] = {'command': command, 'kind': 'rows', 'rows': [list(row) for row in records[0]]}
    else:
        _state['page'] = {'command': command, 'kind': 'lines', 'lines': _lines(text)}
    if mode_of(game.s) == 'ernaast' and viewer_alive():
        print(CONTENT.text('pointer', command=command))
        return result
    print(text, end='')
    if mode_of(game.s) == 'ernaast' and not _state['notified']:
        _state['notified'] = True
        print(CONTENT.text('not_open_notice'))
    return result


# --- the `zijkolom` commands -----------------------------------------------------------------------------------------

def handle(game, command):
    """`zijkolom`, `zijkolom ernaast`, `zijkolom hier`, `zijkolom leeg`. False: not this command."""
    word, _, argument = command.partition(' ')
    if word != COMMAND:
        return False
    argument = argument.strip()
    if not isinstance(game.s.get('magicSettings'), dict):
        game.s['magicSettings'] = {}
    if argument in MODES:
        game.s['magicSettings']['sidePages'] = argument
        game.save()
        if argument == 'ernaast':
            print(CONTENT.text('set_ernaast'))
        else:
            print(CONTENT.text('set_hier'))
    elif argument == 'leeg':
        _state['page'] = None
        print(CONTENT.text('cleared'))
    elif argument:
        print(CONTENT.text('usage'))
    else:
        _status(game)
    return True


def _status(game):
    mode = mode_of(game.s)
    pages = (CONTENT.text('mode_ernaast') if mode == 'ernaast'
             else CONTENT.text('mode_hier'))
    window = (CONTENT.text('window_open') if viewer_alive()
              else CONTENT.text('window_closed'))
    print(CONTENT.text('status', pages=pages, window=window))
    if _state['error']:
        print(CONTENT.text('write_failed',
                            reason=_state['error']))
