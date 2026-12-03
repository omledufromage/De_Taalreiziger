#!/usr/bin/env python3
"""Play the game non-interactively in a throwaway copy, never in the project root.

The game writes its saves to `saves/`, and player error reports (`meld fout`) to `meldingen/`,
next to the launcher it runs from. This tool copies
`terminal.py`, `src/` and `resources/` into a play folder (by default `scratch/play-<name>-<date>/`), pipes
a list of commands into `NO_COLOR=1 python3 terminal.py` there, and writes the transcript next
to it. The project's own `saves/`, `meldingen/` and
`zijkolom/` are never read or written; the game's side file lands in the play folder's own `zijkolom/`
(`--zijkolom` copies it next to the transcript).

Safety: the tool works only in folders it created itself (they hold a `.play-folder` marker with
the project root). Inside the play folder, `terminal.py`, `src/`, `resources/`, `saves/`, `meldingen/`, `zijkolom/`
and `snapshots/` and everything under them must be real files and folders: a symbolic link there, or a
path that resolves outside the play folder or into the project's `saves/` or `meldingen/`, is
refused, and every path is
checked again at the moment the tool deletes, copies, reads or runs it.

Examples:
    python3 tools/play.py --name playtester --fresh -c 'nieuw' -c 'Proef' -c '1' ... -c stop
    python3 tools/play.py --name playtester --slot Proef --commands scratch/scenario1.txt
    printf 'kijk\\nstop\\n' | python3 tools/play.py --name playtester --slot Proef
    python3 tools/play.py --name playtester --snapshot na-aanmaak      # keep the current saves
    python3 tools/play.py --name playtester --restore na-aanmaak --slot Proef -c kijk -c stop
"""

import argparse
from datetime import date, datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for _entry in (ROOT, ROOT / 'src'):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))
from tools.project_copy import PACKAGE_REL, RUNTIME_ITEMS, copy_project

SCRATCH = ROOT / 'scratch'
PROJECT_SAVES = ROOT / 'saves'
PROJECT_REPORTS = ROOT / 'meldingen'
PROJECT_SIDE = ROOT / 'zijkolom'
LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}')
QUIT = {'stop', 'quit', 'exit', 'afsluiten'}
MARKER = '.play-folder'
# What a play folder holds; nothing under these may be a symbolic link.
# 'game' is the stale pre-rename copy in an adopted old play folder: never run, but still checked.
GUARDED = ('terminal.py', *RUNTIME_ITEMS, 'game', 'saves', 'meldingen', 'zijkolom', 'snapshots')


class PlayError(Exception):
    """A request the tool refuses; the message says why."""


def _inside(path, parent):
    return path == parent or parent in path.parents


def play_folder(name='proef', folder=None, day=None):
    """Return the resolved play folder, refusing any place where the real saves could be hit."""
    if folder is None:
        if not LABEL.fullmatch(name):
            raise PlayError(f'invalid --name {name!r}: use letters, digits, _ . -')
        folder = SCRATCH / f'play-{name}-{(day or date.today()).isoformat()}'
    target = Path(folder).expanduser()
    target = (target if target.is_absolute() else Path.cwd() / target).resolve()
    if _inside(ROOT, target):
        raise PlayError(f'refusing to play in {target}: it is the project root or contains it')
    if _inside(target, ROOT) and not (_inside(target, SCRATCH) and target != SCRATCH.resolve()):
        raise PlayError(f'refusing to play in {target}: inside the project, play folders '
                        'belong in a subfolder of scratch/')
    if _inside(target, PROJECT_SAVES.resolve()):
        raise PlayError(f'refusing to play in {target}: it is inside the project saves/')
    if _inside(target, PROJECT_REPORTS.resolve()):
        raise PlayError(f'refusing to play in {target}: it is inside the project meldingen/')
    if _inside(target, PROJECT_SIDE.resolve()):
        raise PlayError(f'refusing to play in {target}: it is inside the project zijkolom/')
    if target.exists() and not target.is_dir():
        raise PlayError(f'refusing to play in {target}: it is not a folder')
    check_tree(target)
    return target


