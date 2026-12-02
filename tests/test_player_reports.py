"""`meld fout`, `fout`, `report` and `meldingen` (docs/design/01-fout-command.md §8).

Everything runs in temporary folders: saves, meldingen/ and the triage file. The project's own
saves/, meldingen/ and quality/player_reports.json are never opened or written.
"""
from collections import deque
from contextlib import nullcontext, redirect_stdout
from copy import deepcopy
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from tools.project_copy import copy_project
from taalreiziger.paths import DATA_DIR, PROJECT_ROOT
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import help_loader as game_help
from taalreiziger import terminal
from taalreiziger.content_loader import load_content
from taalreiziger.engine import lighting, player_reports
from taalreiziger.quests import narrative_cases, quest_system

TEXT = load_content('taalreiziger.engine.player_reports').text
TERMINAL_TEXT = load_content('taalreiziger.terminal').text
FIELDS = {'id', 'created', 'install_id', 'nickname', 'release', 'commit', 'save_version', 'room_id',
          'room_name', 'area', 'clock', 'quest', 'quest_state', 'screen', 'commands', 'text', 'form'}
PROJECT_REPORTS = ROOT / 'meldingen'
PROJECT_TRIAGE = ROOT / 'quality' / 'player_reports.json'
project_reports_before = PROJECT_REPORTS.exists()
PROJECT_SAVES = ROOT / 'saves'


def stat_listing(folder):
    """Names, sizes and mtimes below folder (stat only; the files are never opened)."""
    if not folder.exists():
        return None
    rows = []
    for base, dirs, names in os.walk(folder):
        for name in sorted(dirs + names):
            info = os.lstat(os.path.join(base, name))
            rows.append((os.path.relpath(os.path.join(base, name), folder), info.st_size, info.st_mtime_ns))
    return sorted(rows)


project_reports_listing = stat_listing(PROJECT_REPORTS)
project_saves_listing = stat_listing(PROJECT_SAVES)
project_triage_before = PROJECT_TRIAGE.read_bytes() if PROJECT_TRIAGE.exists() else None

buffer = StringIO()
log = player_reports.ScreenLog(buffer)
player_reports._screen = log


def no_input(prompt=''):
    raise AssertionError(f'unexpected prompt {prompt!r}')


def run(game, command, answers=None):
    """Run one command with stdout through the screen log; `answers` feed input() (EOF at end)."""
    queue = deque(answers or [])

    def fake_input(prompt=''):
        print(prompt, end='')
        if not queue:
            raise EOFError
        answer = queue.popleft()
        if isinstance(answer, BaseException):
            raise answer
        return answer

    start = len(buffer.getvalue())
    old = sys.stdout
    sys.stdout = log
    try:
        with patch('builtins.input', fake_input if answers is not None else no_input):
            assert game.run(command), command
    finally:
        sys.stdout = old
    return buffer.getvalue()[start:]


def reports(folder):
    path = folder / 'fouten.jsonl'
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


def tree(path):
    return sorted((str(p.relative_to(path)), p.stat().st_mtime_ns, p.stat().st_size)
                  for p in path.rglob('*')) if path.exists() else []


def new_game(slot, room='r0_0_0', name='Zjoske'):
    save = terminal.fresh()
    save['room'] = room
    save['profile']['name'] = name
    terminal.persist(slot, save)
    return terminal.Game(slot)


