#!/usr/bin/env python3
"""Export a clean copy of the game into the public repository's working folder.

    python3 tools/publish.py [--target public] [--dry-run]

Copies the files of the current commit (`git ls-tree -r HEAD`, read with `git cat-file`; symlinks and
submodules are skipped) that match ALLOW_LIST into the target, rewrites the README (developer section: references to files that are
not exported are removed; history section: replaced), writes a LICENSE, a public `.gitignore` and `.publish-commit` (the hash exported), runs a leak
check (file names and contents), and removes from the target every file that is not part of the export.
Kept in the target, never removed: the marker `.publish-target`, `.git` (folder, file or link) and every
other top-level dotfile or dot-folder (`.github/` ...).
Nothing is written when the leak check fails or with --dry-run. It never commits and never creates a
git repository: the lead does that inside the target.

The export is taken from HEAD, not from the working tree or the index: uncommitted changes are not
published (the tool warns when allow-listed files have any).
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MARKER = '.publish-target'
COMMIT_FILE = '.publish-commit'

PUBLIC_GITIGNORE = 'saves/\nmeldingen/\n__pycache__/\n*.pyc\nscratch/\n.DS_Store\n'

# What goes public: tracked files whose path equals an entry, or lies under an entry ending in "/".
# Everything else (.claude/, CLAUDE.md, NOTES.md, TODO.md, COORDINATION.md, REVIEWED.md, ROADMAP.md,
# AGENTS.md, reviews/, quality/, most of docs/ (see ALLOW_LIST), WORK_*.md, V10_0_RELEASE_REPORT.md,
# saves/, scratch/, public/ ...) stays private. EXCLUDE_ALWAYS wins over ALLOW_LIST.
ALLOW_LIST = [
    'terminal.py',
    'pyproject.toml',
    'src/',
    'resources/',
    'tests/',
    'tools/',
    'README.md',
    'LANGUAGE_LEARNING_CHARTER.md',
    'De_Taalreiziger_Quick_Start.txt',
    'legacy/',  # the game and tests read legacy/ (browser generator, Python legacy world data)
    # developer documents: only these files of docs/ (docs/archive/, docs/local/, the FAERUN_*/LEGACY_*
    # plans and docs/WORK_*.md stay private)
    'docs/WORLD_BUILDING_AND_MODULES.md',
    'docs/QUALITY_ASSURANCE.md',
    'docs/POSTWAR_WORLD_REFERENCE.md',
    'docs/GEOGRAPHY_SOURCES.md',
    'docs/ALPHA9_LORE_AND_CITY_FIRST_PLAN.md',
    'docs/LANGUAGE_REFERENCES.md',
    'docs/A2_B1_LANGUAGE_PASS.md',
    'docs/DEVELOPER_GUIDE.md',
    'docs/QUEST_INDEX.md',
    'docs/SILVER_MARCHES_CHECKPOINTS.md',
    'docs/TOLKIEN_SOURCE_POLICY.md',
    'docs/design/ECONOMY.md',
]
EXCLUDE_ALWAYS = [
    '.claude/', 'CLAUDE.md', 'NOTES.md', 'TODO.md', 'COORDINATION.md', 'REVIEWED.md', 'ROADMAP.md',
    'AGENTS.md', 'reviews/', 'quality/',
    'V10_0_RELEASE_REPORT.md', 'saves/', 'scratch/', 'public/',
]
EXCLUDE_GLOBS = ['WORK_*.md', '**/__pycache__/**', '**/*.pyc', '.gitignore']

# Tests that cannot run in the public copy because they still read a private file (checked with docs/
# exported): release_consistency and postwar_cast need AGENTS.md; alpha8_104_rooms,
# alpha9_major_cities_and_lore, quality_records and lore_validation_contracts need quality/reviews.json;
# test_publish.py needs the project's git history.
EXCLUDE_TESTS = [
    'tests/test_release_consistency.py',
    'tests/test_postwar_cast.py',
    'tests/test_alpha8_104_rooms.py',
    'tests/test_alpha9_major_cities_and_lore.py',
    'tests/test_quality_records.py',
    'tests/test_lore_validation_contracts.py',
    'tests/test_publish.py',
]

# Leak patterns are written in pieces so that this file does not trip its own check.
LEAK_PATTERNS = [
    ('u0181' + '410', 'user name'),
    ('/ho' + 'me/', 'home path'),
    ('chatgpt' + '.com', 'chatgpt link'),
    ('onpdf' + '.org', 'unofficial book link'),
    ('pisa' + 'ucer', 'unofficial book link'),
    ('fliph' + 'tml5', 'unofficial book link'),
    ('db4sgowj' + 'qfwig', 'unofficial book link'),
    ('spawning' + 'pool', 'unofficial book link'),
    ('jt' + 'bg', 'unofficial book link'),
    ('/tm' + 'p/claude', 'temporary agent path'),
    ('ku ' + 'leuven', 'institution name'),
    ('ku' + 'leuven', 'institution name'),
    ('anthropic' + '.com', 'vendor address'),
    ('c:\\us' + 'ers', 'Windows user path'),
]
SECRET_PATTERNS = [
    (re.compile(r'\bgh[pousr]' + r'_[A-Za-z0-9]{16,}'), 'GitHub token'),
    (re.compile(r'\bsk' + r'-[A-Za-z0-9_-]{20,}'), 'API key'),
    (re.compile(r'\bAK' + r'IA[0-9A-Z]{16}\b'), 'AWS key'),
    (re.compile(r'BEGIN .*PRI' + r'VATE KEY'), 'private key'),
]
NOREPLY_OK = '@users.noreply.' + 'github.com'
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+')

README_HISTORY_SECTION = """## History

