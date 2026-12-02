"""Museum quest `museum:guided_visit`: Ada's interview, judging, evidence, sources and commands.

Spec: docs/museum_interview_flow.md (writer, 2026-12-01), from Marcio's decision of 2026-12-01
(structured short answers instead of free-text grading). Covered: every accepted and refused
answer form (spec section 3) with its message, the question again and one more format error;
the echo sentences and the read-back; a full interview and hand-in in all eight scenarios;
restarting (`quest plan` with an interview, a draft or old plan text); `quest antwoord` before
`quest plan` and after the last question; an empty `quest antwoord`; `quest inleveren` during the
interview; `quest lees`; reload at every step; every outcome and tip; unknown sizes judged at
hand-in; the evidence (PT3-1: threshold credited only in s1-s4); `quest stand` in every state
(PT3-4); the invitation after reading the board before acceptance (PT3-5); the CR1-1 check that
the interview is blind to the scenario. Round 2 (Marcio's decision: a closed list of frames and
tails, honest refusals): every frame, unit and tail read from the content file, contradictory
pairs, hours typed as sizes (`om 10 uur`, `10u`), sized 10/14 out of range, `één`, `dertig`,
zero-padded digits and trailing commas (CR-I1-2, CR-I1-3); the interview-draft marker (CR-I1-1);
the interview before the draft everywhere (CR-I1-4); `quest antwoord` after a failed hand-in
(TAAL-I1-3); `quest lees` during the interview (TAAL-I1-9); `quest antwoord` with another quest
tracked (CR-I1-5, current behaviour). Randomness is injected.
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal  # noqa: E402
from taalreiziger.quests import museum_counts, museum_visit as museum, quest_system  # noqa: E402

feedback = museum.CONTENT.feedback
text = museum.CONTENT.text
CORRECT = {  # scenario -> the correct draft, morning group first
    code: [[morning, 10, morning > 6], [afternoon, 14, True]]
    for code, (morning, afternoon) in museum.SCENARIOS.items()
}
assert CORRECT == {
    's1': [[6, 10, False], [4, 14, True]], 's2': [[7, 10, True], [4, 14, True]],
    's3': [[6, 10, False], [5, 14, True]], 's4': [[7, 10, True], [5, 14, True]],
    's5': [[4, 10, False], [6, 14, True]], 's6': [[4, 10, False], [7, 14, True]],
    's7': [[5, 10, False], [6, 14, True]], 's8': [[5, 10, False], [7, 14, True]],
}
SEEDS = {'s1': 2, 's2': 6, 's3': 1, 's4': 3, 's5': 5, 's6': 7, 's7': 0, 's8': 9}  # scenario -> seed drawing it
WORDS = {2: 'twee', 3: 'drie', 4: 'vier', 5: 'vijf', 6: 'zes', 7: 'zeven', 8: 'acht', 9: 'negen', 11: 'elf',
         12: 'twaalf'}
assert museum.SIZE_WORDS == WORDS and museum.ALL_SIZES == tuple(WORDS)
# PT3-1: the threshold decides the morning group's booking in s1-s4 only.
assert museum.THRESHOLD_TESTED == {'s1', 's2', 's3', 's4'}

# What Ada prints, line by line.
START = [text('interview_start')]
ASK_10 = [text('interview_ask_size', hour=10), text('interview_format_size')]
ASK_14 = [text('interview_ask_size', hour=14), text('interview_format_size')]


def ask_booking(size):
    return [text('interview_ask_booking', size=WORDS[size]), text('interview_format_booking')]


def echo_size(size, hour):
    return [text('interview_echo_size', size=WORDS[size], hour=hour)]


def echo_booking(size, booked):
    return [text('interview_echo_booked' if booked else 'interview_echo_not_booked', size=WORDS[size])]


def readback(plan):
    return [text('interview_readback', plan=museum.plan_text(plan))]


def question(step, answers=()):
    """The question and format line of step 0-3, given the answers so far."""
    return [ASK_10, ask_booking(answers[0]) if answers else None, ASK_14,
            ask_booking(answers[2]) if len(answers) > 2 else None][step]


def run(game, *lines):
    output = StringIO()
    with redirect_stdout(output):
        for line in lines:
            assert game.run(line), line
    return output.getvalue()


def lines(game, *commands):
    return run(game, *commands).splitlines()


def answers_for(plan):
    """The four `quest antwoord` commands for a plan (morning group first)."""
    (size_10, _, booked_10), (size_14, _, booked_14) = plan
    yes = {True: 'ja', False: 'nee'}
    return [f'quest antwoord {size_10}', f'quest antwoord {yes[booked_10]}', f'quest antwoord {WORDS[size_14]}',
            f'quest antwoord {yes[booked_14]}']


def interview(game, plan):
    """Start the interview and answer the four questions for `plan`; return the output lines."""
    return lines(game, 'quest plan', *answers_for(plan))


def expected_interview(plan):
    (size_10, _, booked_10), (size_14, _, booked_14) = plan
    return (START + ASK_10 + echo_size(size_10, 10) + ask_booking(size_10) + echo_booking(size_10, booked_10)
            + ASK_14 + echo_size(size_14, 14) + ask_booking(size_14) + echo_booking(size_14, booked_14)
            + readback(plan))


def game_at(slot, scenario=None, sources=True, accepted=True, room=museum.START, **task):
    save = terminal.fresh()
    save['room'] = room
    save['foundation']['purse'] = purse.from_legacy(0)
    if accepted:
        save['acceptedQuests'] = [museum.KEY]
        save['trackedQuest'] = museum.KEY
    state = save['foundation'].setdefault('museum_visit', {})
    if scenario:
        state['scenario'] = scenario
    if sources:
        state.update(notice=True, request=True)
    state.update(task)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def evidence_for(code, attempts=1, errors=(), format_errors=0):
    if attempts > 1:
        result = feedback('result_after_retry', attempts=attempts)
    elif code in ('s1', 's2', 's3', 's4'):
        result = feedback('result_first_try_threshold')
    else:
        result = feedback('result_first_try_exception')
    return {
        'task': museum.KEY, 'scenario': code, 'attempts': attempts, 'first_try': attempts == 1,
        'errors': list(errors), 'format_errors': format_errors, 'verification': 'verified', 'result': result,
        'assessment_limits': feedback('assessment_limits_interview'), 'answer_mode': 'interview',
        'threshold_tested': code in ('s1', 's2', 's3', 's4'),
    }


def stand_step(game):
    """The 'Volgende stap' line of `quest stand`."""
    return [line for line in lines(game, 'quest stand') if line.startswith('Volgende stap')]


def next_step(game, room, command):
    where = quest_system.CONTENT.text('show_quest_status_where', value=game.room_name(room))
    return [quest_system.CONTENT.text('show_quest_status_print_3', where=where, command=command)]


# --- Answer checking (spec section 3), without the game ---
answers = museum.CONTENT.answers
FRAME_LIST = answers('interview_size_frames')
UNITS = answers('interview_size_units')
YES_TAILS, NO_TAILS = answers('interview_yes_tails'), answers('interview_no_tails')
ONE = text('number_een_display')
# The content lists the round-2 contract names (TAAL-I1-1, TAAL-I1-2, PT-I1-2).
assert all(frame.count('{n}') == 1 for frame in FRAME_LIST) and len(museum.FRAMES) == len(set(FRAME_LIST))
assert {'de groep van {n}', 'een groep van {n}', 'het zijn er {n}'} <= set(FRAME_LIST)
assert 'man' in UNITS and 'dertig' in museum.OTHER_NUMBERS and ONE == 'één'
assert 'dat hoeft niet' in NO_TAILS and 'dat moet' in YES_TAILS


def size(typed, earlier=None):
    return museum.check_size(museum.normalise(typed), earlier)


def booking(typed):
    return museum.check_booking(museum.normalise(typed))


def dressed(form):
    """The same answer with capitals, trailing marks (CR-I1-2: also , and ;), quotes and spaces."""
    return (form, form.upper(), form.capitalize(), f'{form}.', f'{form}!', f'{form},', f'{form};', f'{form}:',
            f'"{form}"', f'‘{form}’.', f'  {form}  ? ', f'({form})')


# Size steps: every listed form of every size: bare, with each unit, in each frame of the content file.
for value, forms in museum.SIZE_FORMS.items():
    assert forms == {str(value), WORDS[value]}, (value, forms)
    for form in forms:
        shapes = [form] + [f'{form} {unit}' for unit in UNITS] + [frame.replace('{n}', form) for frame in FRAME_LIST]
        for shape in shapes:
            for typed in dressed(shape):
                assert size(typed) == (value, None, {}), typed
                other = 2 if value != 2 else 3
                assert size(typed, other) == (value, None, {}), typed
                assert size(typed, value) == (None, 'interview_same_group', {'size': WORDS[value]}), typed
# Zero-padded digits read as their integer (CR-I1-2).
for typed, value in (('06', 6), ('007', 7), ('de groep van 04', 4), ('09 personen', 9), ('012', 12)):
    assert size(typed) == (value, None, {}), typed
# An hour given as a size (CR-I1-3, PT-I1-2): bare, with om / uur / u, as digits or words, zero-padded.
for hour, words in ((10, ('10', 'tien', '010')), (14, ('14', 'veertien'))):
    for word in words:
        for typed in (word, f'om {word}', f'{word} uur', f'om {word} uur', f'{word} u', f'Om {word} uur.'):
            assert size(typed) == (None, 'interview_hour_as_size', {'hour': hour}), typed
            assert size(typed, 6) == (None, 'interview_hour_as_size', {'hour': hour}), typed
    for typed in (f'{hour}u', f'om {hour}u', f'{hour}u.'):
        assert size(typed) == (None, 'interview_hour_as_size', {'hour': hour}), typed
# A 10 or 14 shaped as a size (with a unit or in a frame) is a size out of range, not an hour.
for hour, words in ((10, ('10', 'tien')), (14, ('14', 'veertien'))):
    for word in words:
        for typed in [f'{word} {unit}' for unit in UNITS] + [frame.replace('{n}', word) for frame in FRAME_LIST]:
            assert size(typed) == (None, 'interview_size_out_of_range', {'number': word}), typed
# Any other number: all digits, or a word from interview_other_numbers, bare, with a unit or in a frame.
# Digits are shown without leading zeros; een, één and 1 as één (TAAL-I1-4).
assert {'nul', 'een', 'één', 'dertien', 'twintig', 'dertig'} <= museum.OTHER_NUMBERS
out_of_range = [('0', '0'), ('00', '0'), ('13', '13'), ('15', '15'), ('100', '100'), ('015', '15'),
                ('1', ONE), ('01', ONE)] + [
    (word, ONE if word in ('een', 'één') else word) for word in sorted(museum.OTHER_NUMBERS)]
for word, shown in out_of_range:
    for typed in [word, f'{word} personen', f'{word} man'] + [frame.replace('{n}', word) for frame in FRAME_LIST]:
        assert size(typed) == (None, 'interview_size_out_of_range', {'number': shown}), typed
assert size('Één') == size('E\u0301e\u0301n') == (None, 'interview_size_out_of_range', {'number': ONE})
assert size('dertig.') == (None, 'interview_size_out_of_range', {'number': 'dertig'})
# The tail `zeker` and the frames `de/een groep van {n} mensen` (TODO 5); bare `zeker` stays refused.
for typed in ('ja zeker', 'ja, zeker', 'jawel, zeker', 'Ja, zeker.'):
    assert booking(typed) == (True, None, {}), typed
for typed in ('de groep van zes mensen', 'een groep van zes mensen', 'de groep van 6 mensen'):
    assert size(typed) == (6, None, {}), typed
assert size('de groep van vier mensen') == (4, None, {})
# CR-I2-1: a very long digit string is out of range, not a crash; leading zeros do not count.
for digits in ('9' * 5000, '1' + '0' * 4300, '9' * 10):
    assert size(digits)[1] == 'interview_size_out_of_range', digits[:5]
    assert size(digits)[2]['number'] == digits[:9]
    assert size(f'de groep van {digits}')[1] == 'interview_size_out_of_range'
assert size('0' * 5000 + '6') == (6, None, {})
assert size('0' * 5000) == (None, 'interview_size_out_of_range', {'number': '0'})
# Anything else: more than one word outside a frame, a unit inside a frame that does not name it, a part
# of the day, ja/nee, a time that is no tour hour, a unit alone, a non-ASCII digit, an unknown frame.
invalid_sizes = ('zes zeven', 'zes personen mensen', 'het zijn er vier personen', 'de groep van vier man',
                 'voormiddag', 'ja', 'nee', 'zes uur', 'om zes', '6u', 'om', 'uur',
                 'personen', '6.5', 'zesje', '٦', 'zes-personen', 'de groep van', 'de groep van zes zeven',
                 'de groep is zes', 'groep zes', 'er zijn zes', 'om 10 personen', '10 uur personen', 'tienu')
for typed in invalid_sizes:
    assert size(typed) == (None, 'interview_invalid_size', {}), typed
# Booking steps: the yes or no word alone, or followed (with or without a comma) by a tail from its list.
YES, NO = answers('interview_yes'), answers('interview_no')
for booked, words, tails in ((True, YES, YES_TAILS), (False, NO, NO_TAILS)):
    for word in words:
        for shape in [word] + [f'{word}{gap}{tail}' for tail in tails for gap in (' ', ', ', ',')]:
            for typed in dressed(shape):
                assert booking(typed) == (booked, None, {}), typed
# Contradictory pairs (a yes word with a tail only on the no list, and the reverse) are refused.
contradictions = [f'{word}{gap}{tail}' for words, tails, other in ((YES, NO_TAILS, YES_TAILS), (NO, YES_TAILS, NO_TAILS))
                  for word in words for tail in tails if tail not in other for gap in (' ', ', ')]
assert {'ja, dat hoeft niet', 'nee, dat moet', 'nee met reservatie', 'ja, zonder reservatie'} <= set(contradictions)
for typed in contradictions:
    assert booking(typed) == (None, 'interview_invalid_booking', {}), typed
for typed in ('ja nee', 'nee zeker', 'nee, zeker', 'oké', 'ok', 'zeker', 'wel', 'niet', 'met reservatie', 'zes', '10',
              'misschien', 'j', 'jaa', 'nee, ja', 'jahoor', 'neehoor', 'nee, dat moet niet', 'ja, graag',
              'hoor', 'dat moet', 'ja hoor hoor', 'nee, hoor, dat hoeft niet'):
    assert booking(typed) == (None, 'interview_invalid_booking', {}), typed
# No answer word has two meanings.
lists = list(museum.SIZE_FORMS.values()) + list(museum.HOUR_ANSWERS.values()) + [
    museum.OTHER_NUMBERS, museum.SIZE_UNITS] + list(museum.BOOKING_ANSWERS.values())
for index, first in enumerate(lists):
    for second in lists[index + 1:]:
        assert not first & second, first & second


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):

    # --- All eight scenarios: Ivo's text, the full interview, the echoes, the read-back, hand-in ---
    for code, (morning, afternoon) in museum.SCENARIOS.items():
        g = game_at('scenario_' + code, code, room=museum.GALLERY)
        assert run(g, 'praat ivo over groepsbezoek').strip() == museum.REQUESTS[code]
        assert museum.REQUESTS[code] == text('request_' + code)
        run(g, 'noord')
        plan = CORRECT[code]
        out = interview(g, plan)
        assert out == expected_interview(plan), (code, out)
        task = museum.state(g.s)
        assert task['draft'] == plan and 'interview' not in task, code
        assert museum.progress(g.s) == text('progress_draft')
        out = run(g, 'quest inleveren')
        assert out.splitlines() == [feedback('handin_ok')] + [
            feedback('outcome_ok', size=WORDS[size], hour=hour) for size, hour, _ in plan] + [
            feedback('paid', amount=24)], (code, out)
        assert purse.purse_value(g.s['foundation']) == 24 and museum.REWARD == 24
        assert g.s['foundation']['learning_evidence'] == [evidence_for(code)], code
        task = museum.state(g.s)
        assert task['plan'] == plan and 'draft' not in task and 'interview' not in task
        assert feedback('completed') in run(g, 'quest inleveren') and purse.purse_value(g.s['foundation']) == 24
        for command in ('quest plan', 'quest antwoord zes', 'quest lees'):
            assert run(g, command).strip().endswith(feedback('completed')), command
        assert run(g, 'onderzoek bezoekbord').strip() == text(
            'planning_display', notice=museum.NOTICE, plan=museum.plan_text(plan))
        assert run(g, 'zuid', 'praat ivo over groepsbezoek').strip().endswith(text('request_done'))
    # The example in the spec (s1: zes, nee, 4, ja), with digits and words mixed.
    g = game_at('spec_example', 's1')
    assert lines(g, 'quest plan', 'quest antwoord zes', 'quest antwoord nee', 'quest antwoord 4',
                 'quest antwoord ja') == expected_interview(CORRECT['s1'])
    # Each correct plan is correct in exactly one scenario: no plan solves two.
    for code, plan in CORRECT.items():
        assert [other for other, sizes in museum.SCENARIOS.items()
                if not any(error for _, _, error in museum.judge(plan, sizes))] == [code]
    assert {morning > afternoon for morning, afternoon in museum.SCENARIOS.values()} == {True, False}
    # A 7 at 14 without booking gets the threshold tip (threshold checked first).
    results = museum.judge([[5, 10, False], [7, 14, False]], museum.SCENARIOS['s8'])
    assert results[1] == (feedback('outcome_refused', size='zeven', hour=14),
                          feedback('hint_threshold_missed', size='zeven'), 'threshold_missed')

    # --- Every size 2-9, 11, 12 is echoed and read back with its word, at both hours ---
    g = game_at('all_sizes', 's1')
    for size in museum.ALL_SIZES:
        later = 3 if size == 2 else 2
        out = lines(g, 'quest plan', f'quest antwoord {size}', 'quest antwoord ja', f'quest antwoord {later}',
                    'quest antwoord nee')
        plan = [[size, 10, True], [later, 14, False]]
        assert out[0] == feedback('interview_restart') or size == 2
        assert out[-1:] == readback(plan) and museum.state(g.s)['draft'] == plan, size
        assert echo_size(size, 10)[0] in out and echo_booking(size, True)[0] in out
        out = lines(g, 'quest plan', f'quest antwoord {later}', 'quest antwoord nee', f'quest antwoord {WORDS[size]}',
                    'quest antwoord nee')
        assert echo_size(size, 14)[0] in out and echo_booking(size, False)[0] in out, size
        assert museum.state(g.s)['draft'] == [[later, 10, False], [size, 14, False]]
    assert museum.state(g.s).get('format_errors', 0) == 0 and 'attempts' not in museum.state(g.s)

    # --- Every refused answer: message, the question again, one more format error, same step ---
    refusals = {  # step -> [(answer, expected lines)], with answers 0-2 as given before the step
        0: [(typed, [feedback('interview_hour_as_size', hour=hour)] + ASK_10)
            for typed, hour in (('10', 10), ('tien', 10), ('14', 14), ('veertien', 14), ('10 uur', 10), ('om 10', 10),
                                ('om 10 uur', 10), ('10u', 10), ('tien uur', 10), ('om veertien uur', 14))]
           + [(typed, [feedback('interview_size_out_of_range', number=number)] + ASK_10)
              for typed, number in (('0', '0'), ('1', 'één'), ('15', '15'), ('100', '100'), ('nul', 'nul'),
                                    ('een', 'één'), ('één', 'één'), ('dertien', 'dertien'), ('twintig', 'twintig'),
                                    ('dertig', 'dertig'), ('15 personen', '15'), ('10 personen', '10'),
                                    ('10 man', '10'), ('de groep van tien', 'tien'), ('een groep van een', 'één'))]
           + [(typed, [feedback('interview_invalid_size')] + ASK_10)
              for typed in ('voormiddag', 'ja', 'nee', 'zes zeven', 'het zijn er vier personen', 'zes uur',
                            'personen')],
        1: [(typed, [feedback('interview_invalid_booking')] + ask_booking(6))
            for typed in ('zes', '10', 'oké', 'zeker', 'nee, zeker', 'nee, dat moet', 'ja, dat hoeft niet', 'met reservatie',
                          'niet', 'misschien', 'nee, dat moet niet')],
        2: [(typed, [feedback('interview_same_group', size='zes', other_hour=10, hour=14),
                     text('interview_format_size')]) for typed in ('zes', '6', '06', 'Zes personen.', '"6"',
                                                                   'de groep van zes', 'zes,')]
           + [(typed, [feedback('interview_hour_as_size', hour=hour)] + ASK_14)
              for typed, hour in (('14', 14), ('veertien', 14), ('10', 10), ('tien', 10), ('om 14 uur', 14))]
           + [(typed, [feedback('interview_size_out_of_range', number=typed)] + ASK_14) for typed in ('13', 'zestien')]
           + [(typed, [feedback('interview_invalid_size')] + ASK_14)
              for typed in ('namiddag', 'na de middag', 'ja', 'vier vijf')],
        3: [(typed, [feedback('interview_invalid_booking')] + ask_booking(4))
            for typed in ('vier', 'jaja', 'ja.nee', 'wel', 'geen reservatie', 'ja, zonder reservatie',
                          'nee met reservatie')],
    }
    before = ['quest antwoord zes', 'quest antwoord nee', 'quest antwoord vier']
    for step, cases in refusals.items():
        g = game_at(f'refuse_{step}', 's1')
        run(g, 'quest plan', *before[:step])
        for count, (typed, expected) in enumerate(cases, 1):
            out = lines(g, 'quest antwoord ' + typed)
            assert out == expected, (step, typed, out, expected)
            task = museum.state(g.s)
            assert task['format_errors'] == count and len(task['interview']) == step, (step, typed)
            assert 'attempts' not in task and 'draft' not in task
            # Saved at once: a reload keeps the count and the step.
            assert terminal.Game(f'refuse_{step}').s['foundation']['museum_visit']['format_errors'] == count
        # The step can still be answered.
        right = ['quest antwoord zes', 'quest antwoord nee', 'quest antwoord vier', 'quest antwoord ja'][step]
        out = lines(g, right)
        assert out[0].startswith('Ada schrijft op') and len(museum.state(g.s).get('interview', [0] * 4)) == step + 1
    # The refusals reach the evidence as format errors, not as attempts.
    run(g, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'] == [evidence_for('s1', format_errors=len(refusals[3]))]

    # --- An empty `quest antwoord` repeats the question; nothing counted ---
    g = game_at('empty', 's1')
    run(g, 'quest plan')
    given = []
    for step, answer in enumerate(('zes', 'nee', 'vier', 'ja')):
        assert lines(g, 'quest antwoord') == question(step, given), step
        assert lines(g, 'quest antwoord ""', 'quest antwoord .') == question(step, given) * 2, step
        run(g, 'quest antwoord ' + answer)
        given.append({'zes': 6, 'vier': 4, 'nee': False, 'ja': True}[answer])
    assert 'format_errors' not in museum.state(g.s) and museum.state(g.s)['draft'] == CORRECT['s1']

    # --- `quest antwoord` before `quest plan` and after the last question ---
    g = game_at('antwoord_states', 's1')
    for command in ('quest antwoord zes', 'quest antwoord', 'quest antwoord nee'):
        assert lines(g, command) == [feedback('interview_not_started')], command
    interview(g, CORRECT['s1'])
    for command in ('quest antwoord zes', 'quest antwoord', 'quest antwoord ja'):
        assert lines(g, command) == [feedback('interview_already_done')], command
    task = museum.state(g.s)
    assert task['draft'] == CORRECT['s1'] and 'format_errors' not in task

    # --- `quest inleveren`: during the interview (nothing counted), without a plan ---
    g = game_at('handin_states', 's1')
    assert lines(g, 'quest inleveren') == [feedback('interview_need_plan')]
    run(g, 'quest plan')
    given = []
    for step, (answer, value) in enumerate((('zes', 6), ('nee', False), ('vier', 4), ('ja', True))):
        assert lines(g, 'quest inleveren') == [feedback('interview_handin_early')] + question(step, given), step
        task = museum.state(g.s)
        assert 'attempts' not in task and 'format_errors' not in task and len(task['interview']) == step
        run(g, 'quest antwoord ' + answer)
        given.append(value)
    assert feedback('handin_ok') in run(g, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'] == [evidence_for('s1')]

    # --- `quest plan` restarts: during the interview, after the read-back, with old plan text ---
    g = game_at('restart', 's5')
    assert lines(g, 'quest plan zes 10 nee, vier 14 ja') == (
        [feedback('interview_plan_text_ignored')] + START + ASK_10)
    assert museum.state(g.s)['interview'] == []
    run(g, 'quest antwoord vier', 'quest antwoord nee')
    assert museum.state(g.s)['interview'] == [4, False]
    assert lines(g, 'quest plan') == [feedback('interview_restart')] + START + ASK_10
    assert museum.state(g.s)['interview'] == []
    interview(g, [[6, 10, False], [4, 14, True]])
    assert museum.state(g.s)['draft'] == [[6, 10, False], [4, 14, True]]
    assert lines(g, 'quest plan 4 10 nee') == (
        [feedback('interview_restart'), feedback('interview_plan_text_ignored')] + START + ASK_10)
    task = museum.state(g.s)
    assert 'draft' not in task and task['interview'] == [] and museum.progress(g.s) == text(
        'progress_interview', answered=0, total=4)
    assert interview(g, CORRECT['s5']) == [feedback('interview_restart')] + expected_interview(CORRECT['s5'])
    assert 'attempts' not in museum.state(g.s) and 'format_errors' not in museum.state(g.s)
    run(g, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'] == [evidence_for('s5')]
    # `quest planning` is not `quest plan`; other actions get the usage line.
    g = game_at('usage', 's1')
    for command in ('quest planning', 'quest iets', 'quest antwoorden zes', 'quest inleveren nu'):
        assert lines(g, command) == [feedback('interview_usage')], command
    assert museum.state(g.s) == {'scenario': 's1', 'notice': True, 'request': True}

    # --- `quest lees`: brief and instructions; the current question; the read-back ---
    g = game_at('lees', 's2')
    base = [text('brief'), text('interview_instructions')]
    assert lines(g, 'quest lees')[1:] == base
    run(g, 'quest plan')
    # During the interview: the running instructions, not "typ quest plan" (TAAL-I1-9).
    running = [text('brief'), text('interview_instructions_running')]
    assert lines(g, 'quest lees')[1:] == running + ASK_10
    run(g, 'quest antwoord zeven')
    assert lines(g, 'quest lees')[1:] == running + ask_booking(7)
    run(g, 'quest antwoord ja', 'quest antwoord vier')
    assert lines(g, 'quest lees')[1:] == running + ask_booking(4)
    run(g, 'quest antwoord ja')
    assert lines(g, 'quest lees')[1:] == base + readback(CORRECT['s2'])
    run(g, 'zuid')  # lees works in every room
    assert lines(g, 'quest lees')[1:] == base + readback(CORRECT['s2'])

    # --- Wrong room; sources missing (no interview starts) ---
    g = game_at('room', 's1')
    run(g, 'quest plan', 'zuid')
    for command in ('quest plan', 'quest antwoord zes', 'quest antwoord', 'quest inleveren'):
        assert lines(g, command) == [feedback('wrong_room')], command
    assert museum.state(g.s)['interview'] == []
    g = game_at('no_sources', 's1', sources=False)
    assert lines(g, 'quest plan') == [feedback('read_sources'), feedback('need_notice'), feedback('need_request')]
    assert 'interview' not in museum.state(g.s)
    assert lines(g, 'quest antwoord zes') == [feedback('interview_not_started')]
    run(g, 'onderzoek bezoekbord')
    assert lines(g, 'quest plan zes') == [feedback('read_sources'), feedback('need_request')]
    assert 'interview' not in museum.state(g.s)

    # --- Reload at every step continues at the same question ---
    plan = CORRECT['s4']
    commands = answers_for(plan)
    given = [7, True, 5, True]
    for step in range(4):
        g = game_at(f'reload_{step}', 's4')
        run(g, 'quest plan', *commands[:step])
        g = terminal.Game(f'reload_{step}')
        task = museum.state(g.s)
        assert task['interview'] == given[:step] and 'draft' not in task, step
        assert museum.progress(g.s) == text('progress_interview', answered=step, total=4)
        assert lines(g, 'quest antwoord') == question(step, given[:step]), step
        run(g, *commands[step:])
        g = terminal.Game(f'reload_{step}')
        assert museum.state(g.s)['draft'] == plan and 'interview' not in museum.state(g.s)
        assert feedback('handin_ok') in run(g, 'quest inleveren')
        g = terminal.Game(f'reload_{step}')
        assert g.s['foundation']['learning_evidence'] == [evidence_for('s4')] and purse.purse_value(g.s['foundation']) == 24
        assert feedback('completed') in run(g, 'quest inleveren')
        assert len(terminal.Game(f'reload_{step}').s['foundation']['learning_evidence']) == 1

    # --- Every outcome and tip path, group by group (plans the interview can give: morning first) ---
    paths = [  # (scenario, plan, [(outcome key, fields)], [tips], codes, cleared sources)
        ('s1', [[4, 10, False], [6, 14, True]], [('outcome_missed', {'size': 'vier'}),
         ('outcome_waited', {'size': 'zes'})],
         [feedback('hint_time', size='vier'), feedback('hint_time', size='zes')], ['time', 'time'], ['request']),
        ('s2', [[7, 10, False], [4, 14, True]], [('outcome_refused', {'size': 'zeven', 'hour': 10}),
         ('outcome_ok', {'size': 'vier', 'hour': 14})], [feedback('hint_threshold_missed', size='zeven')],
         ['threshold_missed'], ['notice']),
        ('s3', [[6, 10, False], [5, 14, False]], [('outcome_ok', {'size': 'zes', 'hour': 10}),
         ('outcome_refused', {'size': 'vijf', 'hour': 14})], [feedback('hint_exception_missed')],
         ['exception_missed'], ['notice']),
        ('s1', [[6, 10, True], [4, 14, True]], [('outcome_unneeded', {'size': 'zes', 'hour': 10}),
         ('outcome_ok', {'size': 'vier', 'hour': 14})], [feedback('hint_threshold_strict', size='zes')],
         ['threshold_strict'], ['notice']),
        ('s8', [[7, 10, False], [5, 14, False]], [('outcome_missed', {'size': 'zeven'}),
         ('outcome_waited', {'size': 'vijf'})],
         [feedback('hint_time', size='zeven'), feedback('hint_time', size='vijf')], ['time', 'time'], ['request']),
        ('s6', [[4, 10, True], [7, 14, False]], [('outcome_unneeded', {'size': 'vier', 'hour': 10}),
         ('outcome_refused', {'size': 'zeven', 'hour': 14})],
         [feedback('hint_threshold_strict', size='vier'), feedback('hint_threshold_missed', size='zeven')],
         ['threshold_strict', 'threshold_missed'], ['notice']),
    ]
    for number, (code, plan, outcomes, tips, codes, cleared) in enumerate(paths):
        g = game_at(f'path_{number}', code)
        assert interview(g, plan)[-1:] == readback(plan), number
        out = run(g, 'quest inleveren')
        expected = [feedback('handin_wrong')]
        expected += [museum.CONTENT.feedback(key, **fields) for key, fields in outcomes]
        expected += tips + [feedback('handin_retry')] + [museum.NEEDS[key] for key in cleared]
        assert out.splitlines() == expected, (number, out.splitlines(), expected)
        task = museum.state(g.s)
        assert task['errors'] == codes and task['failed_plan'] == plan and 'draft' not in task, number
        assert task['attempts'] == 1 and purse.purse_value(g.s['foundation']) == 0, number
        assert [key for key in ('notice', 'request') if key not in task] == cleared, number
        assert museum.progress(g.s) == text('progress_sources', count=2 - len(cleared))
        assert lines(g, 'quest inleveren') == [feedback('interview_need_plan')]
        # The failed plan stays crossed out on the board until a plan succeeds.
        board = run(g, 'onderzoek bezoekbord').strip()
        assert board == text('planning_display_failed', notice=museum.NOTICE, plan=museum.plan_text(plan)), number
        # Sources must be read again before the questions start again (the board was just read again).
        if 'request' in cleared:
            assert lines(g, 'quest plan') == [feedback('read_sources'), feedback('need_request')], number
            assert 'interview' not in museum.state(g.s)
            run(g, 'zuid', 'praat ivo over groepsbezoek', 'noord')
        assert interview(g, CORRECT[code]) == expected_interview(CORRECT[code]), number
        run(g, 'quest inleveren')
        assert g.s['foundation']['learning_evidence'] == [evidence_for(code, 2, codes)], number
        assert purse.purse_value(g.s['foundation']) == 24

    # --- Unknown sizes are judged at hand-in: an attempt, an outcome, a tip, Ivo cleared ---
    for code, (morning, afternoon) in museum.SCENARIOS.items():
        unknown = [size for size in museum.ALL_SIZES if size not in (morning, afternoon)]
        plan = [[unknown[0], 10, False], [afternoon, 14, True]]
        g = game_at('unknown_' + code, code)
        assert interview(g, plan) == expected_interview(plan), code
        out = run(g, 'quest inleveren')
        assert out.splitlines() == [
            feedback('handin_wrong'), feedback('outcome_unknown_group', size=WORDS[unknown[0]]),
            feedback('outcome_ok', size=WORDS[afternoon], hour=14),
            feedback('outcome_unknown_group_close_one'), feedback('hint_unknown_group'),
            feedback('handin_retry'), feedback('need_request')], (code, out)
        task = museum.state(g.s)
        assert task['attempts'] == 1 and task['errors'] == ['unknown_group'] and museum.missing_sources(task) == [
            'request'] and task['failed_plan'] == plan and purse.purse_value(g.s['foundation']) == 0
        # Two unknown groups (one of them a size from 8 up): the closing line for both once, the tip once.
        plan = [[unknown[0], 10, False], [unknown[-1], 14, True]]
        run(g, 'zuid', 'praat ivo over groepsbezoek', 'noord')
        interview(g, plan)
        out = run(g, 'quest inleveren')
        assert out.splitlines() == [
            feedback('handin_wrong'), feedback('outcome_unknown_group', size=WORDS[unknown[0]]),
            feedback('outcome_unknown_group', size=WORDS[unknown[-1]]), feedback('outcome_unknown_group_close_both'),
            feedback('hint_unknown_group'), feedback('handin_retry'), feedback('need_request')], (code, out)
        assert text('planning_display_failed', notice=museum.NOTICE, plan=museum.plan_text(plan)) in run(
            g, 'onderzoek bezoekbord')
        # An unknown group next to a wrong real one: both outcomes and tips; both sources cleared.
        plan = [[unknown[1], 10, False], [afternoon, 14, False]]
        run(g, 'zuid', 'praat ivo over groepsbezoek', 'noord')
        interview(g, plan)
        out = run(g, 'quest inleveren')
        assert out.count(feedback('outcome_unknown_group_close_one')) == 1, (code, out)
        task = museum.state(g.s)
        assert task['errors'][-2:] == ['unknown_group', 'threshold_missed' if afternoon > 6 else 'exception_missed']
        assert museum.missing_sources(task) == ['notice', 'request']
        run(g, 'onderzoek bezoekbord', 'zuid', 'praat ivo over groepsbezoek', 'noord')
        interview(g, CORRECT[code])
        run(g, 'quest inleveren')
        evidence = g.s['foundation']['learning_evidence'][-1]
        assert evidence == evidence_for(code, 4, task['errors']), code
        assert evidence['errors'].count('unknown_group') == 4 and purse.purse_value(g.s['foundation']) == 24

    # --- Retries: three wrong hand-ins, then the right one ---
    g = game_at('retries', 's2')
    for plan in ([[7, 10, False], [4, 14, True]], [[7, 10, True], [4, 14, False]], [[4, 10, True], [7, 14, True]]):
        run(g, 'onderzoek bezoekbord', 'zuid', 'praat ivo over groepsbezoek', 'noord')
        interview(g, plan)
        run(g, 'quest inleveren')
    run(g, 'onderzoek bezoekbord', 'zuid', 'praat ivo over groepsbezoek', 'noord')
    interview(g, CORRECT['s2'])
    run(g, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'] == [
        evidence_for('s2', 4, ['threshold_missed', 'exception_missed', 'time', 'time'])]
    assert purse.purse_value(g.s['foundation']) == 24 and g.s['foundation']['profession_xp']['geleerde'] == 1

    # --- CR1-1 for the interview: the same answers give the same messages in all eight scenarios ---
    probes = ['quest lees', 'quest antwoord zes', 'quest inleveren', 'quest plan zes 10 nee, vier 14 ja']
    for step, cases in refusals.items():
        probes += ['quest plan', *before[:step]] + ['quest antwoord ' + typed for typed, _ in cases]
        probes += ['quest antwoord', 'quest inleveren', 'quest lees']
    # Round 2: frames, units, tails, zero-padded digits and trailing commas (accepted answers).
    probes += ['quest plan', 'quest antwoord de groep van 06', 'quest antwoord ja,', 'quest antwoord het zijn er vier',
               'quest antwoord nee, dat hoeft niet', 'quest lees', 'quest plan', 'quest antwoord vijf man',
               'quest antwoord nee hoor', 'quest antwoord dat zijn 7 personen', 'quest antwoord jawel, dat is nodig',
               'quest antwoord zes,', 'quest lees']
    for first in museum.ALL_SIZES:
        for second in (2, 7, 12):
            if first != second:
                probes += ['quest plan', f'quest antwoord {first}', 'quest antwoord nee', f'quest antwoord {second}',
                           'quest antwoord ja', 'quest antwoord vier', 'quest lees']
    seen = {}
    for code in museum.SCENARIOS:
        g = game_at('blind_' + code, code)
        seen[code] = [run(g, probe) for probe in probes]
        task = museum.state(g.s)
        assert 'attempts' not in task and 'errors' not in task and 'draft' in task, code
    assert all(outputs == seen['s1'] for outputs in seen.values())
    # The blind run with a drawn scenario: board and Ivo read (Ivo's text ignored), then the probes.
    def blind_run(slot, seed):
        with patch.object(museum, 'RANDOM', Random(seed)):
            g = game_at(slot, sources=False)
            run(g, 'quest neem')
        out = [run(g, 'onderzoek bezoekbord')]
        run(g, 'zuid', 'praat ivo over groepsbezoek')
        out += [run(g, 'noord')] + [run(g, probe) for probe in probes[:60]]
        return out, g
    reference, g = blind_run('blind_draw_s4', SEEDS['s4'])
    assert museum.state(g.s)['scenario'] == 's4'
    for code, seed in SEEDS.items():
        out, g = blind_run('blind_draw_' + code, seed)
        assert museum.state(g.s)['scenario'] == code and out == reference, code

    # --- quest stand (PT3-4): the next step in every state ---
    g = game_at('stand', 's1', sources=False)
    assert stand_step(g) == next_step(g, museum.START, 'onderzoek bezoekbord')
    run(g, 'onderzoek bezoekbord')
    assert stand_step(g) == next_step(g, museum.GALLERY, 'praat ivo over groepsbezoek')
    run(g, 'zuid', 'praat ivo over groepsbezoek')
    assert stand_step(g) == next_step(g, museum.START, 'quest plan')
    run(g, 'noord', 'quest plan')
    for step, command in enumerate(answers_for(CORRECT['s1'])):
        out = lines(g, 'quest stand')
        assert next_step(g, museum.START, 'quest antwoord')[0] in out, step
        # quest stand reads the quest on a copy: the current question is shown, nothing is counted.
        assert question(step, [6, False, 4][:step])[0] in out
        run(g, command)
    assert museum.state(g.s).get('format_errors', 0) == 0
    out = lines(g, 'quest stand')
    assert next_step(g, museum.START, 'quest inleveren')[0] in out and readback(CORRECT['s1'])[0] in out
    # A failed hand-in clears a source: stand points at it again.
    run(g, 'quest plan')
    interview(g, [[6, 10, True], [4, 14, True]])
    run(g, 'quest inleveren')
    assert stand_step(g) == next_step(g, museum.START, 'onderzoek bezoekbord')
    run(g, 'onderzoek bezoekbord')
    assert stand_step(g) == next_step(g, museum.START, 'quest plan')
    # Old drafts (a list in any order, or True) are handed in next.
    for draft in ([[4, 14, True], [6, 10, False]], True):
        g = game_at('stand_old', 's1', draft=draft)
        assert stand_step(g) == next_step(g, museum.START, 'quest inleveren')
    assert museum.resume({'foundation': {'museum_visit': {'notice': True, 'request': True}}}) == (
        museum.START, 'quest plan')

    # --- Natural answers through the game (TAAL-I1-1/2): frames and tails echo like the bare answers ---
    plan = CORRECT['s1']
    g = game_at('natural', 's1')
    assert lines(g, 'quest plan', 'quest antwoord De groep van zes.', 'quest antwoord nee, dat hoeft niet',
                 'quest antwoord het zijn er vier', 'quest antwoord Ja hoor!') == expected_interview(plan)
    task = museum.state(g.s)
    assert task['draft'] == plan and task['interview_draft'] is True and 'format_errors' not in task
    run(g, 'quest inleveren')
    assert g.s['foundation']['learning_evidence'] == [evidence_for('s1')]
    assert 'interview_draft' not in museum.state(g.s) and 'draft' not in museum.state(g.s)
    # Every frame and every tail of the content file, in a full interview each (s7: five, then six).
    for number, frame in enumerate(FRAME_LIST):
        tail_yes, tail_no = YES_TAILS[number % len(YES_TAILS)], NO_TAILS[number % len(NO_TAILS)]
        g = game_at(f'frame_{number}', 's7')
        out = lines(g, 'quest plan', 'quest antwoord ' + frame.replace('{n}', 'vijf'), f'quest antwoord nee, {tail_no}',
                    'quest antwoord ' + frame.replace('{n}', '6'), f'quest antwoord ja {tail_yes}')
        assert out == expected_interview(CORRECT['s7']), (frame, out)
    # The interview-draft marker (CR-I1-1): set with the draft, gone after a restart and a failed hand-in.
    g = game_at('marker', 's2')
    interview(g, [[6, 10, False], [4, 14, True]])
    assert museum.state(g.s)['interview_draft'] is True
    assert terminal.Game('marker').s['foundation']['museum_visit']['interview_draft'] is True
    run(g, 'quest plan')
    assert 'interview_draft' not in museum.state(g.s) and 'draft' not in museum.state(g.s)
    run(g, *answers_for([[6, 10, False], [4, 14, True]]))
    run(g, 'quest inleveren')
    task = museum.state(g.s)
    assert task['attempts'] == 1 and 'interview_draft' not in task and 'draft' not in task
    # TAAL-I1-3: after a failed hand-in (Ada asks "Wil je een nieuw plan maken?"), `quest antwoord ja`
    # gets interview_not_started, which points to quest plan; nothing is counted.
    for command in ('quest antwoord ja', 'quest antwoord', 'quest antwoord zes'):
        assert lines(g, command) == [feedback('interview_not_started')], command
    assert museum.state(g.s)['attempts'] == 1 and 'format_errors' not in museum.state(g.s)

    # --- CR-I1-4: a damaged save with both a draft and a running interview: the interview wins everywhere ---
    g = game_at('both', 's1', draft=CORRECT['s1'], interview=[6, False])
    assert museum.progress(g.s) == text('progress_interview', answered=2, total=4)
    assert museum.resume(g.s) == (museum.START, 'quest antwoord')
    assert stand_step(g) == next_step(g, museum.START, 'quest antwoord')
    assert lines(g, 'quest inleveren') == [feedback('interview_handin_early')] + ASK_14
    assert lines(g, 'quest lees')[1:] == [text('brief'), text('interview_instructions_running')] + ASK_14
    out = lines(g, 'quest antwoord vier', 'quest antwoord ja')
    assert out[-1:] == readback(CORRECT['s1']) and museum.state(g.s)['draft'] == CORRECT['s1']
    assert museum.progress(g.s) == text('progress_draft') and museum.resume(g.s) == (museum.START, 'quest inleveren')

    # --- CR-I1-5 (documents current behaviour): `quest antwoord` goes to the tracked quest ---
    # With another quest tracked, `quest antwoord zes` in the museum hall reaches that quest (here the
    # research quest, which answers that its room is elsewhere) and changes neither quest's state.
    g = game_at('tracked_other', 's1')
    run(g, 'quest plan', 'quest antwoord zes')
    g.s['acceptedQuests'].append(museum_counts.KEY)
    g.s['trackedQuest'] = museum_counts.KEY
    museum_before, counts_before = dict(museum.state(g.s)), dict(museum_counts.state(g.s))
    out = lines(g, 'quest antwoord nee')
    assert out == [museum_counts.CONTENT.text('perform_print_7')], out
    assert museum.state(g.s) == museum_before and museum_counts.state(g.s) == counts_before
    assert museum.state(g.s)['interview'] == [6]
    # Tracking the museum again, the interview continues where it was.
    g.s['trackedQuest'] = museum.KEY
    assert lines(g, 'quest antwoord nee') == echo_booking(6, False) + ASK_14

    # --- Sources: reading before acceptance gives no credit, sets previewed, shows the invitation ---
    opening = quest_system.opening(museum.KEY)
    invitation = [opening.situation, opening.invitation(museum.TITLE)]
    with patch.object(museum, 'RANDOM', Random(SEEDS['s3'])):
        g = game_at('preview', sources=False, accepted=False)
        hall = run(g, 'kijk')
        assert terminal.Game.interaction_hint(g, museum.OPENING_HINT) in hall  # "(typ onderzoek bezoekbord)"
        # PT3-5: the board, then the same invitation as `praat ada`.
        assert lines(g, 'praat ada')[-2:] == invitation
        assert lines(g, 'onderzoek bezoekbord') == museum.NOTICE.splitlines() + invitation
        assert lines(g, 'lees het bord') == museum.NOTICE.splitlines() + invitation
        assert museum.state(g.s) == {'previewed': True}
        run(g, 'zuid')
        assert run(g, 'praat ivo over groepsbezoek').strip() == museum.REQUESTS['s3']
        assert museum.state(g.s) == {'previewed': True, 'scenario': 's3'}
        run(g, 'noord', 'quest neem')
    assert museum.state(g.s) == {'previewed': True, 'scenario': 's3'}
    # After acceptance the board shows no invitation.
    assert lines(g, 'onderzoek bezoekbord') == museum.NOTICE.splitlines()
    museum.state(g.s).pop('notice')
    assert museum.progress(g.s) == text('progress_sources', count=0)
    assert lines(g, 'quest plan') == [
        feedback('read_sources'), feedback('read_sources_again'), feedback('need_notice'), feedback('need_request')]
    run(g, 'lees het bezoekbord')
    assert lines(g, 'quest plan') == [feedback('read_sources'), feedback('read_sources_again'), feedback('need_request')]
    # The draw happens on acceptance if Ivo was not asked first, and is seedable.
    for code, seed in SEEDS.items():
        with patch.object(museum, 'RANDOM', Random(seed)):
            g = game_at(f'draw_{seed}', sources=False, accepted=False)
            run(g, 'quest neem')
        assert museum.state(g.s)['scenario'] == code
        assert terminal.Game(f'draw_{seed}').s['foundation']['museum_visit']['scenario'] == code

    # --- Command forms for the board and for Ivo (PT1-3, PT1-4) ---
    g = game_at('commands', 's1', sources=False)
    for command in ('onderzoek bezoekbord', 'onderzoek het bezoekbord', 'bekijk bezoekbord', 'bekijk het bord',
                    'lees bezoekbord', 'lees het bezoekbord.', 'onderzoek bord', 'Lees Bord!'):
        museum.state(g.s).pop('notice', None)
        assert run(g, command).strip() == museum.NOTICE, command
        assert museum.state(g.s)['notice'] is True, command
    for command in ('onderzoek museumplattegrond', 'lees het bezoek', 'bekijk ada'):
        museum.state(g.s).pop('notice', None)
        assert museum.NOTICE not in run(g, command) and 'notice' not in museum.state(g.s), command
    run(g, 'zuid')
    for command in ('praat ivo over groepsbezoek', 'praat met ivo over groepsbezoek',
                    'praat archivaris ivo over groepsbezoek', 'praat met archivaris ivo over het groepsbezoek',
                    'spreek ivo over groepsbezoeken', 'spreek met archivaris ivo over het groepsbezoek.',
                    'praat ivo over groepsbezoek?', 'Praat Ivo  over   Groepsbezoek',
                    'vraag ivo naar groepsbezoek', 'vraag archivaris ivo naar het groepsbezoek',
                    'vraag ivo naar de groepsbezoeken!', 'vraag ivo over groepsbezoek', 'Vraag Archivaris Ivo over het groepsbezoek.'):
        museum.state(g.s).pop('request', None)
        assert run(g, command).strip() == museum.REQUESTS['s1'], command
        assert museum.state(g.s)['request'] is True, command
    for command in ('praat ivo over telling', 'praat ada over groepsbezoek', 'praat ivo', 'vraag naar groepsbezoek'):
        museum.state(g.s).pop('request', None)
        assert museum.REQUESTS['s1'] not in run(g, command) and 'request' not in museum.state(g.s), command
    assert museum.NOTICE not in run(g, 'onderzoek bezoekbord')
    run(g, 'noord')
    assert museum.REQUESTS['s1'] not in run(g, 'praat ivo over groepsbezoek')

print('PASS: museum interview (every accepted and refused answer, echoes, read-back, restart, empty answer, '
      'hand-in during the interview, lees, wrong room, sources, reload at every step), eight scenarios, every '
      'outcome and tip, unknown sizes, retries, evidence (threshold only in s1-s4), the interview blind to the '
      'scenario, quest stand per state, the invitation after the board, command forms and the seeded draw; '
      'round 2: frames, units, tails, contradictions, hour forms, the draft marker, CR-I1-4, CR-I1-5, TAAL-I1-3/9')
