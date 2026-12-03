"""tools/play.py: play in a throwaway copy, snapshots, refusals, symlink and foreign-folder safety.

Everything runs in a fake project root built in a temporary folder: a copy of tools/play.py,
terminal.py, src/ and resources/, with a dummy saves/ and meldingen/ holding dummy files. The tool copy is
run (and imported) from there, so the project's real saves/ and meldingen/ are never opened,
listed or touched.
"""
from datetime import date
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

REAL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REAL_ROOT)); sys.path.insert(0, str(REAL_ROOT / 'src'))
from tools.project_copy import copy_project


def build_fake_root(base):
    root = base / 'root'
    (root / 'tools').mkdir(parents=True)
    for name in ('play.py', 'project_copy.py'):   # play.py imports its sibling helper
        shutil.copy2(REAL_ROOT / 'tools' / name, root / 'tools' / name)
    copy_project(root, source=REAL_ROOT)
    (root / 'saves' / 'backups').mkdir(parents=True)
    (root / 'saves' / 'Echt.json').write_text('{"dummy": "echt"}\n', encoding='utf-8')
    (root / 'saves' / 'backups' / 'b1.json').write_text('{"dummy": "backup"}\n', encoding='utf-8')
    (root / 'meldingen').mkdir()
    (root / 'meldingen' / 'fouten.jsonl').write_text('{"id": "dummy"}\n', encoding='utf-8')
    (root / 'zijkolom').mkdir()
    (root / 'zijkolom' / 'zijkolom.json').write_text('{"dummy": "zijkolom van het project"}\n', encoding='utf-8')
    (root / 'scratch').mkdir()
    return root


def tree_state(path):
    """Every entry under a dummy folder with its kind and content (dummy data only)."""
    return sorted((str(entry.relative_to(path)), entry.is_symlink(), entry.is_dir(),
                   None if entry.is_dir() or entry.is_symlink() else entry.read_bytes())
                  for entry in path.rglob('*'))


