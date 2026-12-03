"""Player error reports: `meld fout`, `fout`, `report` and `meldingen` (docs/design/01-fout-command.md).

A report is one JSON line appended to `meldingen/fouten.jsonl` next to the launcher. It records
where the player is and what was on screen; it never changes the game state or the save, and
nothing leaves the computer. The anonymous install ID and optional nickname live in
`meldingen/installatie.json`, not in the save.
"""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from collections import deque
from copy import deepcopy
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
import uuid

from taalreiziger.engine import side_column
from taalreiziger.paths import DATA_DIR
from taalreiziger.paths import PROJECT_ROOT
from taalreiziger.quests import quest_system

LAUNCHER = PROJECT_ROOT
RELEASE = json.loads((DATA_DIR / 'world_manifest.json').read_text(encoding='utf8'))['game_release']
SAVE_VERSION = 6
REPORTS_FILE = 'fouten.jsonl'
IDENTITY_FILE = 'installatie.json'
SCREEN_LINES = 40
COMMAND_HISTORY = 10
COMMAND_CAP = 200
TEXT_CAP = 1000
STATE_CAP = 2048
LIST_LAST = 3
LIST_TEXT = 60
NICKNAME_MAX = 30
LIST_COMMANDS = {'meldingen', 'reports'}
# Only these exact command words, followed by whitespace or the end of the input.
REPORT_COMMAND = re.compile(r'(meld\s+fout|fout|report)(?:\s+(.*))?', re.IGNORECASE | re.DOTALL)
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-_]')
CONTROL = re.compile(r'[\x00-\x1f\x7f]+')
HEX_ID = re.compile(r'[0-9a-f]{32}')


class ScreenLog:
    """Pass everything through to the wrapped stream and keep the last lines printed."""

    def __init__(self, stream, size=SCREEN_LINES):
        self._stream = stream
        self._lines = deque(maxlen=size)
        self._partial = ''

    def write(self, text):
        written = self._stream.write(text)
        parts = (self._partial + str(text)).split('\n')
        self._partial = parts.pop()[-4000:]
        self._lines.extend(parts)
        return written

    def flush(self):
        self._stream.flush()

    def lines(self):
        lines = list(self._lines) + ([self._partial] if self._partial else [])
        return [ANSI.sub('', line).replace('\r', '') for line in lines[-self._lines.maxlen:]]

    def __getattr__(self, name):
        return getattr(self._stream, name)


_screen = None


def install_screen_log():
    """Wrap sys.stdout once so reports can include the last lines on screen."""
    global _screen
    if not isinstance(sys.stdout, ScreenLog):
        sys.stdout = ScreenLog(sys.stdout)
    _screen = sys.stdout
    return _screen


def screen_lines():
    return _screen.lines() if _screen is not None else []


def _history(game):
    history = getattr(game, 'report_commands', None)
    if history is None:
        history = game.report_commands = deque(maxlen=COMMAND_HISTORY)
    return history


def _reason(error):
    """The OS message for an OSError; the error itself for anything else (a ValueError has none)."""
    return (error.strerror if isinstance(error, OSError) else None) or error


def _clean(text):
    return CONTROL.sub(' ', text).strip()


def intercept(game, raw, folder, lookup):
    """Handle the report commands; remember every command typed. False: not a report command."""
    stripped = raw.strip()
    history = _history(game)
    earlier = list(history)
    if stripped:
        history.append(_clean(stripped)[:COMMAND_CAP])
    words = stripped.split()
    if not words:
        return False
    first = words[0].casefold()
    if len(words) == 1 and first == 'meld':
        print(CONTENT.text('meld_hint'))
        return True
    if first in LIST_COMMANDS:
        if len(words) == 1:
            show_list(folder)
            return True
        if words[1].casefold() == 'naam':
            nickname(folder, stripped.split(None, 2)[2] if len(words) > 2 else '')
            return True
        return False
    match = REPORT_COMMAND.fullmatch(stripped)
    if not match:
        return False
    form = ' '.join(match.group(1).casefold().split())
    report(game, folder, lookup, form, match.group(2) or '', earlier)
    return True