This public repository receives snapshots of the game; the development history is kept privately.
"""

LICENSE_TEXT = """MIT License (source code only)

Copyright (c) 2026 Marcio Reverbel

Permission is hereby granted, free of charge, to any person obtaining a copy of the Python source code
in this repository (the *.py files) and associated documentation files for that code (the "Software"),
to deal in the Software without restriction, including without limitation the rights to use, copy,
modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial
portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT
LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN
NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

What this licence does not cover
--------------------------------
The game's text, its Dutch content (including the JSON files under resources/content/ and resources/data/), the
world material, the quests and the story are NOT covered by this licence; all rights in them are
reserved by their author unless stated otherwise.

Forgotten Realms material belongs to Wizards of the Coast LLC. This is unofficial Fan Content permitted
under the Fan Content Policy; it is not approved or endorsed by Wizards.
"""


class PublishError(Exception):
    pass


def _matches(path, entries):
    return any(path == e or (e.endswith('/') and path.startswith(e)) for e in entries)


def _excluded(path):
    from fnmatch import fnmatch
    if _matches(path, EXCLUDE_ALWAYS) or path in EXCLUDE_TESTS:
        return True
    name = path.rsplit('/', 1)[-1]
    return any(fnmatch(path, g) or fnmatch(name, g) for g in EXCLUDE_GLOBS)


def head_commit(root):
    """The full hash of HEAD; PublishError when the repository has no commit."""
    done = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify', '-q', 'HEAD^{commit}'],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise PublishError('the project has no commit yet (nothing to export)')
    return done.stdout.strip()


def select_files(root):
    """Files of HEAD that are allowed and not excluded: {POSIX path relative to root: blob id}.
    Symbolic links (mode 120000) and submodules (160000) are skipped."""
    out = subprocess.run(['git', '-C', str(root), 'ls-tree', '-r', '-z', 'HEAD'],
                         capture_output=True, check=True).stdout
    chosen = {}
    for raw in out.split(b'\0'):
        if not raw:
            continue
        meta, _, name = raw.partition(b'\t')
        mode, kind, sha = meta.decode('ascii').split()
        path = name.decode('utf-8')
        if kind != 'blob' or mode not in ('100644', '100755'):
            continue
        if _matches(path, ALLOW_LIST) and not _excluded(path):
            chosen[path] = sha
    return chosen


def read_blobs(root, shas):
    """{blob id: bytes} for the given ids, from HEAD's object database."""
    shas = sorted(set(shas))
    done = subprocess.run(['git', '-C', str(root), 'cat-file', '--batch'], input=''.join(s + '\n' for s in shas).encode(),
                          capture_output=True, check=True).stdout
    blobs, pos = {}, 0
    for sha in shas:
        end = done.index(b'\n', pos)
        header = done[pos:end].split()
        if len(header) != 3 or header[1] != b'blob':
            raise PublishError(f'cannot read object {sha}')
        size = int(header[2])
        blobs[sha] = done[end + 1:end + 1 + size]
        pos = end + 1 + size + 1
    return blobs


def uncommitted(root):
    """Allow-listed, non-excluded tracked paths that differ between HEAD and the index or working tree."""
    out = subprocess.run(['git', '-C', str(root), 'diff', 'HEAD', '--name-only', '--no-renames', '-z'],
                         capture_output=True, check=True).stdout
    paths = [raw.decode('utf-8') for raw in out.split(b'\0') if raw]
    return sorted(p for p in paths if _matches(p, ALLOW_LIST) and not _excluded(p))


