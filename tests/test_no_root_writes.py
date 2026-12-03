"""A test run never writes the real side file (docs/design/04, 7.1 and 9.4; part A left `zijkolom/zijkolom.json` behind).

1. Every test that calls the game's `main()` patches `SIDE_DIR` (as the tests patch `SAVES`).
2. The tests that do run `main()` leave the project's side file exactly as it was (mtime and size compared before and
   after; the folder itself may exist from an older run, the check is on the file being written).
3. `tools/run_tests.py` fails a run during which the file changed."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.run_tests as runner  # noqa: E402

TESTS = Path(__file__).resolve().parent
FILE = ROOT / 'zijkolom' / 'zijkolom.json'

callers = [test for test in sorted(TESTS.glob('test_*.py')) if test != Path(__file__).resolve()
           and 'terminal.main(' in test.read_text(encoding='utf-8')]
assert {test.name for test in callers} >= {'test_side_column.py', 'test_start_room_once.py'}, callers
for test in callers:
    assert 'SIDE_DIR' in test.read_text(encoding='utf-8'), f'{test.name} calls terminal.main() without patching SIDE_DIR'

before = runner.side_file_stamp()
for test in callers:
    result = subprocess.run([sys.executable, str(test)], cwd=ROOT, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert result.returncode == 0, (test.name, result.stdout[-800:])
    assert runner.side_file_stamp() == before, f'{test.name} wrote {FILE}'

# The runner notices a write: fake test folder whose test writes a side file in its own fake root.
import tempfile  # noqa: E402
import io  # noqa: E402
from contextlib import redirect_stdout  # noqa: E402

with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    (folder / 'tests').mkdir()
    (folder / 'tests' / 'test_writer.py').write_text(
        "from pathlib import Path\nPath('zijkolom').mkdir(exist_ok=True)\nPath('zijkolom/zijkolom.json').write_text('{}')\n",
        encoding='utf-8')
    saved = runner.ROOT, runner.TESTS
    runner.ROOT, runner.TESTS = folder, folder / 'tests'
    try:
        out = io.StringIO()
        with redirect_stdout(out):
            code = runner.main(['-j', '1'])
    finally:
        runner.ROOT, runner.TESTS = saved
    assert code == 1 and 'wrote zijkolom/zijkolom.json' in out.getvalue(), out.getvalue()
print('PASS no root writes: main() callers patch SIDE_DIR; the project side file stays untouched; the runner notices a write')