def load_tool(root):
    spec = importlib.util.spec_from_file_location('fake_play_tool', root / 'tools' / 'play.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def refused(result, *words):
    assert result.returncode == 2 and 'play.py:' in result.stderr, result
    for word in words:
        assert word in result.stderr, (word, result)


with TemporaryDirectory() as temp:
    temp = Path(temp).resolve()
    ROOT = build_fake_root(temp)
    SAVES = ROOT / 'saves'
    TOOL = ROOT / 'tools' / 'play.py'
    REPORTS = ROOT / 'meldingen'
    SIDE = ROOT / 'zijkolom'
    side_before = tree_state(SIDE)
    saves_before = tree_state(SAVES)
    reports_before = tree_state(REPORTS)
    code_before = sorted(str(p.relative_to(ROOT / 'src')) for p in (ROOT / 'src').rglob('*'))
    tool = load_tool(ROOT)
    PlayError, play_folder = tool.PlayError, tool.play_folder

    def play(*args, stdin=''):
        return subprocess.run([sys.executable, str(TOOL), *args], cwd=ROOT, input=stdin,
                              capture_output=True, text=True,
                              env={**os.environ, 'PYTHONPATH': str(ROOT)})

    def expect_error(call, *words):
        try:
            call()
        except PlayError as error:
            for word in words:
                assert word in str(error), (word, error)
        else:
            raise AssertionError(f'no refusal from {call}')

    # Folder naming and refusals: the root, its parents, other project folders, scratch/ itself.
    assert play_folder('tester', day=date(2026, 12, 1)) == ROOT / 'scratch' / 'play-tester-2026-12-01'
    for bad in (ROOT, ROOT.parent, ROOT / 'src', ROOT / 'src' / 'taalreiziger', ROOT / 'resources', ROOT / 'saves', ROOT / 'saves' / 'x', ROOT / 'scratch',
                ROOT / 'meldingen', ROOT / 'meldingen' / 'x',
                ROOT / 'scratch' / '..', ROOT / 'tools' / '..' / 'scratch' / '..'):
        expect_error(lambda: play_folder(folder=bad), 'refusing')
    for name in ('../x', 'a/b', '', '.hidden'):
        expect_error(lambda: play_folder(name))
    for bad in ('.', str(ROOT), 'src'):
        refused(play('--folder', bad, '-c', 'kijk', '-c', 'stop'), 'refusing')
    assert not (ROOT / 'src' / 'saves').exists() and not (ROOT / 'src' / 'src').exists()

    # A symlinked saves/ in a new folder is refused before anything runs.
    linked = temp / 'linked'
    linked.mkdir()
    (linked / 'saves').symlink_to(temp / 'elsewhere', target_is_directory=True)
    refused(play('--folder', str(linked), '-c', 'stop'), 'symbolic link')
    assert not (linked / 'src').exists() and not (linked / tool.MARKER).exists()

    # Nothing to run: the copy is made and marked, no transcript is written.
    folder = temp / 'play'
    result = play('--folder', str(folder))
    assert result.returncode == 0 and 'nothing to run' in result.stderr, result
    assert (folder / 'terminal.py').is_file() and (folder / 'src' / 'taalreiziger' / 'terminal.py').is_file()
    assert 'Commit:' in (folder / 'SOURCE.txt').read_text(encoding='utf-8')
    assert (folder / tool.MARKER).read_text(encoding='utf-8').strip() == str(ROOT)
    assert not list(folder.glob('transcript*'))

    # Create a character with commands from a file; the transcript and the commands are kept.
    commands = temp / 'create.txt'
    commands.write_text('# create a character\nnieuw\nProef\n1\nmens\nontdekkingsreiziger\nkijk\nstop\n',
                        encoding='utf-8')
    result = play('--folder', str(folder), '--commands', str(commands), '--transcript', 'create.txt')
    assert result.returncode == 0, result
    transcript = (folder / 'create.txt').read_text(encoding='utf-8')
    assert 'Personage aangemaakt: Proef' in transcript and transcript in result.stdout
    assert '# create' not in (folder / 'create.commands.txt').read_text(encoding='utf-8')
    assert f'transcript: {folder / "create.txt"}' in result.stdout
    saved = sorted(path.name for path in (folder / 'saves').glob('slot_*.json'))
    assert len(saved) == 1
    assert '\x1b[' not in transcript  # NO_COLOR is set

    # Snapshot, play on from stdin with --slot, then restore the snapshot.
    result = play('--folder', str(folder), '--snapshot', 'begin')
    assert result.returncode == 0 and (folder / 'snapshots' / 'begin' / saved[0]).is_file(), result
    snap = (folder / 'snapshots' / 'begin' / saved[0]).read_bytes()
    result = play('--folder', str(folder), '--slot', 'Proef', '--quiet', '--transcript', 'walk.txt',
                  stdin='oost\nstop\n')
    assert result.returncode == 0 and 'Personage' not in result.stdout, result
    assert 'walk.txt' in result.stdout
    assert (folder / 'saves' / saved[0]).read_bytes() != snap
    result = play('--folder', str(folder), '--snapshots')
    assert result.stdout.split() == ['begin'], result
    result = play('--folder', str(folder), '--restore', 'begin')
    assert result.returncode == 0 and (folder / 'saves' / saved[0]).read_bytes() == snap, result
    result = play('--folder', str(folder), '--restore', 'missing')
    refused(result, 'no snapshot', 'begin')
    for bad in ('../x', 'a/b'):
        refused(play('--folder', str(folder), '--snapshot', bad), 'invalid snapshot')
    result = play('--folder', str(folder), '--transcript', '../out.txt', '-c', 'stop')
    assert result.returncode == 2 and not (folder.parent / 'out.txt').exists(), result

    # --list shows the copy's characters; a refresh keeps the saves; --fresh removes them.
    result = play('--folder', str(folder), '--list')
    assert 'Proef (' in result.stdout, result
    (folder / 'src' / 'taalreiziger' / 'marker.txt').write_text('old copy', encoding='utf-8')
    result = play('--folder', str(folder), '--refresh')
    assert result.returncode == 0 and not (folder / 'src' / 'taalreiziger' / 'marker.txt').exists(), result
    assert (folder / 'saves' / saved[0]).read_bytes() == snap
    result = play('--folder', str(folder), '--fresh', '--slot', 'Proef', '-c', 'stop')
    assert result.returncode != 0 and not list((folder / 'saves').glob('slot_*.json')), result
    assert (folder / 'snapshots' / 'begin' / saved[0]).read_bytes() == snap
    refused(play('--folder', str(folder), '--fresh', '--restore', 'begin'), 'exclude')

    # The copy's own game package is used even when PYTHONPATH points at the project.
    result = play('--folder', str(folder), '--restore', 'begin', '--slot', 'Proef', '-c', 'stop')
    assert result.returncode == 0 and 'Voortgang opgeslagen' in result.stdout, result
    assert (folder / 'saves' / saved[0]).read_bytes() != snap  # saved in the copy
    assert tree_state(SAVES) == saves_before

    # An error report (meld fout) made in the copy goes to the copy's meldingen/.
    result = play('--folder', str(folder), '--slot', 'Proef', '-c', 'meld fout Testmelding', '-c', 'stop')
    assert result.returncode == 0, result
    assert 'Testmelding' in (folder / 'meldingen' / 'fouten.jsonl').read_text(encoding='utf-8')
    assert (folder / 'meldingen' / 'installatie.json').is_file()
    assert tree_state(REPORTS) == reports_before

    # The side file: a play run writes the play folder's own zijkolom/zijkolom.json, never the project's; --zijkolom
    # copies it next to the transcript; a symlinked zijkolom/ (or one resolving into the project's) is refused.
    result = play('--folder', str(folder), '--slot', 'Proef', '--zijkolom', '--transcript', 'side.txt',
                  '-c', 'help koop', '-c', 'stop')
    assert result.returncode == 0 and 'side file:' in result.stderr, result
    own = json.loads((folder / 'zijkolom' / 'zijkolom.json').read_text(encoding='utf-8'))
    assert own['format'] == 'de-taalreiziger-zijkolom' and own['state'] == 'stopped' and own['page']['command'] == 'help koop'
    assert json.loads((folder / 'side.zijkolom.json').read_text(encoding='utf-8')) == own
    assert tree_state(SIDE) == side_before
    result = play('--folder', str(folder), '--slot', 'Proef', '--transcript', 'plain.txt', '-c', 'stop')
    assert not (folder / 'plain.zijkolom.json').exists()          # without --zijkolom: no copy
    assert tree_state(SIDE) == side_before
    assert 'zijkolom' in tool.GUARDED
    swap_in_link_side = lambda: ((folder / 'zijkolom').rename(folder / 'zijkolom.real'),
                                 (folder / 'zijkolom').symlink_to(SIDE, target_is_directory=True))
    swap_in_link_side()
    for args in (('--slot', 'Proef', '-c', 'kijk', '-c', 'stop'), ('--list',), ('--refresh',), ('--zijkolom', '-c', 'stop')):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    expect_error(lambda: tool.copy_side_file(folder, folder / 'x.txt'), 'symbolic link')
    (folder / 'zijkolom').unlink()
    (folder / 'zijkolom.real').rename(folder / 'zijkolom')
    expect_error(lambda: tool.check_path(SIDE.parent, SIDE / 'zijkolom.json'), 'project zijkolom/')
    expect_error(lambda: play_folder(folder=SIDE), 'refusing')
    assert tree_state(SIDE) == side_before

    # CR1-1: src/ or terminal.py linked to the project (review D1, D2), or a link anywhere below.
    def swap_in_link(name, target, is_dir):
        os.rename(folder / name, folder / (name + '.real'))
        (folder / name).symlink_to(target, target_is_directory=is_dir)

    def swap_back(name):
        (folder / name).unlink()
        os.rename(folder / (name + '.real'), folder / name)

    run_args = ('--slot', 'Proef', '-c', 'kijk', '-c', 'stop')
    swap_in_link('src', ROOT / 'src', True)
    for args in (run_args, ('--list',), ('--refresh',), ('--fresh',), ('--snapshots',)):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    expect_error(lambda: tool.copy_game(folder), 'symbolic link')  # refuses, does not skip or crash
    assert (folder / 'src').is_symlink()
    swap_back('src')
    swap_in_link('terminal.py', ROOT / 'terminal.py', False)
    for args in (run_args, ('--list',), ('--refresh',)):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    expect_error(lambda: tool.copy_game(folder), 'symbolic link')
    assert (ROOT / 'terminal.py').read_bytes() == (REAL_ROOT / 'terminal.py').read_bytes()
    swap_back('terminal.py')
    inner = folder / 'src' / 'taalreiziger' / 'terminal.py'
    os.rename(inner, inner.with_name('terminal.py.real'))
    inner.symlink_to(ROOT / 'src' / 'taalreiziger' / 'terminal.py')
    refused(play('--folder', str(folder), *run_args), 'symbolic link')
    expect_error(lambda: tool.run_game(folder, ['stop']), 'symbolic link')
    inner.unlink()
    os.rename(inner.with_name('terminal.py.real'), inner)
    swap_in_link('saves', SAVES, True)
    for args in (run_args, ('--fresh',), ('--snapshot', 'x')):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    expect_error(lambda: tool.reset_saves(folder), 'symbolic link')
    swap_back('saves')
    swap_in_link('meldingen', REPORTS, True)
    for args in (run_args, ('--list',), ('--fresh',)):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    swap_back('meldingen')
    (folder / 'meldingen' / 'link.jsonl').symlink_to(REPORTS / 'fouten.jsonl')
    refused(play('--folder', str(folder), *run_args), 'symbolic link')
    (folder / 'meldingen' / 'link.jsonl').unlink()
    assert tree_state(REPORTS) == reports_before
    (folder / 'saves' / 'link.json').symlink_to(SAVES / 'Echt.json')
    refused(play('--folder', str(folder), '--snapshot', 'x'), 'symbolic link')
    expect_error(lambda: tool.snapshot(folder, 'x'), 'symbolic link')
    (folder / 'saves' / 'link.json').unlink()
    assert tree_state(SAVES) == saves_before

    # CR1-2: snapshots/ linked to the project saves (review D3), or links inside snapshots/.
    swap_in_link('snapshots', SAVES, True)
    for args in (('--snapshot', 'backups'), ('--snapshots',), ('--restore', 'backups')):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    for call in (lambda: tool.snapshot(folder, 'backups'), lambda: tool.snapshots(folder),
                 lambda: tool.restore(folder, 'backups')):
        expect_error(call, 'symbolic link')
    swap_back('snapshots')
    (folder / 'snapshots' / 'backups').symlink_to(SAVES / 'backups', target_is_directory=True)
    for args in (('--snapshot', 'backups'), ('--restore', 'backups'), ('--snapshots',)):
        refused(play('--folder', str(folder), *args), 'symbolic link')
    expect_error(lambda: tool.snapshot(folder, 'backups'), 'symbolic link')
    (folder / 'snapshots' / 'backups').unlink()
    (folder / 'snapshots' / 'begin' / 'stolen.json').symlink_to(SAVES / 'Echt.json')
    refused(play('--folder', str(folder), '--restore', 'begin'), 'symbolic link')
    expect_error(lambda: tool.restore(folder, 'begin'), 'symbolic link')
    (folder / 'snapshots' / 'begin' / 'stolen.json').unlink()
    # A transcript name that is an existing link is not written through.
    (folder / 'out.txt').symlink_to(SAVES / 'Echt.json')
    refused(play('--folder', str(folder), '--transcript', 'out.txt', *run_args), 'symbolic link')
    (folder / 'out.txt').unlink()
    # check_path also refuses a path that resolves into the project saves/ (moment-of-use check).
    expect_error(lambda: tool.check_path(SAVES.parent, SAVES / 'Echt.json'), 'project saves/')
    expect_error(lambda: tool.check_path(REPORTS, REPORTS / 'fouten.jsonl'), 'project meldingen/')
    assert tree_state(SAVES) == saves_before
    result = play('--folder', str(folder), '--snapshots')  # the folder is still usable
    assert result.returncode == 0 and result.stdout.split() == ['begin'], result

    # CR1-3: an existing non-empty folder the tool did not create is refused (review D4).
    other = temp / 'other'
    (other / 'saves').mkdir(parents=True)
    (other / 'src').mkdir()
    (other / 'saves' / 'old.json').write_text('{"own": "save"}\n', encoding='utf-8')
    (other / 'src' / 'notes.txt').write_text('notes', encoding='utf-8')
    (other / 'terminal.py').write_text('# another installation\n', encoding='utf-8')
    other_before = tree_state(other)
    for args in (('--fresh',), ('--refresh',), ('--restore', 'x'), ('--snapshot', 'x'), run_args,
                 ('--list',)):
        refused(play('--folder', str(other), *args), 'not empty', tool.MARKER)
    assert tree_state(other) == other_before
    # A marker made for another project copy, or a marker that is a link, is refused too.
    (other / tool.MARKER).write_text('/some/other/root\n', encoding='utf-8')
    refused(play('--folder', str(other), '--fresh'), 'another project copy')
    (other / tool.MARKER).unlink()
    (other / tool.MARKER).symlink_to(folder / tool.MARKER)
    refused(play('--folder', str(other), '--fresh'), 'not a plain file')
    (other / tool.MARKER).unlink()
    assert tree_state(other) == other_before
    # An existing empty folder is accepted and marked.
    empty = temp / 'empty'
    empty.mkdir()
    result = play('--folder', str(empty), '--snapshots')
    assert result.returncode == 0 and (empty / tool.MARKER).is_file(), result

    # Earlier play folders in scratch/ (no marker): adopted only if they hold the tool's
    # SOURCE.txt and nothing but what the tool creates; anything else must be recreated.
    legacy = ROOT / 'scratch' / 'play-old-2026-12-01'
    legacy.mkdir()
    for name in ('terminal.py', 'src', 'resources', 'saves', 'snapshots', 'SOURCE.txt', 't1.txt', 't1.commands.txt'):
        source = folder / name
        if source.is_dir():
            shutil.copytree(source, legacy / name)
        else:
            shutil.copy2(source if source.exists() else folder / 'create.txt', legacy / name)
    (legacy / 'game').mkdir()   # a folder from before the rename still holds an (unused) game/
    hand_made = ROOT / 'scratch' / 'play-hand-2026-12-01'
    shutil.copytree(legacy, hand_made)
    (hand_made / 'base_fresh.json').write_text('{}', encoding='utf-8')
    no_source = ROOT / 'scratch' / 'play-nosource-2026-12-01'
    shutil.copytree(legacy, no_source)
    (no_source / 'SOURCE.txt').unlink()
    outside = temp / 'play-old-2026-12-01'
    shutil.copytree(legacy, outside)
    nested = ROOT / 'scratch' / 'sub' / 'play-old-2026-12-01'
    shutil.copytree(legacy, nested)
    for bad in (hand_made, no_source, outside, nested):
        before = tree_state(bad)
        refused(play('--folder', str(bad), '--fresh'), 'not empty')
        assert tree_state(bad) == before, bad
    linked_legacy = ROOT / 'scratch' / 'play-linked-2026-12-01'
    shutil.copytree(legacy, linked_legacy, ignore=shutil.ignore_patterns('src'))
    (linked_legacy / 'src').symlink_to(ROOT / 'src', target_is_directory=True)
    refused(play('--folder', str(linked_legacy), *run_args), 'symbolic link')
    assert not (linked_legacy / tool.MARKER).exists()
    # CR1-3: a link inside the stale game/ copy of an old play folder is refused too.
    stale_game = ROOT / 'scratch' / 'play-stalegame-2026-12-01'
    shutil.copytree(legacy, stale_game)
    (stale_game / 'game').mkdir(exist_ok=True)
    (stale_game / 'game' / 'link.json').symlink_to(SAVES / 'Echt.json')
    refused(play('--folder', str(stale_game), *run_args), 'symbolic link')
    assert not (stale_game / tool.MARKER).exists()
    result = play('--folder', str(legacy), '--slot', 'Proef', '-c', 'kijk', '-c', 'stop')
    assert result.returncode == 0 and 'adopted' in result.stderr, result
    assert (legacy / tool.MARKER).read_text(encoding='utf-8').strip() == str(ROOT)
    result = play('--folder', str(legacy), '--snapshots')
    assert result.returncode == 0 and 'adopted' not in result.stderr, result

    # The fake project's saves/ and src/ are untouched by all of the above.
    assert tree_state(SAVES) == saves_before
    assert tree_state(REPORTS) == reports_before
    assert tree_state(SIDE) == side_before
    assert sorted(str(p.relative_to(ROOT / 'src')) for p in (ROOT / 'src').rglob('*')) == code_before

print('PASS play tool: copy, commands, transcript, snapshots, refusals, symlink and foreign-folder '
      'safety; fake project saves and meldingen untouched')