def report(game, folder, lookup, form, text, commands):
    screen = screen_lines()
    text = _clean(text)
    if len(text) <= 1:
        try:
            text = _clean(input(CONTENT.text('ask_text') + ' '))
        except (EOFError, KeyboardInterrupt):
            print()
            text = ''
    if len(text) <= 1:
        print(CONTENT.text('cancelled'))
        return
    truncated = len(text) > TEXT_CAP
    text = text[:TEXT_CAP]
    identity, damaged = read_identity(folder)
    try:
        if identity is None and not damaged:
            identity = write_identity(folder, new_identity())
        record = build(game, lookup, form, text, screen, commands, identity)
        append(folder / REPORTS_FILE, record)
    except (OSError, ValueError) as error:
        print(CONTENT.text('write_failed', error=_reason(error)))
        return
    count = len(read_reports(folder / REPORTS_FILE))
    if truncated:
        print(CONTENT.text('truncated'))
    print(CONTENT.text('saved', count=count))
    print(CONTENT.text('saved_privacy'))
    if damaged:
        print(CONTENT.text('identity_damaged', path=(folder / IDENTITY_FILE).resolve()))
    elif count == 1 and not identity.get('nickname'):
        print(CONTENT.text('nickname_tip'))


def build(game, lookup, form, text, screen, commands, identity):
    save = deepcopy(game.s)
    room = game.room
    clock = save.get('worldClock') or {}
    tracked = save.get('trackedQuest')
    record = {
        'id': uuid.uuid4().hex,
        'created': datetime.now().astimezone().isoformat(timespec='seconds'),
        'install_id': identity['install_id'] if identity else None,
        'nickname': identity.get('nickname') if identity else None,
        'release': RELEASE,
        'commit': read_commit(LAUNCHER),
        'save_version': SAVE_VERSION,
        'room_id': room['id'],
        'room_name': room['name'],
        'area': room.get('area'),
        'clock': {'day': clock.get('day'), 'minute': clock.get('minute')},
        'quest': quest_summary(save, tracked, lookup) if tracked else None,
        'quest_state': capped(quest_record(save, tracked)) if tracked else None,
        'screen': list(screen)[-SCREEN_LINES:],
        'commands': list(commands)[-COMMAND_HISTORY:],
        'text': text,
        'form': form,
    }
    if side_page := side_column.current_command():     # a report about a page in the side window stays traceable
        record['side_page'] = side_page
    return record


def quest_summary(save, qid, lookup):
    # Works on a copy: quest_system.done/progress initialise missing foundation records.
    try:
        return {'id': qid, 'label': quest_system.label(qid, lookup),
                'progress': quest_system.progress(save, qid), 'done': quest_system.done(save, qid)}
    except Exception as error:  # a broken quest state is exactly what a report may be about
        return {'id': qid, 'label': None, 'progress': None, 'done': None,
                'error': type(error).__name__}


def quest_record(save, qid):
    """The tracked quest's own state record as stored in the save (a copy), or None."""
    try:
        f = save.get('foundation') or {}
        if qid.startswith('case:'):
            return f.get('narrative_cases', {}).get(qid[5:])
        if qid.startswith('lesson:'):
            key = qid[7:]
            if key == 'dossier':
                return f.get('museum_dossier')
            store = 'institution_tasks' if key in quest_system.institution_tasks.TASKS else 'regional_tasks'
            return f.get(store, {}).get(key)
        if qid in quest_system.LOCAL_QUESTS:
            return quest_system.LOCAL_QUESTS[qid].state(save)
        if qid == quest_system.coastal_dispatch.KEY:
            return quest_system.coastal_dispatch.state(save)
        if qid == quest_system.CONTRACT_ID:
            return f.get('quest_state')
    except Exception as error:
        return {'error': type(error).__name__}
    return None