LINK = re.compile(r'\[([^\]]+)\]\(([^)\s]+)\)')
REF_DEF = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*(\S+)')           # [r]: docs/X.md
CODE_SPAN = re.compile(r'`([^`]+)`')
URL = re.compile(r'\b[a-z][a-z0-9+.-]*://\S+')
FILE_SPAN = re.compile(r'^[\w./-]+\.(?:md|txt|py|json)$')   # `docs/X.md`, `AGENTS.md`, `quality/audit.py`
CODE_WORD = re.compile(r'^[\w./-]+\.(?:md|py|json)$')           # in code blocks (`create.txt` is an example name)
DIR_SPAN = re.compile(r'^[\w.-]+(?:/[\w.-]+)*/$')              # `quality/`, `resources/data/regions/`
BARE_PATH = re.compile(r'^[\w.-]+(?:/[\w.-]+)+/?$')            # a/b, a/b.md, a/b/ (needs a "/")
PRIVATE_TOP = ('quality', 'reviews', 'scratch', 'saves', 'public', '.claude')
FENCE = re.compile(r'^\s*(```|~~~)')
LIST_ITEM = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s')


def _is_exported(ref, exported):
    clean = ref.split('#')[0].split('?')[0]
    return clean in exported or any(e.startswith(clean.rstrip('/') + '/') for e in exported)


def _bare_paths(text):
    """Paths written in plain text or a code block: words with a "/" that end in a known extension or start
    with a private top-level folder, plus (code blocks) any `name.md|py|json` word."""
    found = []
    for word in re.split(r'\s+', URL.sub(' ', text)):
        word = word.strip('()[]<>"\',;:!?')
        if not word.endswith('/'):
            word = word.rstrip('.')
        if BARE_PATH.match(word) and (FILE_SPAN.match(word) or word.split('/')[0] in PRIVATE_TOP):
            found.append(word)
    return found


def _refs(line, with_dirs):
    """Repo paths a line refers to: relative markdown links, reference definitions, `file.ext` words inside code
    spans (also spans with spaces: `python3 quality/audit.py`), `dir/` code spans (table rows only) and bare
    paths in plain text. URLs and #anchors do not count."""
    refs = [m.group(2) for m in LINK.finditer(line)
            if not re.match(r'^[a-z]+:', m.group(2)) and not m.group(2).startswith('#')]
    definition = REF_DEF.match(line)
    if definition and not re.match(r'^[a-z]+:', definition.group(1)) and not definition.group(1).startswith('#'):
        refs.append(definition.group(1).strip('<>'))
    rest = LINK.sub('', line)
    for span in CODE_SPAN.findall(rest):
        for word in span.split():
            if FILE_SPAN.match(word) or (with_dirs and DIR_SPAN.match(word)):
                refs.append(word)
    refs.extend(_bare_paths(CODE_SPAN.sub(' ', rest)))
    return refs


def _block_words(lines):
    return [w for l in lines for w in re.split(r'\s+', l) if CODE_WORD.match(w)] + \
        [w for l in lines for w in _bare_paths(l)]


def _filter_dev_section(lines, exported):
    """Developer section rules (headings and blank lines are kept):
    1. a table row that refers to a path that is not exported is dropped (the `quality/` row);
    2. a fenced code block (``` or ~~~) and an indented code line are dropped when a word in it names a file that
       is not exported; a dropped block also takes the line before it that ends with ':' (the sentence that
       introduces it). The line after it goes by rule 3;
    3. any other line (list item or paragraph) is dropped when it has links, reference definitions, `file.ext`
       references or bare paths and none of them is exported. A line that mixes exported and private references
       stays (the private ones are unlinked later). A reference definition to a file that is not exported is dropped.
    Afterwards runs of blank lines collapse to one."""
    kept, i = [], 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fence:
            mark = fence.group(1)
            j = next((k for k in range(i + 1, len(lines)) if lines[k].lstrip().startswith(mark)), len(lines) - 1)
            block = lines[i:j + 1]
            if all(_is_exported(w, exported) for w in _block_words(block[1:-1])):
                kept.extend(block)
            else:
                n = len(kept)
                while n and not kept[n - 1].strip():
                    n -= 1
                if n and kept[n - 1].rstrip().endswith(':') and not kept[n - 1].startswith('#') \
                        and not kept[n - 1].lstrip().startswith('|'):
                    del kept[n - 1:]
            i = j + 1
            continue
        i += 1
        if not line.strip() or line.startswith('#'):
            kept.append(line)
        elif line.lstrip().startswith('|'):
            if all(_is_exported(r, exported) for r in _refs(line, True)):
                kept.append(line)
        elif (line.startswith('    ') or line.startswith('\t')) and not LIST_ITEM.match(line):
            if all(_is_exported(w, exported) for w in _block_words([line])):
                kept.append(line)
        else:
            refs = _refs(line, False)
            if not refs or any(_is_exported(r, exported) for r in refs):
                kept.append(line)
    result = []
    for line in kept:
        if not (line.strip() == '' and result and result[-1].strip() == ''):
            result.append(line)
    return result