with TemporaryDirectory() as temp:
    temp = Path(temp)
    saves = temp / 'saves'
    meldingen = temp / 'meldingen'
    patches = patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups', MELDINGEN=meldingen)
    patches.start()
    try:
        game = new_game('slot_test')
        slot_file = saves / 'slot_test.json'

        # 3. No text: one question. Enter, a single character, EOF and Ctrl-C save nothing and
        # create no installatie.json.
        for form in ('meld fout', 'fout', 'report', 'MELD  Fout', 'Report'):
            for answers in ([''], ['   '], ['x'], [], [KeyboardInterrupt()]):
                output = run(game, form, answers)
                assert TEXT('ask_text') in output and TEXT('cancelled') in output, (form, output)
        output = run(game, 'fout x', [''])  # one character after the command counts as no text
        assert TEXT('ask_text') in output and TEXT('cancelled') in output
        assert not meldingen.exists(), 'nothing may be created by a cancelled report'
        print('PASS 3a: empty, Enter, one character, EOF and Ctrl-C save nothing, create no ID')

        # 1. meld fout <tekst>: one valid JSON line with all fields, original case, form.
        before_s = deepcopy(game.s)
        saves_before = tree(saves)
        run(game, 'kijk')
        before_s = deepcopy(game.s)
        output = run(game, 'Meld Fout De Huis is FOUT, het moet "het huis" zijn')
        assert TEXT('saved', count=1) in output and TEXT('saved_privacy') in output
        assert TEXT('nickname_tip') in output
        lines = (meldingen / 'fouten.jsonl').read_text(encoding='utf-8').splitlines()
        assert len(lines) == 1
        first = json.loads(lines[0])
        assert set(first) == FIELDS, set(first) ^ FIELDS
        assert first['text'] == 'De Huis is FOUT, het moet "het huis" zijn'
        assert first['form'] == 'meld fout'
        assert re.fullmatch(r'[0-9a-f]{32}', first['id']) and re.fullmatch(r'[0-9a-f]{32}', first['install_id'])
        assert first['nickname'] is None and first['save_version'] == 6
        assert first['release'] == terminal.RELEASE
        assert first['room_id'] == 'r0_0_0' and first['room_name'] == terminal.ROOMS['r0_0_0']['name']
        assert first['area'] == terminal.ROOMS['r0_0_0']['area']
        assert first['clock'] == {'day': game.s['worldClock']['day'], 'minute': game.s['worldClock']['minute']}
        assert first['quest'] is None and first['quest_state'] is None  # 6. no tracked quest: nulls
        assert first['commands'][-1] == 'kijk'
        assert any(terminal.ROOMS['r0_0_0']['name'] in line for line in first['screen'])
        assert first['created'][:4].isdigit() and ('+' in first['created'][19:] or '-' in first['created'][19:])
        assert 'De Huis is FOUT' in lines[0]
        # 8. The game state and the save files are unchanged by the report.
        assert game.s == before_s
        assert tree(saves) == saves_before
        print('PASS 1: meld fout writes one line with all fields, original case and form')

        # 2. fout and report give the same result with their own form.
        run(game, 'fout de tafel staat verkeerd')
        run(game, 'report Wrong price at the baker')
        second, third = reports(meldingen)[1:]
        assert (second['form'], second['text']) == ('fout', 'de tafel staat verkeerd')
        assert (third['form'], third['text']) == ('report', 'Wrong price at the baker')
        assert set(second) == set(third) == FIELDS
        assert first['install_id'] == second['install_id'] == third['install_id']  # 11.
        assert len({first['id'], second['id'], third['id']}) == 3
        print('PASS 2a: fout and report save with their own form')

        # 3. Each form followed by text at the prompt saves.
        for form in ('meld fout', 'fout', 'report'):
            output = run(game, form, ['Het bord is onduidelijk'])
            assert TEXT('ask_text') in output and TEXT('saved', count=len(reports(meldingen))) in output
            assert reports(meldingen)[-1]['form'] == form
            assert reports(meldingen)[-1]['text'] == 'Het bord is onduidelijk'
        print('PASS 3b: each form asks once and saves the answer')

        # 11. nickname_tip only after the first report; no name or slot field anywhere.
        assert TEXT('nickname_tip') not in run(game, 'fout nog een')
        for record in reports(meldingen):
            assert 'slot' not in record and 'character' not in record
            for key, value in record.items():
                if key not in ('screen', 'commands'):
                    assert 'Zjoske' not in json.dumps(value) and 'slot_test' not in json.dumps(value), key
        print('PASS 11: install ID kept, tip shown once, no character name or slot recorded')

        # 4. A long text is cut to 1000 characters.
        long_text = ('ë' + 'abcdefghij' * 150)[:1500]
        output = run(game, 'fout ' + long_text)
        assert TEXT('truncated') in output
        assert reports(meldingen)[-1]['text'] == long_text[:1000]
        output = run(game, 'fout', [long_text])
        assert TEXT('truncated') in output and reports(meldingen)[-1]['text'] == long_text[:1000]
        assert TEXT('truncated') not in run(game, 'fout ' + 'a' * 1000)
        assert 'ë' in (meldingen / 'fouten.jsonl').read_text(encoding='utf-8')  # UTF-8, not \u escapes
        print('PASS 4: 1500 characters cut to 1000 with the truncated notice')

        # 5. screen: the last 40 lines without ANSI codes; commands: the last 10, oldest first.
        typed = [f'prompt {mode}' for mode in ('minimaal', 'standaard', 'uitgebreid', 'uit')] * 3
        for command in typed:
            run(game, command)
        old = sys.stdout
        sys.stdout = log
        for number in range(50):
            print(f'\x1b[1;31mregel {number}\x1b[0m \x1b]8;;http://x\x07link\x1b]8;;\x07')
        print('half', end='')
        sys.stdout = old
        run(game, 'fout scherm')
        record = reports(meldingen)[-1]
        assert record['screen'] == [f'regel {n} link' for n in range(11, 50)] + ['half'], record['screen']
        assert len(record['screen']) == 40
        assert record['commands'] == typed[-10:]
        assert not any('\x1b' in line for line in record['screen'])
        long_command = 'kijk ' + 'x' * 300
        run(game, long_command)
        run(game, 'fout lang commando')
        assert reports(meldingen)[-1]['commands'][-1] == long_command[:200]
        assert reports(meldingen)[-1]['commands'][-2] == 'fout scherm'
        print('PASS 5: last 40 screen lines without ANSI codes, last 10 commands in order')

        # 6. A tracked quest: ID, label, progress, done and its own state record.
        case = next(iter(narrative_cases.CASES))
        qid = 'case:' + case
        game.s['acceptedQuests'].append(qid)
        game.s['trackedQuest'] = qid
        state = {'started': True, 'evidence': ['a', 'b'], 'interviews': ['c'], 'step': 2,
                 'attempts': 1, 'complete': False, 'conclusion': False}
        game.s['foundation'].setdefault('narrative_cases', {})[case] = deepcopy(state)
        before_s = deepcopy(game.s)
        run(game, 'fout de quest weigert mijn antwoord')
        record = reports(meldingen)[-1]
        copy = deepcopy(game.s)
        assert record['quest'] == {'id': qid, 'label': quest_system.label(qid, terminal.quest_lookup),
                                   'progress': quest_system.progress(copy, qid), 'done': False}
        assert record['quest_state'] == state
        assert game.s == before_s
        game.s['foundation']['narrative_cases'][case]['evidence'] = ['bewijs' * 20] * 40
        run(game, 'fout grote staat')
        capped = reports(meldingen)[-1]['quest_state']
        assert isinstance(capped, str) and len(capped.encode('utf-8')) <= 2048 and capped.startswith('{')
        game.s['trackedQuest'] = 'lesson:dossier'
        game.s['foundation']['museum_dossier'] = 'ready'
        run(game, 'fout dossier')
        assert reports(meldingen)[-1]['quest_state'] == 'ready'
        assert reports(meldingen)[-1]['quest']['id'] == 'lesson:dossier'
        game.s['trackedQuest'] = None
        game.s['foundation']['narrative_cases'][case] = deepcopy(state)
        print('PASS 6: tracked quest summary and state recorded, capped at 2 KB')

        # 7. Darkness and transit.
        dark = new_game('slot_dark', 'mi_quarry_cavern')
        dark.s['worldClock']['minute'] = 12 * 60
        assert not lighting.visibility(dark.s, dark.room)
        output = run(dark, 'fout ik zie niets')
        assert TEXT('saved', count=len(reports(meldingen))) in output
        assert reports(meldingen)[-1]['room_id'] == 'mi_quarry_cavern'
        assert reports(meldingen)[-1]['room_name'] == terminal.ROOMS['mi_quarry_cavern']['name']
        travel = new_game('slot_travel', 'fd_wd_stop')
        travel.s['foundation']['purse'] = purse.from_legacy(300)
        run(travel, 'reis Neverwinter gewone verken')
        assert travel.s['foundation'].get('transit') and travel.s['room'].startswith('transit_')
        before_s = deepcopy(travel.s)
        run(travel, 'report on the road')
        assert reports(meldingen)[-1]['room_id'] == travel.s['room']
        assert travel.s == before_s
        print('PASS 7: reports saved in a dark room and during transit')

        # 2. Other meld commands keep their behaviour; bare meld prints the hint; the hook
        # changes nothing for normal play (output and state compared with the hook disabled).
        count = len(reports(meldingen))
        assert run(game, 'meld').strip() == TEXT('meld_hint')
        assert run(game, 'MELD').strip() == TEXT('meld_hint')
        sequence = ['kijk', 'meld je bij Ilyas', 'meld fouten', 'meld foutje', 'fout:', 'foutje',
                    'reportage', 'quest meld', 'meldingen xyz', 'praat mevrouw peeters', 'oost',
                    'kijk', 'west', 'inventaris', 'quest', 'help', 'neem notitieboekje', 'datum']
        outputs = []
        for hooked in (True, False):
            twin = new_game('slot_twin_' + str(hooked))
            random.seed(7)
            echo.seed(7)    # the twin runs must meet the same echo variants (echo has its own RNG)
            with nullcontext() if hooked else patch.object(player_reports, 'intercept', return_value=False):
                outputs.append(([run(twin, command) for command in sequence], deepcopy(twin.s)))
        assert outputs[0] == outputs[1]
        assert len(reports(meldingen)) == count
        print('PASS 2b: other meld commands unchanged, bare meld hint, normal play output identical')

        # 8. No file in saves/ was created or modified by any report command.
        saves_before = tree(saves)
        before_s = deepcopy(game.s)
        for command in ('meld fout x y', 'fout zz', 'report qq', 'meldingen', 'reports',
                        'meldingen naam', 'meldingen naam Zoë', 'meldingen naam wis', 'meld'):
            run(game, command)
        run(game, 'fout', [''])
        assert tree(saves) == saves_before and game.s == before_s
        assert slot_file.exists()
        print('PASS 8: game state and saves/ unchanged by every report command')

        # 10. meldingen with zero, one and four reports; the path is absolute.
        fresh_folder = temp / 'leeg' / 'meldingen'
        fresh_folder.parent.mkdir()
        with patch.object(terminal, 'MELDINGEN', fresh_folder):
            output = run(game, 'meldingen')
            assert TEXT('list_empty') in output and TEXT('list_nickname_none') in output
            assert not fresh_folder.exists()
            run(game, 'fout eerste melding')
            output = run(game, 'Meldingen')
            path = (fresh_folder / 'fouten.jsonl').resolve()
            assert TEXT('list_header_one', path=path) in output and Path(str(path)).is_absolute()
            assert output.count(' · ') == 2 and 'eerste melding' in output
            for number in range(2, 5):
                run(game, f'fout melding {number} ' + 'w' * 80)
            output = run(game, 'reports')
            assert TEXT('list_header', count=4, path=path) in output
            assert output.count(' · ') == 3 * 2 and 'eerste melding' not in output
            assert 'melding 4 ' + 'w' * 50 in output and 'w' * 51 not in output  # 60 characters
            assert str(path) in output and os.path.isabs(str(path))
        print('PASS 10: meldingen with 0, 1 and 4 reports, absolute path, last three, 60 characters')

        # 12. Nickname: later reports carry it, earlier ones do not change; invalid refused; wis.
        before_lines = (meldingen / 'fouten.jsonl').read_text(encoding='utf-8')
        assert TEXT('nickname_set', nickname='Tom') in run(game, 'meldingen naam Tom')
        assert TEXT('list_nickname', nickname='Tom') in run(game, 'meldingen naam')
        assert TEXT('list_nickname', nickname='Tom') in run(game, 'meldingen')
        run(game, 'fout met bijnaam')
        assert reports(meldingen)[-1]['nickname'] == 'Tom'
        assert (meldingen / 'fouten.jsonl').read_text(encoding='utf-8').startswith(before_lines)
        for bad in ('Tom!', 'x' * 31, 'a/b', 'Tom​', '<script>'):
            assert TEXT('nickname_invalid') in run(game, 'meldingen naam ' + bad), bad
        assert json.loads((meldingen / 'installatie.json').read_text(encoding='utf-8'))['nickname'] == 'Tom'
        assert TEXT('nickname_set', nickname='Zoë de Wit-Smet_2') in run(game, 'reports naam  Zoë  de Wit-Smet_2 ')
        assert TEXT('nickname_set', nickname='x' * 30) in run(game, 'meldingen naam ' + 'x' * 30)
        assert TEXT('nickname_removed') in run(game, 'meldingen naam WIS')
        assert TEXT('list_nickname_none') in run(game, 'meldingen naam')
        run(game, 'fout zonder bijnaam')
        assert reports(meldingen)[-1]['nickname'] is None
        assert reports(meldingen)[-1]['install_id'] == first['install_id']
        assert TEXT('nickname_tip') not in run(game, 'fout geen tip meer')
        print('PASS 12: nickname set, shown, refused when invalid, removed with wis')

        # 11. A new install without a nickname: tip after the first report only; nickname first: no tip.
        other = temp / 'ander' / 'meldingen'
        other.parent.mkdir()
        with patch.object(terminal, 'MELDINGEN', other):
            assert TEXT('nickname_removed') in run(game, 'meldingen naam wis')
            assert not other.exists()  # nothing to remove: no ID created
            assert TEXT('nickname_set', nickname='Ann') in run(game, 'meldingen naam Ann')
            output = run(game, 'fout eerste')
            assert TEXT('nickname_tip') not in output
            assert reports(other)[0]['nickname'] == 'Ann'
            assert reports(other)[0]['install_id'] != first['install_id']
        print('PASS 11b: separate install has its own ID; no tip when a nickname is set')

        # 13. Damaged installatie.json: left unchanged, report saved with null identity.
        for number, damage in enumerate((b'{niet json', b'[]', b'{"install_id": "kort", "nickname": null}',
                       b'{"install_id": "' + b'a' * 32 + b'", "nickname": 5}', b'\xff\xfe')):
            broken = temp / f'kapot-{number}' / 'meldingen'
            broken.mkdir(parents=True)
            (broken / 'installatie.json').write_bytes(damage)
            with patch.object(terminal, 'MELDINGEN', broken):
                damaged_text = TEXT('identity_damaged', path=(broken / 'installatie.json').resolve())
                output = run(game, 'fout met kapotte id')
                assert TEXT('saved', count=1) in output and damaged_text in output
                assert TEXT('nickname_tip') not in output
                record = reports(broken)[-1]
                assert record['install_id'] is None and record['nickname'] is None
                assert damaged_text in run(game, 'meldingen')
                assert damaged_text in run(game, 'meldingen naam Tom')
                assert damaged_text in run(game, 'meldingen naam wis')
                assert (broken / 'installatie.json').read_bytes() == damage
                assert sorted(p.name for p in broken.iterdir()) == ['fouten.jsonl', 'installatie.json']
        print('PASS 13: damaged installatie.json left unchanged, reports saved without identity')

        # 9. meldingen/ cannot be written: write_failed, the game goes on.
        blocked = temp / 'geblokkeerd'
        blocked.write_text('dit is een bestand, geen map', encoding='utf-8')
        with patch.object(terminal, 'MELDINGEN', blocked):
            output = run(game, 'fout kan niet opslaan')
            assert TEXT('write_failed', error='').split('(')[0] in output
            assert TEXT('saved', count=1) not in output
            assert 'write_failed' not in output
            assert TEXT('write_failed', error='').split('(')[0] in run(game, 'meldingen naam Tom')
            assert terminal.ROOMS['r0_0_0']['name'] in run(game, 'kijk')
        if os.geteuid() != 0:
            readonly = temp / 'alleen-lezen'
            readonly.mkdir()
            readonly.chmod(0o500)
            try:
                with patch.object(terminal, 'MELDINGEN', readonly):
                    output = run(game, 'fout alleen lezen')
                    assert TEXT('write_failed', error='').split('(')[0] in output
                    assert list(readonly.iterdir()) == []
            finally:
                readonly.chmod(0o700)
        run(game, 'inventaris')
        print('PASS 9: unwritable meldingen/ gives write_failed and the game continues')

        # The commit is read from .git without a subprocess.
        repo = temp / 'repo'
        sha = 'a' * 40
        assert player_reports.read_commit(repo) is None
        (repo / '.git' / 'refs' / 'heads').mkdir(parents=True)
        (repo / '.git' / 'HEAD').write_text('ref: refs/heads/main\n', encoding='utf-8')
        assert player_reports.read_commit(repo) is None
        (repo / '.git' / 'packed-refs').write_text(f'# pack-refs\n{"b" * 40} refs/heads/main\n', encoding='utf-8')
        assert player_reports.read_commit(repo) == 'b' * 40
        (repo / '.git' / 'refs' / 'heads' / 'main').write_text(sha + '\n', encoding='utf-8')
        assert player_reports.read_commit(repo) == sha
        (repo / '.git' / 'HEAD').write_text('c' * 40 + '\n', encoding='utf-8')
        assert player_reports.read_commit(repo) == 'c' * 40
        worktree = temp / 'worktree'
        worktree.mkdir()
        (worktree / '.git').write_text(f'gitdir: {repo / ".git"}\n', encoding='utf-8')
        assert player_reports.read_commit(worktree) == 'c' * 40
        print('PASS commit: read from .git HEAD, loose and packed refs, worktree; None without .git')
    finally:
        patches.stop()

    # 14. The real launcher, in a copy: the opening screen prints main_ai_notice once, and a
    # report made there goes to the copy's meldingen/ with the screen log of the session.
    copy = temp / 'kopie'
    copy.mkdir()
    copy_project(copy)
    result = subprocess.run(
        [sys.executable, 'terminal.py'], cwd=copy,
        env={**os.environ, 'NO_COLOR': '1', 'COLUMNS': '80'},
        input='\n'.join(['nieuw', 'Proef', '1', 'mens', 'ontdekkingsreiziger', 'kijk',
                         'meld fout De wegwijzer is onduidelijk', 'meld fout', 'Tweede via de vraag',
                         'meldingen', 'stop', '']),
        capture_output=True, text=True, check=True)
    notice = TERMINAL_TEXT('main_ai_notice')
    assert result.stdout.count(notice) == 1, result.stdout
    assert result.stdout.index(TERMINAL_TEXT('main_print_2')) < result.stdout.index(notice)
    made = reports(copy / 'meldingen')
    assert [r['text'] for r in made] == ['De wegwijzer is onduidelijk', 'Tweede via de vraag']
    assert made[0]['commit'] is None  # a copy without .git
    assert made[0]['commands'] == ['kijk'] and made[0]['room_id'] == 'r0_0_0'
    assert any(terminal.ROOMS['r0_0_0']['name'] in line for line in made[0]['screen'])
    assert not any('\x1b' in line for line in made[0]['screen'])
    assert str((copy / 'meldingen' / 'fouten.jsonl').resolve()) in result.stdout
    assert not (copy / 'saves' / 'meldingen').exists()
    print('PASS 14: opening screen prints the AI notice once; launcher reports go to its meldingen/')

    # 15. The content validator passes with the new keys; the help page loads.
    validation = subprocess.run([sys.executable, str(ROOT / 'tools' / 'validate_content.py')],
                                cwd=ROOT, capture_output=True, text=True)
    assert validation.returncode == 0, validation.stdout + validation.stderr
    with redirect_stdout(StringIO()) as page:
        game_help.command('fout')
    assert 'meld fout <tekst>' in page.getvalue() and 'report <tekst>' in page.getvalue()
    assert 'meldingen naam <bijnaam>' in page.getvalue()
    print('PASS 15: content validation passes; help fout loads')

    # 16. tools/player_reports.py on temporary folders only.
    spec = importlib.util.spec_from_file_location('player_reports_tool', ROOT / 'tools' / 'player_reports.py')
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    inbox = temp / 'tool' / 'meldingen'
    (inbox / 'ontvangen').mkdir(parents=True)

    def report_record(number, room, quest, nickname, install, text, created='2026-12-01T10:00:00+01:00'):
        return {'id': f'{number:032x}', 'created': created, 'install_id': install, 'nickname': nickname,
                'release': 'r', 'commit': None, 'save_version': 6, 'room_id': room, 'room_name': room.upper(),
                'area': 0, 'clock': {'day': 0, 'minute': 480},
                'quest': {'id': quest, 'label': 'Q', 'progress': '[1/2]', 'done': False} if quest else None,
                'quest_state': None, 'screen': ['regel een', '', 'regel twee'], 'commands': ['kijk'],
                'text': text, 'form': 'fout'}

    tom, ann = 'f' * 32, 'e' * 32
    own = [report_record(1, 'r0_0_0', None, 'Tom', tom, 'Geheime tekst één'),
           report_record(2, 'fd_wd_gate', 'case:kruid', 'Tom', tom, 'Lidwoord fout', '2026-11-20T09:00:00+01:00'),
           report_record(3, 'fd_wd_gate', 'case:kruid', None, ann, 'Prijs klopt niet')]
    (inbox / 'fouten.jsonl').write_text(
        '\n'.join(json.dumps(r, ensure_ascii=False) for r in own) + '\n{kapot\n[1, 2]\n\n', encoding='utf-8')
    (inbox / 'ontvangen' / 'ann-2026-12-01.jsonl').write_text(
        json.dumps(own[2], ensure_ascii=False) + '\n'
        + json.dumps(report_record(4, 'r0_0_0', None, None, ann, 'Uitgang werkt niet')) + '\n', encoding='utf-8')
    warnings = []
    loaded = tool.load_reports(inbox, warnings.append)
    assert [r['id'][-1] for r in loaded] == ['1', '2', '3', '4']  # duplicate ID merged
    assert len(warnings) == 2 and 'fouten.jsonl:4' in warnings[0] and 'fouten.jsonl:5' in warnings[1]
    triage_path = temp / 'tool' / 'quality' / 'player_reports.json'
    triage = tool.load_triage(triage_path)
    listing = tool.format_list(loaded, triage)
    assert listing.splitlines()[0] == '4 report(s)'
    assert listing.index('Quest (no tracked quest) (2)') < listing.index('Quest case:kruid (2)')
    assert 'Room fd_wd_gate FD_WD_GATE (2)' in listing and 'Room r0_0_0 R0_0_0 (2)' in listing
    assert 'Tom [new] Lidwoord fout' in listing and 'eeeeeeee [new] Prijs klopt niet' in listing
    assert [r['text'] for r in tool.select(loaded, triage, sender='tom')] == ['Geheime tekst één', 'Lidwoord fout']
    assert [r['id'][-1] for r in tool.select(loaded, triage, sender='eeee')] == ['3', '4']
    assert tool.select(loaded, triage, sender='Tomas') == []
    from datetime import date
    assert [r['id'][-1] for r in tool.select(loaded, triage, since=date(2026, 11, 25))] == ['1', '3', '4']
    shown = tool.format_show(tool.find(loaded, '0' * 31 + '2'), triage)
    assert 'Lidwoord fout' in shown and '| regel twee' in shown and 'case:kruid' in shown
    brief = tool.format_brief(tool.find(loaded, '0' * 31 + '2'))
    assert '`fd_wd_gate`' in brief and '`case:kruid`' in brief and '> Lidwoord fout' in brief
    assert 'regel twee' in brief and (DATA_DIR / 'narrative_cases.json').relative_to(PROJECT_ROOT).as_posix() in brief
    try:
        tool.find(loaded, '0')
    except tool.ToolError as error:
        assert 'matches 4' in str(error)
    else:
        raise AssertionError('ambiguous prefix accepted')

    def cli(*args):
        return subprocess.run([sys.executable, str(ROOT / 'tools' / 'player_reports.py'),
                               '--reports', str(inbox), '--triage', str(triage_path), *args],
                              cwd=temp, capture_output=True, text=True)

    result = cli('status', '0' * 31 + '2', 'accepted', '--note', 'de/het error at the gate', '--todo', '41')
    assert result.returncode == 0, result
    result = cli('status', '0' * 31 + '1', 'rejected')
    assert result.returncode == 0, result
    assert cli('status', '9' * 32, 'fixed').returncode == 2
    assert cli('status', '0' * 31 + '1', 'gedaan').returncode == 2
    raw = triage_path.read_text(encoding='utf-8')
    for secret in ('Geheime', 'Lidwoord fout', 'Prijs', 'Tom', tom, ann, 'regel', 'kijk', 'FD_WD_GATE'):
        assert secret not in raw, secret
    data = json.loads(raw)
    assert data['reports'][f'{2:032x}'] == {'status': 'accepted', 'updated': date.today().isoformat(),
                                             'room_id': 'fd_wd_gate', 'quest_id': 'case:kruid',
                                             'summary': 'de/het error at the gate', 'todo': 41}
    assert data['reports'][f'{1:032x}']['quest_id'] is None
    assert sorted(p.name for p in triage_path.parent.iterdir()) == ['player_reports.json']
    result = cli('status', '0' * 31 + '2', 'fixed')
    assert json.loads(triage_path.read_text(encoding='utf-8'))['reports'][f'{2:032x}']['todo'] == 41
    result = cli('list', '--status', 'new')
    assert result.returncode == 0 and '2 report(s)' in result.stdout and 'Lidwoord' not in result.stdout
    assert 'not valid JSON' in result.stderr
    result = cli('list', '--from', 'Tom')
    assert '[fixed] Lidwoord fout' in result.stdout and '[rejected] Geheime' in result.stdout
    result = cli('brief', '0' * 31 + '3', '0' * 31 + '4')
    assert result.returncode == 0 and 'Prijs klopt niet' in result.stdout and 'Uitgang werkt niet' in result.stdout
    assert cli('show', '0' * 31 + '3').stdout.count('Prijs klopt niet') == 1
    print('PASS 16: tool groups, merges duplicates, skips bad lines, filters, writes only the triage file')

    # Step 17 runs the game again: the temporary SAVES and MELDINGEN patches (stopped above) must be
    # active, or the commands would write into the project's real meldingen/ and saves/.
    patches.start()
    try:
        # 17. Review CR1-1..3: help aliases, unencodable text, control characters in received reports.
        def help_page(topic):
            with redirect_stdout(StringIO()) as page:
                game_help.command(topic)
            return page.getvalue()

        for alias in ('meld', 'report', 'meldingen', 'reports'):
            assert help_page(alias) == help_page('fout') != '', alias

        before = tree(meldingen)
        before_lines = reports(meldingen)
        output = run(game, 'fout een lelijke \udcff tekst')
        assert TEXT('write_failed', error='').split('(')[0] in output, output
        assert 'Traceback' not in output and tree(meldingen) == before and reports(meldingen) == before_lines
        output = run(game, 'kijk')  # the game continues
        assert output.strip()
        with patch.object(player_reports, 'valid_nickname', return_value='Zj\udcffoske'):
            output = run(game, 'meldingen naam Zjoske')
        assert TEXT('write_failed', error='').split('(')[0] in output, output
        assert tree(meldingen) == before  # no partial identity file, no leftover temporary file
        output = run(game, 'meldingen naam Zj\udcffoske')  # rejected earlier as an invalid nickname
        assert TEXT('nickname_invalid') in output and tree(meldingen) == before

        hostile = report_record(9, 'r0_0_0', None, '\x1b[31mTom\x07', 'd' * 32, 'rood \x1b[31mtekst\x1b[0m\x00 en\rmeer')
        hostile['screen'] = ['\x1b]0;titel\x07regel\x1b[2J een', 'regel twee\x1b[1;1H']
        hostile['commands'] = ['kijk\x1b[31m', 'ga\x08\x08 noord']
        hostile['room_name'] = 'Zaal\x1b[31m'
        for text in (tool.format_list([hostile], {'reports': {}}), tool.format_show(hostile, {'reports': {}}),
                     tool.format_brief(hostile)):
            assert not any(ord(c) < 32 and c != '\n' or ord(c) == 127 for c in text), repr(text)
            assert '[31m' not in text and '[2J' not in text and 'titel' not in text
        shown = tool.format_show(hostile, {'reports': {}})
        assert '  | regel een' in shown and '  | regel twee' in shown and 'rood tekst' in shown
        print('PASS 17: help aliases, unencodable text, control characters stripped in the tool')
    finally:
        patches.stop()

assert PROJECT_REPORTS.exists() == project_reports_before
assert stat_listing(PROJECT_REPORTS) == project_reports_listing, 'project meldingen/ changed'
assert stat_listing(PROJECT_SAVES) == project_saves_listing, 'project saves/ changed'
assert (PROJECT_TRIAGE.read_bytes() if PROJECT_TRIAGE.exists() else None) == project_triage_before
print('PASS player reports: project meldingen/ and quality/player_reports.json untouched')
