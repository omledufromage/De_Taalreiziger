#!/usr/bin/env python3
"""Read and triage the players' error reports (`meld fout`); docs/design/01-fout-command.md §5.

Reports are read from meldingen/*.jsonl (this computer's) and meldingen/ontvangen/*.jsonl
(files friends sent). Duplicate report IDs are shown once; a malformed line is skipped with a
warning. The triage is kept in quality/player_reports.json: per report ID only the status, the
date, the room and quest IDs, the lead's own summary and a TODO number. It never holds the
player's text, nickname, install ID, screen or commands. A report without an entry is `new`.

Examples:
    python3 tools/player_reports.py list
    python3 tools/player_reports.py list --status new --since 2026-12-01 --from Tom
    python3 tools/player_reports.py show 3adb876a
    python3 tools/player_reports.py status 3adb876a accepted --note "de/het error at the baker" --todo 41
    python3 tools/player_reports.py brief 3adb876a d563ba1d
"""

import argparse
from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, DATA_DIR, PROJECT_ROOT
from taalreiziger.engine.player_reports import ANSI, CONTROL  # the rule the game uses when it writes
REPORTS = ROOT / 'meldingen'
TRIAGE = ROOT / 'quality' / 'player_reports.json'
STATUSES = ('new', 'accepted', 'fixed', 'rejected')
SOURCE_DIRS = tuple(path.relative_to(PROJECT_ROOT).as_posix() for path in (
    DATA_DIR, CONTENT_DIR, PACKAGE_DIR / 'quests', PACKAGE_DIR / 'story', PACKAGE_DIR / 'engine', PACKAGE_DIR / 'language'))
SOURCE_LIMIT = 4  # files listed per ID
BRIEF_SCREEN = 15


class ToolError(Exception):
    """A request the tool refuses; the message says why."""


def report_files(folder):
    folder = Path(folder)
    return sorted(folder.glob('*.jsonl')) + sorted((folder / 'ontvangen').glob('*.jsonl'))


def load_reports(folder, warn=None):
    """All reports, first occurrence of each ID kept, in file order. Bad lines are skipped."""
    warn = warn or (lambda message: print(f'warning: {message}', file=sys.stderr))
    seen = {}
    for path in report_files(folder):
        try:
            lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
        except OSError as error:
            warn(f'{path}: cannot be read ({error.strerror or error})')
            continue
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                warn(f'{path}:{number}: not valid JSON, skipped')
                continue
            if not isinstance(record, dict) or not isinstance(record.get('id'), str) or not record['id']:
                warn(f'{path}:{number}: not a report (no id), skipped')
                continue
            seen.setdefault(record['id'], record)
    return list(seen.values())


