"""Saves made by the museum quest before scenarios still load and finish as the spec says.

The old saves are made by the frozen pre-extraction module (tests/fixtures/museum_visit_before.py.txt)
through the real Game, then loaded with the current module:
- a save with a draft (`draft: True`) hands in as the correct s1 plan, pays once, keeps the legacy attempts;
- a completed save shows the s1 plan on the board, pays nothing again, and Ivo gives `request_done`;
- a save with only Ivo's `request` read plays scenario s1;
- a save with one wrong old attempt and no draft keeps counting from that attempt;
- a save with only the board read draws a scenario like a new game;
- a round-1 save (four scenarios, draft stored morning group first) hands in correctly, and its
  format-error count reaches the evidence;
- a round-2/3 save with a free-text draft (a list of groups, in the player's order) hands in, or is
  discarded by `quest plan` (Ada's interview, docs/museum_interview_flow.md), and a save without a
  scenario still plays s1;
- a half-finished interview survives save and reload and continues at the same question.
Old evidence entries stay as they are. A draft the interview did not make (no `interview_draft`
marker: a free-text list draft or `draft: True`) is handed in with the free-text evidence
(`feedback.assessment_limits`, no `answer_mode`; CR-I1-1); a first try in s1-s4 gets `feedback.result`,
in s5-s8 `result_first_try_exception` (the threshold decided nothing there, PT3-1).
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal  # noqa: E402
from taalreiziger.quests import museum_visit as museum, quest_system  # noqa: E402

feedback = museum.CONTENT.feedback
text = museum.CONTENT.text
S1_PLAN = museum.plan_text(museum.LEGACY_PLAN)
INTERVIEW_S1 = ('quest plan', 'quest antwoord zes', 'quest antwoord nee', 'quest antwoord vier', 'quest antwoord ja')

original = ModuleType('museum_visit_before_extraction')
fixture = ROOT / 'tests/fixtures/museum_visit_before.py.txt'
exec(compile(fixture.read_text(encoding='utf-8'), str(fixture), 'exec'), vars(original))
assert original.KEY == museum.KEY and original.REWARD == museum.REWARD == 24


def run(game, *commands):
    output = StringIO()
    with redirect_stdout(output):
        for command in commands:
            assert game.run(command), command
    return output.getvalue()


def old_save(slot, *commands):
    """Play `commands` with the old module from the museum hall and return the saved state."""
    state = terminal.fresh()
    state['room'] = museum.START
    state['foundation'].pop('purse', None)
    state['foundation']['coins'] = 0     # the old save shape: converted on load
    terminal.persist(slot, state)
    with patch.dict(quest_system.LOCAL_QUESTS, {museum.KEY: original}):
        run(terminal.Game(slot), 'quest neem Een bezoek voor twee groepen', *commands)
    envelope = json.loads((terminal.SAVES / f'{slot}.json').read_text(encoding='utf-8'))
    assert envelope['version'] == 6
    return envelope['state']


SOURCES = ('onderzoek bezoekbord', 'zuid', 'praat ivo over groepsbezoek', 'noord')

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):

    # 1. An old save with a draft: one wrong answer, then the right one, not yet handed in.
    made = old_save('draft', *SOURCES, 'quest plan ja nee', 'quest plan nee ja')
    assert made['foundation']['museum_visit'] == {'notice': True, 'request': True, 'attempts': 2, 'draft': True}
    g = terminal.Game('draft')
    assert museum.progress(g.s) == text('progress_draft')
    out = run(g, 'quest inleveren')
    assert out.splitlines() == [
        feedback('handin_ok'), feedback('outcome_ok', size='zes', hour=10),
        feedback('outcome_ok', size='vier', hour=14), feedback('paid', amount=24)], out
    task = museum.state(g.s)
    assert task == {'notice': True, 'request': True, 'attempts': 2, 'complete': True, 'scenario': 's1',
                    'plan': museum.LEGACY_PLAN}, task
    assert g.s['foundation']['learning_evidence'] == [{
        'task': museum.KEY, 'scenario': 's1', 'attempts': 2, 'first_try': False, 'errors': [], 'format_errors': 0,
        'verification': 'verified', 'result': feedback('result_after_retry', attempts=2),
        'assessment_limits': feedback('assessment_limits'), 'threshold_tested': True}]
    g = terminal.Game('draft')
    assert feedback('completed') in run(g, 'quest inleveren')
    assert purse.purse_value(g.s['foundation']) == 24 and g.s['foundation']['profession_xp']['geleerde'] == 1
    assert run(g, 'onderzoek bezoekbord').strip() == text('planning_display', notice=museum.NOTICE, plan=S1_PLAN)

    # 1b. The same with the right answer on the first try.
    old_save('draft_first', *SOURCES, 'quest plan zonder met')
    g = terminal.Game('draft_first')
    run(g, 'quest inleveren')
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert (evidence['attempts'], evidence['first_try'], evidence['result']) == (1, True, feedback('result'))
    assert evidence['assessment_limits'] == feedback('assessment_limits') and 'answer_mode' not in evidence

    # 2. An old completed save.
    made = old_save('complete', *SOURCES, 'quest plan nee ja', 'quest inleveren')
    old_evidence = deepcopy(made['foundation']['learning_evidence'])
    assert [entry['task'] for entry in old_evidence] == [museum.KEY] and purse.purse_value(made['foundation']) == 24
    g = terminal.Game('complete')
    assert run(g, 'onderzoek bezoekbord').strip() == text('planning_display', notice=museum.NOTICE, plan=S1_PLAN)
    assert run(g, 'quest inleveren').strip() == feedback('completed')
    assert run(g, 'quest plan zes 10 nee, vier 14 ja').strip() == feedback('completed')
    assert run(g, 'zuid', 'praat ivo over groepsbezoek').strip().endswith(text('request_done'))
    g = terminal.Game('complete')
    assert purse.purse_value(g.s['foundation']) == 24 and g.s['foundation']['profession_xp']['geleerde'] == 1
    assert g.s['foundation']['learning_evidence'] == old_evidence
    assert quest_system.done(g.s, museum.KEY)

    # 3. An old save with only Ivo's request read: scenario s1.
    made = old_save('request', 'zuid', 'praat ivo over groepsbezoek', 'noord')
    assert made['foundation']['museum_visit'] == {'request': True}
    with patch.object(museum, 'RANDOM', Random(3)):  # seed 3 would draw s4; a legacy save must not draw
        g = terminal.Game('request')
        assert museum.progress(g.s) == text('progress_sources', count=1)
        assert run(g, 'zuid', 'praat ivo over groepsbezoek').strip().endswith(museum.REQUESTS['s1'])
    assert museum.state(g.s)['scenario'] == 's1'
    run(g, 'noord', 'onderzoek bezoekbord', *INTERVIEW_S1)
    assert feedback('handin_ok') in run(g, 'quest inleveren')
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert (evidence['scenario'], evidence['attempts'], evidence['first_try']) == ('s1', 1, True)

    # 4. An old save with one wrong old attempt and no draft: the old attempt still counts.
    made = old_save('attempt', *SOURCES, 'quest plan ja nee')
    assert made['foundation']['museum_visit'] == {'notice': True, 'request': True, 'attempts': 1}
    g = terminal.Game('attempt')
    run(g, *INTERVIEW_S1, 'quest inleveren')
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert (evidence['scenario'], evidence['attempts'], evidence['first_try']) == ('s1', 2, False)
    assert purse.purse_value(g.s['foundation']) == 24

    # 5. An old save with only the board read has no scenario yet: it draws one like a new game.
    made = old_save('notice', 'onderzoek bezoekbord')
    assert made['foundation']['museum_visit'] == {'notice': True}
    with patch.object(museum, 'RANDOM', Random(3)):  # seed 3 draws s4
        g = terminal.Game('notice')
        assert run(g, 'zuid', 'praat ivo over groepsbezoek').strip().endswith(museum.REQUESTS['s4'])
    assert museum.state(g.s)['scenario'] == 's4'

    # 6. Round-1 saves (commit 07bfa28): scenarios s1-s4, the draft stored morning group first
    # whatever the player typed, format errors counted in the task only. They hand in as before.
    for slot, code, draft in (('r1_s2', 's2', [[7, 10, True], [4, 14, True]]),
                              ('r1_s3', 's3', [[6, 10, False], [5, 14, True]]),
                              ('r1_s4_reversed', 's4', [[5, 14, True], [7, 10, True]])):
        state = terminal.fresh()
        state['room'] = museum.START
        state['foundation'].pop('purse', None)
        state['foundation']['coins'] = 0     # the old save shape: converted on load
        state['acceptedQuests'] = [museum.KEY]
        state['trackedQuest'] = museum.KEY
        state['foundation']['museum_visit'] = {'scenario': code, 'notice': True, 'request': True, 'draft': draft,
                                               'format_errors': 3}
        terminal.persist(slot, state)
        g = terminal.Game(slot)
        assert museum.progress(g.s) == text('progress_draft')
        out = run(g, 'quest inleveren')
        assert out.splitlines()[1:3] == [feedback('outcome_ok', size=museum.SIZE_WORDS[size], hour=hour)
                                         for size, hour, _ in draft], (slot, out)
        evidence = g.s['foundation']['learning_evidence'][-1]
        assert (evidence['scenario'], evidence['attempts'], evidence['first_try'], evidence['format_errors']) == (
            code, 1, True, 3), slot
        # A free-text draft: the old evidence texts, no interview answer mode (CR-I1-1).
        assert (evidence['result'], evidence['assessment_limits']) == (
            feedback('result'), feedback('assessment_limits')) and 'answer_mode' not in evidence, slot
        assert purse.purse_value(g.s['foundation']) == 24 and museum.state(g.s)['plan'] == draft
    # A round-1 save with a failed plan and old error codes keeps them; the board shows the failed plan.
    state = terminal.fresh()
    state['room'] = museum.START
    state['acceptedQuests'] = [museum.KEY]
    state['trackedQuest'] = museum.KEY
    state['foundation']['museum_visit'] = {'scenario': 's1', 'notice': True, 'attempts': 1, 'errors': ['time'],
                                           'failed_plan': [[6, 14, False], [4, 10, True]]}
    terminal.persist('r1_failed', state)
    g = terminal.Game('r1_failed')
    assert run(g, 'onderzoek bezoekbord').strip() == text(
        'planning_display_failed', notice=museum.NOTICE, plan=museum.plan_text([[6, 14, False], [4, 10, True]]))
    run(g, 'zuid', 'praat ivo over groepsbezoek', 'noord', *INTERVIEW_S1, 'quest inleveren')
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert (evidence['attempts'], evidence['errors'], evidence['format_errors']) == (2, ['time'], 0)

    # 7. Round-2/3 saves: a free-text draft, a list of groups in the player's order (afternoon group
    # first here), with format errors and no `interview` key. It hands in as before ...
    def round3(slot, **task):
        state = terminal.fresh()
        state['room'] = museum.START
        state['foundation'].pop('purse', None)
        state['foundation']['coins'] = 0     # the old save shape: converted on load
        state['acceptedQuests'] = [museum.KEY]
        state['trackedQuest'] = museum.KEY
        state['foundation']['museum_visit'] = {'notice': True, 'request': True, **task}
        terminal.persist(slot, state)
        return terminal.Game(slot)

    reversed_s5 = [[6, 14, True], [4, 10, False]]
    g = round3('r3_draft', scenario='s5', draft=reversed_s5, format_errors=2)
    assert museum.progress(g.s) == text('progress_draft')
    assert run(g, 'quest lees').splitlines()[-1] == text('interview_readback', plan=museum.plan_text(reversed_s5))
    assert run(g, 'quest antwoord zes').strip() == feedback('interview_already_done')
    out = run(g, 'quest inleveren')
    assert out.splitlines()[:3] == [feedback('handin_ok'), feedback('outcome_ok', size='zes', hour=14),
                                    feedback('outcome_ok', size='vier', hour=10)], out
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert evidence == {
        'task': museum.KEY, 'scenario': 's5', 'attempts': 1, 'first_try': True, 'errors': [], 'format_errors': 2,
        'verification': 'verified', 'result': feedback('result_first_try_exception'),
        'assessment_limits': feedback('assessment_limits'), 'threshold_tested': False}, evidence
    assert museum.state(g.s)['plan'] == reversed_s5 and purse.purse_value(g.s['foundation']) == 24
    assert purse.purse_value(terminal.Game('r3_draft').s['foundation']) == 24
    # ... a wrong one fails as before ...
    g = round3('r3_wrong', scenario='s2', draft=[[4, 14, True], [7, 10, False]], attempts=1, errors=['time'])
    out = run(g, 'quest inleveren')
    assert feedback('handin_wrong') in out and museum.state(g.s)['errors'] == ['time', 'threshold_missed']
    assert museum.state(g.s)['attempts'] == 2 and 'draft' not in museum.state(g.s)
    # ... and `quest plan` discards it (and `draft: True`) for a new sheet; counts carry over.
    for slot, draft in (('r3_restart', [[4, 14, True], [6, 10, False]]), ('r0_restart', True)):
        g = round3(slot, draft=draft, attempts=1, format_errors=4, errors=['time'], failed_plan=[[6, 14, False],
                                                                                                [4, 10, True]])
        out = run(g, 'quest plan zes 10 nee, vier 14 ja').splitlines()
        assert out[:3] == [feedback('interview_restart'), feedback('interview_plan_text_ignored'),
                           text('interview_start')], out
        task = museum.state(g.s)
        assert 'draft' not in task and task['interview'] == [] and task['format_errors'] == 4, slot
        assert task['failed_plan'] == [[6, 14, False], [4, 10, True]]
        run(g, *INTERVIEW_S1[1:], 'quest inleveren')
        evidence = g.s['foundation']['learning_evidence'][-1]
        # No scenario in the save: s1, as for every save from before scenarios.
        assert (evidence['scenario'], evidence['attempts'], evidence['errors'], evidence['format_errors']) == (
            's1', 2, ['time'], 4), (slot, evidence)
        # The new sheet is the interview's: its evidence says so.
        assert evidence['answer_mode'] == 'interview', slot
        assert evidence['assessment_limits'] == feedback('assessment_limits_interview'), slot
    # A save without a scenario and without a draft defaults to s1 too (it has a source read).
    g = round3('r3_no_scenario')
    run(g, *INTERVIEW_S1, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'][-1]['scenario'] == 's1' and purse.purse_value(g.s['foundation']) == 24

    # 8. A half-finished interview survives save and reload and continues at the same question.
    g = round3('half', scenario='s7')
    run(g, 'quest plan', 'quest antwoord vijf', 'quest antwoord nee')
    envelope = json.loads((terminal.SAVES / 'half.json').read_text(encoding='utf-8'))
    assert envelope['state']['foundation']['museum_visit']['interview'] == [5, False]
    g = terminal.Game('half')
    assert run(g, 'quest antwoord').splitlines() == [text('interview_ask_size', hour=14),
                                                     text('interview_format_size')]
    run(g, 'quest antwoord zes')
    g = terminal.Game('half')
    assert run(g, 'quest antwoord ja').splitlines()[0] == text('interview_echo_booked', size='zes')
    g = terminal.Game('half')
    assert museum.state(g.s)['draft'] == [[5, 10, False], [6, 14, True]] and 'interview' not in museum.state(g.s)
    # The marker survives the reload, so the evidence is the interview's (CR-I1-1).
    assert museum.state(g.s)['interview_draft'] is True
    assert feedback('handin_ok') in run(g, 'quest inleveren')
    evidence = g.s['foundation']['learning_evidence'][-1]
    assert (evidence['answer_mode'], evidence['result']) == ('interview', feedback('result_first_try_exception'))
    assert 'interview_draft' not in museum.state(g.s)
    # A damaged interview list counts as no interview: `quest plan` starts a new one.
    for number, damaged in enumerate(([6, False, 4, True], ['zes'], [6, 'nee'], [True], [10], {'step': 1}, None)):
        g = round3(f'damaged_{number}', scenario='s1', interview=damaged)
        assert museum.progress(g.s) == text('progress_sources', count=2), damaged
        assert run(g, 'quest antwoord zes').strip() == feedback('interview_not_started'), damaged
        assert run(g, 'quest inleveren').strip() == feedback('interview_need_plan'), damaged
        assert run(g, 'quest plan').splitlines()[0] == text('interview_start'), damaged
        assert museum.state(g.s)['interview'] == []

print('PASS: old museum saves (draft, completed, request only, one old attempt, board only, round-1 drafts and '
      'failed plans, free-text drafts, no scenario) load and finish as specified, pay once and keep old evidence; '
      'a half-finished interview continues after reload')