def check_path(folder, path, tree=False):
    """Refuse `path` (inside the play folder) if it, or a folder on the way to it, is a symbolic
    link, if it resolves outside the play folder or into the project's saves/, or (with `tree`)
    if anything under it is a symbolic link. Called at the moment of each delete, copy or run."""
    relative = path.relative_to(folder)
    current = folder
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise PlayError(f'refusing to use {current}: it is a symbolic link (points elsewhere)')
    if path.exists():
        real = path.resolve()
        if real == folder or not _inside(real, folder):
            raise PlayError(f'refusing to use {path}: it resolves outside the play folder')
        if _inside(real, PROJECT_SAVES.resolve()):
            raise PlayError(f'refusing to use {path}: it resolves into the project saves/')
        if _inside(real, PROJECT_REPORTS.resolve()):
            raise PlayError(f'refusing to use {path}: it resolves into the project meldingen/')
        if _inside(real, PROJECT_SIDE.resolve()):
            raise PlayError(f'refusing to use {path}: it resolves into the project zijkolom/')
        if tree and path.is_dir():
            for base, dirs, files in os.walk(path):
                for name in dirs + files:
                    if os.path.islink(os.path.join(base, name)):
                        raise PlayError(f'refusing to use {path}: {Path(base, name)} is a '
                                        'symbolic link (points elsewhere)')
    return path


def check_tree(folder):
    """Check terminal.py, src/, resources/, saves/, meldingen/ and snapshots/ of the play folder and all below them."""
    for name in GUARDED:
        check_path(folder, folder / name, tree=True)


def _legacy_folder(folder, entries):
    """A play folder made by this tool before the marker existed: a direct subfolder of scratch/
    with the tool's SOURCE.txt and only what the tool creates (terminal.py, game/ or src/ and resources/, saves/,
    snapshots/, SOURCE.txt, and .txt transcripts and command lists)."""
    if folder.parent != SCRATCH.resolve() or 'SOURCE.txt' not in {entry.name for entry in entries}:
        return False
    for entry in entries:
        if entry.is_symlink():
            return False
        if entry.name in {'game', *RUNTIME_ITEMS,  # 'game': play folders from before the rename
                           'saves', 'snapshots'}:
            if not entry.is_dir():
                return False
        elif entry.name == 'terminal.py' or entry.suffix == '.txt':
            if not entry.is_file():
                return False
        else:
            return False
    return True


def claim_folder(folder):
    """Make sure the play folder is one this tool created; mark a new or empty one as such.

    A folder with a marker for this project root is accepted. An empty or missing folder is
    created and marked. A legacy play folder in scratch/ (see _legacy_folder) is marked. Any
    other existing folder is refused: it may be another installation with its own saves."""
    marker = folder / MARKER
    if marker.is_symlink() or (marker.exists() and not marker.is_file()):
        raise PlayError(f'refusing to play in {folder}: its {MARKER} is not a plain file')
    if marker.is_file():
        owner = marker.read_text(encoding='utf-8').strip()
        if owner != str(ROOT):
            raise PlayError(f'refusing to play in {folder}: it was made for another project copy '
                            f'({owner!r}, not {str(ROOT)!r})')
        return
    entries = list(folder.iterdir()) if folder.exists() else []
    if entries and not _legacy_folder(folder, entries):
        raise PlayError(f'refusing to play in {folder}: it is not empty and was not created by '
                        f'this tool (no {MARKER}); use a new or empty folder')
    folder.mkdir(parents=True, exist_ok=True)
    marker.write_text(str(ROOT) + '\n', encoding='utf-8')
    if entries:
        print(f'[play] adopted the earlier play folder {folder} (marker written)', file=sys.stderr)


def _write(folder, name, text):
    path = check_path(folder, folder / name)
    path.write_text(text, encoding='utf-8')
    return path


