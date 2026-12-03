"""TODO 48 PT1-6: a fresh start (new character, then the first prompt) prints the starting room once; only a typed `kijk` repeats it."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal

TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups',
               SIDE_DIR=Path(TEMP.name) / 'zijkolom').start()   # main() switches the side file on: never in the project root


def session(answers):
    feed = iter(answers)
    out = StringIO()
    with patch('builtins.input', lambda prompt='': (print(prompt, end=''), next(feed))[1]), \
            patch.object(sys, 'argv', ['terminal.py']), redirect_stdout(out):
        terminal.main()
    return out.getvalue()


answers = ['nieuw', 'Proef', '1', 'mens', 'onderzoeker']
text = session([*answers, 'stop', 'n'])
heading = "Hier staat een wegwijzer."
assert text.count(heading) == 1, text.count(heading)
text = session(['nieuw', 'Tweede', *answers[2:], 'kijk', 'stop', 'n'])
assert text.count(heading) == 2, text.count(heading)    # the opening look plus the typed `kijk`
print('test_start_room_once: ok')
