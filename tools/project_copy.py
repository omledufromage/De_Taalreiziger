"""Copy the runnable parts of the project into another folder (tests, tools/play.py).

A runnable copy holds `terminal.py` and the folders named in `taalreiziger.paths.RUNTIME_ITEMS`, in the same shape as
the project, so `taalreiziger.paths` finds the copy's own data. It never copies `saves/`, `meldingen/` or `.git`.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _entry in (ROOT, ROOT / 'src'):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

_write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # importing must not touch the project folder
try:
    from taalreiziger.paths import PACKAGE_REL, PROJECT_ROOT, RUNTIME_ITEMS
finally:
    sys.dont_write_bytecode = _write_bytecode

IGNORE = shutil.ignore_patterns('__pycache__')


def copy_project(destination, *, source=PROJECT_ROOT):
    """Copy `terminal.py` and every RUNTIME_ITEMS folder of `source` into `destination`.

    The destination folder is created when missing; an item that already exists there is an error
    (copytree refuses), so a copy never silently mixes old and new files. Returns the destination as a Path."""
    source, destination = Path(source), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / 'terminal.py', destination / 'terminal.py')
    for item in RUNTIME_ITEMS:
        shutil.copytree(source / item, destination / item, ignore=IGNORE)
    return destination