def copy_game(folder):
    """Copy the launcher and game package as the tests do (tests/test_first_run.py)."""
    folder.mkdir(parents=True, exist_ok=True)
    launcher = check_path(folder, folder / 'terminal.py')
    for item in RUNTIME_ITEMS:
        old = check_path(folder, folder / item)
        if old.exists():
            shutil.rmtree(old)
    copy_project(folder, source=ROOT)   # terminal.py and every RUNTIME_ITEMS folder; copytree refuses an existing one
    check_path(folder, launcher)
    _write(folder, 'SOURCE.txt', _source_note())


def _source_note():
    def git(*args):
        try:
            return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True,
                                  text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return 'unknown'
    dirty = git('status', '--short', '--', 'terminal.py', *RUNTIME_ITEMS)
    return (f'Copied {datetime.now().isoformat(timespec="seconds")} from {ROOT}\n'
            f'Commit: {git("rev-parse", "--short", "HEAD")}\n'
            f'Uncommitted changes in terminal.py/{"/".join(RUNTIME_ITEMS)}: {dirty or "none"}\n')


def _snapshot_dir(folder, label):
    if not LABEL.fullmatch(label):
        raise PlayError(f'invalid snapshot label {label!r}: use letters, digits, _ . -')
    return check_path(folder, folder / 'snapshots' / label, tree=True)


def reset_saves(folder):
    saves = check_path(folder, folder / 'saves')
    if saves.exists():
        shutil.rmtree(saves)


def snapshot(folder, label):
    target = _snapshot_dir(folder, label)
    saves = check_path(folder, folder / 'saves', tree=True)
    if target.exists():
        shutil.rmtree(target)
    check_path(folder, target.parent).mkdir(exist_ok=True)
    if saves.exists():
        shutil.copytree(saves, target)
    else:
        target.mkdir()
    return target


def restore(folder, label):
    source = _snapshot_dir(folder, label)
    if not source.is_dir():
        known = ', '.join(snapshots(folder)) or 'none'
        raise PlayError(f'no snapshot {label!r} in {folder} (known: {known})')
    reset_saves(folder)
    shutil.copytree(source, check_path(folder, folder / 'saves'))


def snapshots(folder):
    base = check_path(folder, folder / 'snapshots', tree=True)
    return sorted(path.name for path in base.iterdir() if path.is_dir()) if base.is_dir() else []


def copy_side_file(folder, transcript):
    """Copy the play folder's own side file (written by the game in `<folder>/zijkolom/`) next to the transcript, as
    `<transcript>.zijkolom.json`. Returns the copy, or None when the run wrote none. Reads only the play folder."""
    source = check_path(folder, folder / 'zijkolom' / 'zijkolom.json')
    if not source.is_file():
        return None
    target = check_path(folder, folder / (transcript.stem + '.zijkolom.json'))
    shutil.copyfile(source, target)
    return target


