"""Where the game finds its folders. No imports from the project, so code, tools and tests can all use it.

The code lives in `src/taalreiziger/`, the Dutch content, data and help pages in `resources/`.
Everything is computed from `__file__`, never from the current directory.
"""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[1]        # the folder that holds terminal.py, saves/, meldingen/ and zijkolom/
PACKAGE_REL = PACKAGE_DIR.relative_to(PROJECT_ROOT)  # where the code sits, relative to the project root
RESOURCES_DIR = PROJECT_ROOT / 'resources'
CONTENT_DIR = RESOURCES_DIR / 'content'
DATA_DIR = RESOURCES_DIR / 'data'
HELP_DIR = RESOURCES_DIR / 'help'
SAVES_DIR = PROJECT_ROOT / 'saves'
REPORTS_DIR = PROJECT_ROOT / 'meldingen'
SIDE_DIR = PROJECT_ROOT / 'zijkolom'      # the side file and the viewer heartbeat (docs/design/04, 7.1); not in saves/

# What a runnable copy of the project must contain, as paths relative to PROJECT_ROOT (plus terminal.py).
RUNTIME_ITEMS = ('src', 'resources')