def _section(lines, title):
    start = next((i for i, l in enumerate(lines) if l.strip() == title), None)
    if start is None:
        return None, None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    return start, end


def rewrite_readme(text, exported):
    """Developer section: drop what refers only to private files. History section: replaced.
    Everywhere: links to files that are not exported are unlinked."""
    lines = text.split('\n')
    start, end = _section(lines, '## For developers')
    if start is not None:
        lines[start:end] = _filter_dev_section(lines[start:end], exported)
    start, end = _section(lines, '## History')
    if start is not None:
        lines[start:end] = README_HISTORY_SECTION.rstrip('\n').split('\n') + ['']
    text = '\n'.join(lines)

    def unlink(match):
        label, href = match.group(1), match.group(2)
        if re.match(r'^[a-z]+:', href) or href.startswith('#') or _is_exported(href, exported):
            return match.group(0)
        return label
    return LINK.sub(unlink, text)


def build_export(root):
    """The whole export in memory, from HEAD: {relative path: bytes}."""
    commit = head_commit(root)
    files = select_files(root)
    blobs = read_blobs(root, files.values())
    exported = set(files) | {'LICENSE', '.gitignore', COMMIT_FILE}
    result = {}
    for path, sha in files.items():
        data = blobs[sha]
        if path == 'README.md':
            data = rewrite_readme(data.decode('utf-8', errors='replace'), exported).encode('utf-8')
        result[path] = data
    result['LICENSE'] = LICENSE_TEXT.encode('utf-8')
    result['.gitignore'] = PUBLIC_GITIGNORE.encode('utf-8')
    result[COMMIT_FILE] = (commit + '\n').encode('ascii')
    return result


def leak_check(export):
    """List of (path, line number, reason) for every leak in the export: file names (line 0) and contents."""
    found = []

    def scan(path, number, line):
        low = line.lower()
        allowed = 'noreply@anthr' + 'opic.com'
        patterns_low = low.replace(allowed, '') if 'co-authored' in low else low   # trailer line only
        for pattern, why in LEAK_PATTERNS:
            if pattern in patterns_low:
                found.append((path, number, f'{why} ({pattern})'))
        for regex, why in SECRET_PATTERNS:
            if regex.search(line):
                found.append((path, number, why))
        for mail in EMAIL.findall(line):
            if mail.lower().endswith(NOREPLY_OK):
                continue
            if 'co-authored' in low and mail.lower() == allowed:
                continue
            found.append((path, number, f'e-mail address ({mail})'))

    for path in sorted(export):
        scan(path, 0, path)
        # undecodable bytes are replaced, never skipped: a stray byte must not hide a file
        text = export[path].decode('utf-8', errors='replace')
        for number, line in enumerate(text.split('\n'), 1):
            scan(path, number, line)
    return found


def check_target(root, target, explicit):
    """Resolve and validate the target folder; raise PublishError on any refusal."""
    root = root.resolve()
    raw = Path(target)
    if not raw.is_absolute():
        raw = root / raw
    if raw.is_symlink():
        raise PublishError(f'target {raw} is a symbolic link')
    for parent in raw.parents:
        if parent.is_symlink() and parent != root and root not in parent.parents:
            raise PublishError(f'target {raw} lies behind a symbolic link ({parent})')
    resolved = raw.resolve()
    if '.git' in raw.parts or '.git' in resolved.parts:
        raise PublishError(f'target {raw} has a .git component')
    if resolved == root or resolved in root.parents:
        raise PublishError('target is the project root or one of its parents')
    if root in resolved.parents:
        top = resolved.relative_to(root).parts[0]
        if top != 'public' and not (explicit and top == 'scratch'):
            raise PublishError(f'target {resolved} is inside the project but not in public/')
    elif not explicit:
        raise PublishError(f'target {resolved} is not the project\'s public/ folder; pass --target explicitly')
    outside = root not in resolved.parents
    if outside and not (resolved / MARKER).is_file():
        raise PublishError(f'target {resolved} is outside the project: it must be an existing folder that '
                           f'already contains the {MARKER} marker (create it by hand once)')
    if resolved.exists():
        if not resolved.is_dir():
            raise PublishError(f'target {resolved} is not a folder')
        # a folder holding only .git (a fresh repository) counts as empty: the marker is created on first run
        if {p.name for p in resolved.iterdir()} - {'.git'} and not (resolved / MARKER).is_file():
            raise PublishError(f'target {resolved} contains files but no {MARKER} marker')
    return resolved