def run_game(folder, commands, args=(), width=80):
    """Run the copied launcher with the commands on stdin; return (exit code, output)."""
    check_tree(folder)
    # The game finds saves/ from the resolved path of its terminal.py: it must be this copy.
    own = folder / PACKAGE_REL / 'terminal.py'
    if own.resolve().parents[len(PACKAGE_REL.parts)] != folder:
        raise PlayError(f'refusing to run in {folder}: its {PACKAGE_REL.as_posix()}/ is not its own copy')
    env = {key: value for key, value in os.environ.items() if not key.startswith('PYTHON')}
    env.update(NO_COLOR='1', COLUMNS=str(width))
    # -E ignores PYTHONPATH and friends, -s the user site: `taalreiziger` must come from the copy.
    result = subprocess.run(
        [sys.executable, '-E', '-s', 'terminal.py', *args], cwd=folder, env=env,
        input=''.join(line + '\n' for line in commands),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return result.returncode, result.stdout


def read_commands(args):
    commands = []
    if args.commands:
        text = sys.stdin.read() if args.commands == '-' else Path(args.commands).read_text(encoding='utf-8')
        commands += [line for line in text.splitlines() if not line.startswith('#')]
    commands += args.command or []
    if not args.commands and not args.command and not sys.stdin.isatty():
        commands += sys.stdin.read().splitlines()
    return commands


def parser():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split('\n\n', 2)[2])
    p.add_argument('--name', default='proef', help='who plays; folder is scratch/play-<name>-<date> (default: proef)')
    p.add_argument('--date', type=date.fromisoformat, help='date in the folder name (default: today)')
    p.add_argument('--folder', help='explicit play folder instead of scratch/play-<name>-<date>')
    p.add_argument('--slot', help='character slot or name to resume (terminal.py --slot)')
    p.add_argument('--list', action='store_true', help='list the characters saved in the play folder')
    p.add_argument('--commands', metavar='FILE', help="file with one command per line ('-' = stdin; lines starting with # are skipped)")
    p.add_argument('-c', '--command', action='append', help='one command (repeatable), after those from --commands')
    p.add_argument('--refresh', action='store_true', help='recopy terminal.py and the code and data folders from the project (keeps the saves)')
    p.add_argument('--fresh', action='store_true', help="delete the play folder's own saves before running")
    p.add_argument('--restore', metavar='LABEL', help="replace the play folder's saves with snapshot LABEL before running")
    p.add_argument('--snapshot', metavar='LABEL', help="copy the play folder's saves to snapshot LABEL after running")
    p.add_argument('--snapshots', action='store_true', help='list the snapshots in the play folder')
    p.add_argument('--transcript', metavar='NAME', help='transcript file name in the play folder (default: transcript-<time>.txt)')
    p.add_argument('--width', type=int, default=80, help='terminal width for the game (default: 80)')
    p.add_argument('--zijkolom', action='store_true', help="copy the play folder's side file (zijkolom/zijkolom.json: the last help page and state) next to the transcript, as <transcript>.zijkolom.json")
    p.add_argument('--quiet', action='store_true', help='print only the transcript path, not the transcript')
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.fresh and args.restore:
            raise PlayError('--fresh and --restore exclude each other')
        folder = play_folder(args.name, args.folder, args.date)
        claim_folder(folder)
        commands = read_commands(args)
        if args.refresh or not (folder / 'terminal.py').is_file() or not all((folder / item).is_dir() for item in RUNTIME_ITEMS):
            copy_game(folder)
            print(f'[play] copied terminal.py and {", ".join(RUNTIME_ITEMS)}/ into {folder}', file=sys.stderr)
        if args.fresh:
            reset_saves(folder)
        if args.restore:
            restore(folder, args.restore)
            print(f'[play] restored snapshot {args.restore}', file=sys.stderr)
        code = 0
        if args.list:
            code, output = run_game(folder, [], ['--list'], args.width)
            print(output, end='')
        elif commands:
            name = args.transcript or f'transcript-{datetime.now():%Y%m%d-%H%M%S}.txt'
            transcript = folder / name
            if transcript.parent != folder or not LABEL.fullmatch(name):
                raise PlayError(f'invalid transcript name {name!r}: a plain file name in the play folder')
            check_path(folder, transcript)
            check_path(folder, folder / (transcript.stem + '.commands.txt'))
            code, output = run_game(folder, commands, ['--slot', args.slot] if args.slot else [], args.width)
            _write(folder, name, output)
            _write(folder, transcript.stem + '.commands.txt', ''.join(line + '\n' for line in commands))
            if args.zijkolom:
                copied = copy_side_file(folder, transcript)
                print(f'[play] side file: {copied}' if copied else '[play] no side file was written', file=sys.stderr)
            if not args.quiet:
                print(output, end='' if output.endswith('\n') else '\n')
            if commands and commands[-1].strip().casefold() not in QUIT:
                print("[play] note: the commands did not end with 'stop'; the game saved at end of input",
                      file=sys.stderr)
            print(f'[play] transcript: {transcript} (exit code {code})')
        elif not (args.snapshot or args.snapshots or args.fresh or args.restore or args.refresh):
            print('[play] no commands given: nothing to run (use -c, --commands or stdin)', file=sys.stderr)
        if args.snapshot:
            print(f'[play] snapshot saved: {snapshot(folder, args.snapshot)}', file=sys.stderr)
        if args.snapshots:
            print('\n'.join(snapshots(folder)) or '[play] no snapshots')
        return code
    except PlayError as error:
        print(f'play.py: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
