"""tools/run_tests.py: counts, failure tails, filters, exit codes, against a temporary test folder."""
from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
import tools.run_tests as runner  # noqa: E402


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = runner.main(list(args))
    return code, out.getvalue(), err.getvalue()


# The real selection is exactly the shell loop's glob.
assert runner.select([]) == sorted((ROOT / 'tests').glob('test_*.py'))
assert Path(__file__).resolve() in runner.select(['run_tests'])

with TemporaryDirectory() as temp:
    folder = Path(temp)
    runner.TESTS = folder
    runner.ROOT = folder
    (folder / 'test_good.py').write_text("print('fine')\n", encoding='utf-8')
    (folder / 'test_also_good.py').write_text('import sys\nprint(sys.stdin.read() == "")\n', encoding='utf-8')
    (folder / 'test_bad.py').write_text(
        "for n in range(50):\n    print('line', n)\nraise AssertionError('broken on purpose')\n",
        encoding='utf-8')
    (folder / 'test_exit.py').write_text('import sys\nsys.exit(3)\n', encoding='utf-8')
    (folder / 'helper.py').write_text("raise SystemExit(1)\n", encoding='utf-8')  # not a test

    for jobs in ('1', '4'):
        code, out, _ = run('-j', jobs, '--tail', '5')
        assert code == 1, out
        assert f'2 passed, 2 failed, 4 tests in ' in out and f'(-j {jobs})' in out, out
        assert 'FAIL test_bad.py' in out and 'FAIL test_exit.py' in out and 'helper' not in out, out
        assert 'AssertionError: broken on purpose' in out and 'line 49' in out, out
        assert 'line 40' not in out, out  # only the tail is shown
        assert '(exit code 3)' in out, out

    code, out, _ = run('good')
    assert code == 0 and '2 passed, 0 failed, 2 tests' in out and 'FAIL' not in out, out
    code, out, _ = run('-v', 'good', 'exit')
    assert code == 1 and 'PASS test_good.py' in out and 'FAIL test_exit.py' in out, out
    code, out, err = run('nothing-matches')
    assert code == 2 and 'no tests match' in err, err

    (folder / 'test_slow.py').write_text('import time\nprint("start", flush=True)\ntime.sleep(30)\n',
                                         encoding='utf-8')
    code, out, _ = run('--timeout', '1', 'slow')
    assert code == 1 and 'timed out after 1.0 s' in out and '(exit code None)' in out, out

print('PASS run_tests: counts, tails, filters, timeout and exit codes')
