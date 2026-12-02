"""`quest route <title>` finds the cases, lessons and contracts (TODO 14): all 19 standalone titles, and an unknown title
still says no series was found."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal  # noqa: E402
from taalreiziger.quests import quest_system  # noqa: E402

ids = quest_system.standalone_ids()
assert len(ids) == 19 and len(set(ids)) == 19, ids


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        game.run(command)
    return out.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    save = terminal.fresh()
    save['room'] = 'fd_wd_market'
    terminal.persist('route', save)
    game = terminal.Game('route')
    unknown = run(game, 'quest route Een titel die niet bestaat')
    assert unknown.strip()
    for qid in ids:
        title = quest_system.title(qid, None)   # these ids never use the room lookup
        assert title, qid
        text = run(game, 'quest route ' + title)
        assert text.startswith('Opdracht: ' + title), (qid, text)
        assert text.strip() != unknown.strip(), qid
        assert len(text.strip().splitlines()) > 1 and text.splitlines()[1].strip(), (qid, text)   # CR1-3: a route line follows the header
        assert run(game, 'quest route ' + title.upper()).startswith('Opdracht: '), qid   # case does not matter

print(f'PASS: quest route finds the {len(ids)} cases, lessons and contracts by title')