# top-level dotfiles the tool generates itself: managed (updated, never stale)
KEEP_UNLESS_EXPORTED = {'.gitignore', COMMIT_FILE}


def _existing(target):
    """Relative POSIX paths of all files in the target that the tool may touch. Never listed: the marker,
    and every top-level dotfile or dot-folder (.git as folder, file or link; .github/ ...) unless the
    export itself contains it (.gitignore, .publish-commit)."""
    found = {}
    if not target.is_dir():
        return found
    for base, dirs, names in os.walk(target):
        base = Path(base)
        if base == target:
            dirs[:] = [d for d in dirs if not d.startswith('.')]
        for d in list(dirs):  # a symlinked folder is a single entry, never walked
            if (base / d).is_symlink():
                dirs.remove(d)
                names.append(d)
        for name in names:
            rel = (base / name).relative_to(target).as_posix()
            if rel != MARKER and (base != target or not name.startswith('.') or name in KEEP_UNLESS_EXPORTED):
                found[rel] = base / name
    return found


def plan(export, target):
    existing = _existing(target)
    added = sorted(p for p in export if p not in existing)
    changed = sorted(p for p in export if p in existing and (existing[p].is_symlink()
                     or existing[p].read_bytes() != export[p]))
    removed = sorted(p for p in existing if p not in export)
    return added, changed, removed


def apply(export, target, added, changed, removed):
    target.mkdir(parents=True, exist_ok=True)
    (target / MARKER).write_text('Managed by tools/publish.py; files here are overwritten or removed.\n',
                                 encoding='utf-8')
    for rel in removed:
        if rel == MARKER or rel.split('/')[0].startswith('.'):
            raise PublishError(f'refusing to remove {rel}')
        (target / rel).unlink()
    for rel in added + changed:
        dest = target / rel
        if dest.is_symlink():
            dest.unlink()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(export[rel])
    for base, dirs, names in os.walk(target, topdown=False):
        base = Path(base)
        if base == target or base.relative_to(target).parts[0].startswith('.'):
            continue
        if not any(base.iterdir()):
            base.rmdir()


def publish(root, target, explicit=False, dry_run=False, out=print):
    """Returns the exit code (0 ok, 1 refused or leak found)."""
    try:
        resolved = check_target(root, target, explicit)
    except PublishError as error:
        out(f'REFUSED: {error}')
        return 1
    try:
        export = build_export(root)
        commit = export[COMMIT_FILE].decode('ascii').strip()
        dirty = uncommitted(root)
    except PublishError as error:
        out(f'REFUSED: {error}')
        return 1
    out(f'Exporting commit {commit}.')
    if dirty:
        out(f'WARNING: {len(dirty)} allow-listed file(s) have uncommitted changes; they are NOT in the export:')
        for rel in dirty:
            out(f'  uncommitted: {rel}')
    leaks = leak_check(export)
    if leaks:
        for path, number, why in leaks:
            out(f'LEAK: {path}:{number}: {why}')
        out('Export stopped: nothing was written.')
        return 1
    added, changed, removed = plan(export, resolved)
    for label, rows in (('added', added), ('changed', changed), ('removed', removed)):
        for rel in rows:
            out(f'{label}: {rel}')
    out(f'{len(export)} files in the export: {len(added)} added, {len(changed)} changed, '
        f'{len(removed)} removed, {len(export) - len(added) - len(changed)} unchanged.')
    if dry_run:
        out('Dry run: nothing was written.')
        return 0
    apply(export, resolved, added, changed, removed)
    out(f'Written to {resolved}.')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--target', help='folder to export into (default: public/ in the project root)')
    parser.add_argument('--dry-run', action='store_true', help='print what would change; write nothing')
    args = parser.parse_args(argv)
    return publish(ROOT, args.target or 'public', explicit=args.target is not None, dry_run=args.dry_run)


if __name__ == '__main__':
    sys.exit(main())
