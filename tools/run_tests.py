#!/usr/bin/env python3
"""Run every tests/test_*.py as its own process and report pass/fail counts and time.

Replaces the shell loop
    for t in tests/test_*.py; do python3 "$t" > /dev/null || echo "FAIL $t"; done
with the same pass/fail rule (a test passes when its exit code is 0).

Examples:
    python3 tools/run_tests.py                 # all tests, in parallel
    python3 tools/run_tests.py -j 1            # one at a time, like the shell loop
    python3 tools/run_tests.py museum content  # only tests whose name contains one of these
    python3 tools/run_tests.py --tail 60 -v    # longer failure tails, one line per test
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'tests'


def side_file_stamp():
    """(mtime_ns, size) of the project's side file, or None: tests must never write it (docs/design/04, 7.1, 9.4)."""
    try:
        stat = (ROOT / 'zijkolom' / 'zijkolom.json').stat()
    except OSError:
        return None
    return stat.st_mtime_ns, stat.st_size


def select(filters):
    tests = sorted(TESTS.glob('test_*.py'))
    return [test for test in tests if not filters or any(word in test.name for word in filters)]


def run_one(test, timeout=None):
    start = time.monotonic()
    try:
        result = subprocess.run([sys.executable, str(test)], cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                timeout=timeout)
        code, output = result.returncode, result.stdout
    except subprocess.TimeoutExpired as error:
        out = error.stdout or ''
        code, output = None, (out.decode(errors='replace') if isinstance(out, bytes) else out)
        output += f'\n[run_tests] timed out after {timeout} s'
    return test, code, output, time.monotonic() - start


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog=__doc__.split('\n\n', 1)[1])
    parser.add_argument('filters', nargs='*', help='run only tests whose file name contains one of these')
    parser.add_argument('-j', '--jobs', type=int, default=os.cpu_count() or 1,
                        help='tests run at the same time (default: number of CPUs; 1 = in order)')
    parser.add_argument('--tail', type=int, default=30, help='output lines shown per failure (default: 30)')
    parser.add_argument('--timeout', type=float, help='seconds before a single test counts as failed')
    parser.add_argument('-v', '--verbose', action='store_true', help='one line per test with its time')
    parser.add_argument('--slowest', type=int, default=5, help='list the N slowest tests (default: 5)')
    args = parser.parse_args(argv)

    tests = select(args.filters)
    if not tests:
        print(f'run_tests: no tests match {args.filters}', file=sys.stderr)
        return 2
    start = time.monotonic()
    side_before = side_file_stamp()
    results = []
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for future in as_completed([pool.submit(run_one, test, args.timeout) for test in tests]):
            test, code, output, seconds = future.result()
            results.append((test, code, output, seconds))
            if args.verbose:
                print(f'{"PASS" if code == 0 else "FAIL"} {test.name} ({seconds:.1f} s)', flush=True)
            elif code != 0:
                print(f'FAIL {test.relative_to(ROOT)}', flush=True)
    total = time.monotonic() - start

    failures = sorted((r for r in results if r[1] != 0), key=lambda r: r[0].name)
    wrote_side_file = side_file_stamp() != side_before
    if wrote_side_file:
        print('\nFAIL: this run wrote zijkolom/zijkolom.json in the project root. A test that calls main() must patch '
              'terminal.SIDE_DIR to a temporary folder.', flush=True)
    for test, code, output, _ in failures:
        lines = output.rstrip('\n').splitlines()
        print(f'\n===== FAIL {test.relative_to(ROOT)} (exit code {code}); last {min(args.tail, len(lines))} '
              f'of {len(lines)} lines =====')
        print('\n'.join(lines[-args.tail:]) if args.tail > 0 else '')
    if args.slowest > 0:
        print('\nSlowest: ' + ', '.join(f'{t.name} {s:.1f} s' for t, _, _, s in
                                       sorted(results, key=lambda r: -r[3])[:args.slowest]))
    print(f'\n{len(results) - len(failures)} passed, {len(failures)} failed, {len(results)} tests '
          f'in {total:.1f} s (-j {max(1, args.jobs)})')
    return 1 if failures or wrote_side_file else 0


if __name__ == '__main__':
    sys.exit(main())