def capped(value):
    """The value itself if its JSON fits in 2 KB, else its JSON text cut to 2 KB."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text.encode('utf-8')) <= STATE_CAP:
        return value
    return text.encode('utf-8')[:STATE_CAP].decode('utf-8', 'ignore')


def read_commit(root):
    """The checked-out commit, read from .git without running git; None without a repository."""
    try:
        git = Path(root) / '.git'
        if git.is_file():
            line = git.read_text(encoding='utf-8').strip()
            if not line.startswith('gitdir:'):
                return None
            git = (Path(root) / line[7:].strip()).resolve()
        head = (git / 'HEAD').read_text(encoding='utf-8').strip()
        if not head.startswith('ref:'):
            return head if re.fullmatch(r'[0-9a-f]{40,64}', head) else None
        ref = head[4:].strip()
        common = git
        if (git / 'commondir').is_file():
            common = (git / (git / 'commondir').read_text(encoding='utf-8').strip()).resolve()
        for base in dict.fromkeys((git, common)):
            path = base / ref
            if path.is_file():
                value = path.read_text(encoding='utf-8').strip()
                return value if re.fullmatch(r'[0-9a-f]{40,64}', value) else None
        for base in dict.fromkeys((git, common)):
            packed = base / 'packed-refs'
            if packed.is_file():
                for line in packed.read_text(encoding='utf-8').splitlines():
                    sha, _, name = line.partition(' ')
                    if name == ref and re.fullmatch(r'[0-9a-f]{40,64}', sha):
                        return sha
    except (OSError, UnicodeDecodeError):
        return None
    return None


def append(path, record):
    path.parent.mkdir(exist_ok=True)
    # Encode before opening: a text that cannot be encoded (a lone surrogate) must leave no
    # empty or partial line behind.
    line = json.dumps(record, ensure_ascii=False) + '\n'
    line.encode('utf-8')
    with open(path, 'a', encoding='utf-8') as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def read_reports(path):
    """The valid report objects in one .jsonl file; malformed lines are skipped."""
    try:
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return []
    reports = []
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            reports.append(record)
    return reports


def new_identity():
    return {'install_id': uuid.uuid4().hex, 'nickname': None,
            'created': datetime.now().astimezone().isoformat(timespec='seconds')}


def read_identity(folder):
    """(identity, damaged). A missing file is (None, False); an unusable one (None, True)."""
    path = folder / IDENTITY_FILE
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, NotADirectoryError):
        return None, False
    except (OSError, ValueError):
        return None, True
    if (not isinstance(data, dict) or not isinstance(data.get('install_id'), str)
            or not HEX_ID.fullmatch(data['install_id'])
            or not (data.get('nickname') is None or isinstance(data['nickname'], str))):
        return None, True
    return data, False


def write_identity(folder, identity):
    """Write installatie.json atomically (temporary file in the same folder, then replace)."""
    data = json.dumps(identity, ensure_ascii=False, indent=2) + '\n'
    data.encode('utf-8')  # fail before any file exists
    folder.mkdir(exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix='.installatie-', suffix='.tmp')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, folder / IDENTITY_FILE)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return identity


def valid_nickname(text):
    name = ' '.join(unicodedata.normalize('NFC', text).split())
    if not 1 <= len(name) <= NICKNAME_MAX:
        return None
    if not all(char.isalnum() or char in ' -_' for char in name):
        return None
    return name


def nickname(folder, argument):
    identity, damaged = read_identity(folder)
    argument = argument.strip()
    if not argument:
        name = identity.get('nickname') if identity else None
        print(CONTENT.text('list_nickname', nickname=name) if name else CONTENT.text('list_nickname_none'))
        return
    if damaged:
        print(CONTENT.text('identity_damaged', path=(folder / IDENTITY_FILE).resolve()))
        return
    if argument.casefold() == 'wis':
        name = None
    else:
        name = valid_nickname(argument)
        if name is None:
            print(CONTENT.text('nickname_invalid'))
            return
    try:
        if identity is None:
            if name is None:
                print(CONTENT.text('nickname_removed'))
                return
            identity = new_identity()
        write_identity(folder, {**identity, 'nickname': name})
    except (OSError, ValueError) as error:
        print(CONTENT.text('write_failed', error=_reason(error)))
        return
    print(CONTENT.text('nickname_set', nickname=name) if name else CONTENT.text('nickname_removed'))


def show_list(folder):
    path = (folder / REPORTS_FILE).resolve()
    reports = read_reports(path)
    identity, damaged = read_identity(folder)
    if not reports:
        print(CONTENT.text('list_empty'))
    elif len(reports) == 1:
        print(CONTENT.text('list_header_one', path=path))
    else:
        print(CONTENT.text('list_header', count=len(reports), path=path))
    if damaged:
        print(CONTENT.text('identity_damaged', path=(folder / IDENTITY_FILE).resolve()))
    elif identity and identity.get('nickname'):
        print(CONTENT.text('list_nickname', nickname=identity['nickname']))
    else:
        print(CONTENT.text('list_nickname_none'))
    for record in reports[-LIST_LAST:]:
        created = str(record.get('created') or '')
        print(CONTENT.text('list_line', date=created[:16].replace('T', ' '),
                           room=record.get('room_name') or record.get('room_id') or '?',
                           text=str(record.get('text') or '')[:LIST_TEXT]))
