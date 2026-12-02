"""The TAALREIZIGER_TEST_ECHO switch, shared by the tests that read the terse (non-narrated) lines.

By default those tests run with the echo off (`uit`); `TAALREIZIGER_TEST_ECHO=volledig` (or `kort`) runs them with
the narrated echo on, to see what the echo changes. An unknown value is an error, never silently used.

Run as a script, `python3 tests/echo_switch.py [mode]` runs the whole suite in that mode and lists the failures
that are not in EXPECTED_FAILURES, so a new one is noticed.
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MODES = ('volledig', 'kort', 'uit')
# Tests that read a terse line and so fail under `volledig`, by design (the narrated echo has its own tests in
# test_echo.py). The 11 of the review at c1cd333, plus test_player_reports was one until its twin-run comparison seeded the echo RNG
# (it met two different random echo variants); it is no longer listed. Any other failure under TAALREIZIGER_TEST_ECHO=volledig is new.
EXPECTED_FAILURES = {
    'test_awning_market.py', 'test_fresh_guild_journeys.py', 'test_guild_inventory.py', 'test_inventory.py',
    'test_lighting.py', 'test_long_arc_perks.py', 'test_major_hub_journey.py', 'test_natural_commands.py',
    'test_shop_display.py', 'test_v100_pilot.py', 'test_west4_districts.py',
}


def mode():
    value = os.environ.get('TAALREIZIGER_TEST_ECHO', 'uit')
    if value not in MODES:
        raise SystemExit(f'TAALREIZIGER_TEST_ECHO={value!r}: expected one of {", ".join(MODES)}')
    return value


def apply(echo):
    """Set the echo mode the tests run in (call right after importing taalreiziger.engine.echo)."""
    echo.DEFAULT_MODE = mode()


def main(argv):
    chosen = argv[0] if argv else 'volledig'
    if chosen not in MODES:
        raise SystemExit(f'unknown mode {chosen!r}')
    env = {**os.environ, 'TAALREIZIGER_TEST_ECHO': chosen}
    result = subprocess.run([sys.executable, str(ROOT / 'tools/run_tests.py'), '--tail', '0', '--slowest', '0'],
                            cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True)
    failed = {line.split('/')[-1] for line in result.stdout.splitlines() if line.startswith('FAIL ')}
    if result.returncode and not failed:   # the runner crashed or printed no FAIL line: never report "0 failed"
        print(f'the test runner exited with {result.returncode} and listed no failing test')
        return 1
    print(f'{len(failed)} failed under {chosen}')
    print('new failures:', sorted(failed - EXPECTED_FAILURES) or 'none')
    print('expected but passing:', sorted(EXPECTED_FAILURES - failed) or 'none')
    return 1 if failed - EXPECTED_FAILURES else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