def load_triage(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {'reports': {}}
    except (OSError, ValueError) as error:
        raise ToolError(f'{path} cannot be read: {error}') from error
    if not isinstance(data, dict) or not isinstance(data.get('reports'), dict):
        raise ToolError(f'{path} is not a triage file (no "reports" object)')
    return data


def save_triage(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.player_reports-', suffix='.tmp')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write('\n')
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def status_of(report, triage):
    return triage['reports'].get(report['id'], {}).get('status', 'new')


def clean(value):
    """A player string as safe text: no ANSI sequences, control characters become spaces."""
    return CONTROL.sub(' ', ANSI.sub('', str(value))).strip()


def sanitise(value):
    """`clean` applied to every string inside a report (any field can come from another computer)."""
    if isinstance(value, str):
        return clean(value)
    if isinstance(value, list):
        return [sanitise(item) for item in value]
    if isinstance(value, dict):
        return {clean(key): sanitise(item) for key, item in value.items()}
    return value


def who(report):
    if report.get('nickname'):
        return clean(report['nickname'])
    if report.get('install_id'):
        return clean(report['install_id'])[:8]
    return '?'


def quest_id(report):
    quest = report.get('quest')
    return quest.get('id') if isinstance(quest, dict) else None


def matches_from(report, value):
    value = value.casefold()
    nickname = str(report.get('nickname') or '').casefold()
    install = str(report.get('install_id') or '').casefold()
    return nickname == value or (bool(install) and install.startswith(value))


def select(reports, triage, status=None, since=None, sender=None):
    chosen = []
    for report in reports:
        if status and status_of(report, triage) != status:
            continue
        if since and str(report.get('created') or '')[:10] < since.isoformat():
            continue
        if sender and not matches_from(report, sender):
            continue
        chosen.append(report)
    return chosen


def find(reports, wanted):
    """The report whose ID is `wanted` or starts with it (unique prefix)."""
    exact = [report for report in reports if report['id'] == wanted]
    found = exact or [report for report in reports if report['id'].startswith(wanted)]
    if not found:
        raise ToolError(f'no report with ID {wanted!r}')
    if len(found) > 1:
        raise ToolError(f'ID prefix {wanted!r} matches {len(found)} reports; give more characters')
    return found[0]


def format_list(reports, triage):
    if not reports:
        return 'No reports.'
    reports = [sanitise(report) for report in reports]
    groups = {}
    for report in reports:
        quest = quest_id(report) or '(no tracked quest)'
        groups.setdefault(quest, {}).setdefault(report.get('room_id') or '(no room)', []).append(report)
    lines = [f'{len(reports)} report(s)']
    for quest in sorted(groups):
        rooms = groups[quest]
        lines.append('')
        lines.append(f'Quest {quest} ({sum(len(r) for r in rooms.values())})')
        for room in sorted(rooms):
            items = rooms[room]
            name = items[0].get('room_name') or ''
            lines.append(f'  Room {room} {name} ({len(items)})'.rstrip())
            for report in sorted(items, key=lambda r: str(r.get('created') or '')):
                created = str(report.get('created') or '')[:16].replace('T', ' ')
                lines.append(f'    {report["id"][:8]} {created} {who(report)} [{status_of(report, triage)}] '
                             f'{clean(report.get("text", ""))}')
    return '\n'.join(lines)


def format_show(report, triage):
    report = sanitise(report)
    entry = triage['reports'].get(report['id'], {})
    quest = report.get('quest') if isinstance(report.get('quest'), dict) else {}
    lines = [f'Report {report["id"]}',
             f'  created:   {report.get("created")}',
             f'  from:      {who(report)} (install {clean(report.get("install_id"))}, '
             f'nickname {clean(report.get("nickname"))})',
             f'  status:    {entry.get("status", "new")}'
             + (f' (TODO {entry["todo"]})' if entry.get('todo') is not None else '')
             + (f' - {entry["summary"]}' if entry.get('summary') else ''),
             f'  form:      {report.get("form")}',
             f'  release:   {report.get("release")}',
             f'  commit:    {report.get("commit")} (save version {report.get("save_version")})',
             f'  room:      {report.get("room_id")} {report.get("room_name")} (area {report.get("area")})',
             f'  clock:     {report.get("clock")}',
             f'  quest:     {quest.get("id")} {quest.get("label") or ""} {quest.get("progress") or ""}'
             + (' [done]' if quest.get('done') else '') if quest else '  quest:     none',
             f'  state:     {json.dumps(report.get("quest_state"), ensure_ascii=False)}',
             '', 'Text:', f'  {clean(report.get("text", ""))}',
             '', 'Commands (oldest first):']
    lines += [f'  {clean(command)}' for command in report.get('commands') or []]
    lines += ['', 'Screen (last lines before the report):']
    lines += [f'  | {clean(line)}' for line in report.get('screen') or []]
    return '\n'.join(lines)


def source_files(terms, root=ROOT):
    """Files under the game's source folders that mention an ID in quotes, a few per ID."""
    paths = [path for folder in SOURCE_DIRS for path in sorted((root / folder).rglob('*'))
             if path.suffix in {'.json', '.py'} and '__pycache__' not in path.parts]
    texts = {}
    found = []
    for term in dict.fromkeys(term for term in terms if term):
        needles = (f'"{term}"', f"'{term}'")
        hits = 0
        for path in paths:
            if path not in texts:
                try:
                    texts[path] = path.read_text(encoding='utf-8')
                except (OSError, UnicodeDecodeError):
                    texts[path] = ''
            if any(needle in texts[path] for needle in needles):
                name = path.relative_to(root).as_posix()
                if name not in found:
                    found.append(name)
                hits += 1
                if hits >= SOURCE_LIMIT:
                    break
    return found


def format_brief(report, root=ROOT):
    report = sanitise(report)
    quest = report.get('quest') if isinstance(report.get('quest'), dict) else None
    terms = [report.get('room_id')]
    if quest and quest.get('id'):
        qid = quest['id']
        terms.append(qid)
        if ':' in qid:
            terms.append(qid.split(':', 1)[1])
    lines = [f'### Player report {report["id"][:8]} ({str(report.get("created") or "")[:10]})', '',
             f'- Room: `{report.get("room_id")}` ({report.get("room_name")}, area {report.get("area")})',
             f'- Quest: `{quest["id"]}` {quest.get("label") or ""} {quest.get("progress") or ""}'.rstrip()
             if quest else '- Quest: none tracked',
             f'- Release / commit: {report.get("release")} / {report.get("commit")}',
             f'- Form: `{report.get("form")}`; report ID `{report["id"]}`']
    files = source_files(terms, root)
    lines.append('- Source files to look at: ' + (', '.join(f'`{path}`' for path in files) or 'none found'))
    lines += ['', 'Player text:', '', '> ' + clean(report.get('text', '')), '',
              'Screen (last lines before the report):', '', '```']
    screen = [clean(line) for line in report.get('screen') or [] if clean(line)]
    lines += screen[-BRIEF_SCREEN:]
    lines += ['```', '', 'Last commands: ' + ', '.join(f'`{clean(c)}`' for c in report.get('commands') or [])]
    return '\n'.join(lines)


def set_status(reports, triage_path, wanted, status, note=None, todo=None):
    report = find(reports, wanted)
    triage = load_triage(triage_path)
    entry = dict(triage['reports'].get(report['id'], {}))
    entry.update(status=status, updated=date.today().isoformat(),
                 room_id=report.get('room_id'), quest_id=quest_id(report))
    entry.setdefault('summary', None)
    entry.setdefault('todo', None)
    if note is not None:
        entry['summary'] = note
    if todo is not None:
        entry['todo'] = todo
    triage['reports'][report['id']] = entry
    save_triage(triage_path, triage)
    return report['id'], entry


def parser():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split('\n\n', 1)[1])
    p.add_argument('--reports', default=str(REPORTS), help='folder with the .jsonl files (default: meldingen/)')
    p.add_argument('--triage', default=str(TRIAGE), help='triage file (default: quality/player_reports.json)')
    sub = p.add_subparsers(dest='command', required=True)
    listing = sub.add_parser('list', help='reports grouped by tracked quest, then room')
    listing.add_argument('--status', choices=STATUSES)
    listing.add_argument('--since', type=date.fromisoformat, metavar='DATE', help='YYYY-MM-DD')
    listing.add_argument('--from', dest='sender', metavar='NICKNAME_OR_ID',
                         help='nickname (exact, any case) or start of the install ID')
    show = sub.add_parser('show', help='one report in full')
    show.add_argument('id')
    status = sub.add_parser('status', help='record the triage of one report')
    status.add_argument('id')
    status.add_argument('status', choices=STATUSES)
    status.add_argument('--note', help="the lead's own short summary (no player text)")
    status.add_argument('--todo', type=int, help='TODO.md item number')
    brief = sub.add_parser('brief', help='Markdown block for a TODO item or a brief')
    brief.add_argument('ids', nargs='+')
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        reports = load_reports(args.reports)
        if args.command == 'list':
            triage = load_triage(args.triage)
            print(format_list(select(reports, triage, args.status, args.since, args.sender), triage))
        elif args.command == 'show':
            print(format_show(find(reports, args.id), load_triage(args.triage)))
        elif args.command == 'status':
            full, entry = set_status(reports, args.triage, args.id, args.status, args.note, args.todo)
            print(f'{full}: {entry["status"]} (written to {args.triage})')
        elif args.command == 'brief':
            print('\n\n'.join(format_brief(find(reports, wanted)) for wanted in args.ids))
        return 0
    except ToolError as error:
        print(f'player_reports.py: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
