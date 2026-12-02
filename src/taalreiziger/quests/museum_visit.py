"""Plan a museum visit for two groups by applying a threshold and an exception.

Each playthrough draws one of eight scenarios (group sizes, which group comes in the morning;
Ivo's wording). `quest plan` starts Ada's interview: four short questions (the size of the
group at 10 uur, its booking, the size of the group at 14 uur, its booking), answered one at a
time with `quest antwoord <answer>`. A size may stand alone or inside one of a closed list of
frames from the content file (`de groep van zes`, `het zijn er zes`); a ja/nee may be followed by
one of a closed list of tails (`nee, dat hoeft niet`). Nothing else is parsed. Each valid answer is
echoed as a full Dutch sentence; the four answers make the draft. `quest inleveren` is the attempt,
judged group by group. Spec: docs/museum_interview_flow.md.
"""
import random
import unicodedata

from taalreiziger.content_loader import load_content
from taalreiziger.engine import foundation
from taalreiziger.quests.discovery import Opening, person_names

CONTENT = load_content(__name__)
KEY = 'museum:guided_visit'
TITLE = CONTENT.title
LEVEL = CONTENT.level
START = 'fd_wd_museum'
GALLERY = 'fd_wd_memorial_gallery'
REWARD = CONTENT.quest_reward()
NOTICE = CONTENT.text('notice')
SOURCES = frozenset({'notice', 'request'})

# Shown in the hall while the quest is on offer (quest_system.opening).
OPENING_HINT = 'onderzoek bezoekbord'
BOARD = (Opening('', OPENING_HINT), Opening('', 'onderzoek bord'))
IVO = (Opening('', 'praat ivo over groepsbezoek'), Opening('', 'praat ivo over groepsbezoeken'))
# Reading the board before accepting also shows the quest's invitation (PT3-5, quest_system.observe).
OPENED_BY = BOARD

# The rule on the board: tours at 10 and 14; more than THRESHOLD people, or the 14 o'clock
# tour, needs a booking.
MORNING, AFTERNOON = 10, 14
THRESHOLD = 6
# Scenario -> (size of the morning group, size of the afternoon group). s1 is the original quest;
# s5-s8 put the smaller or the larger group in the morning, so no fixed pattern solves them all.
SCENARIOS = {
    's1': (6, 4), 's2': (7, 4), 's3': (6, 5), 's4': (7, 5),
    's5': (4, 6), 's6': (4, 7), 's7': (5, 6), 's8': (5, 7),
}
# Scenarios in which the threshold decides the morning group's booking (a group of six or seven
# at 10 uur): only there does a first-try success credit the threshold (PT3-1).
THRESHOLD_TESTED = frozenset(code for code, (morning, _) in SCENARIOS.items() if morning in (THRESHOLD, THRESHOLD + 1))
LEGACY_SCENARIO = 's1'
LEGACY_PLAN = [[6, MORNING, False], [4, AFTERNOON, True]]
REQUESTS = {
    's1': CONTENT.text('request_s1'), 's2': CONTENT.text('request_s2'),
    's3': CONTENT.text('request_s3'), 's4': CONTENT.text('request_s4'),
    's5': CONTENT.text('request_s5'), 's6': CONTENT.text('request_s6'),
    's7': CONTENT.text('request_s7'), 's8': CONTENT.text('request_s8'),
}
# Every size the interview accepts, in every scenario (CR1-1): its word for the echo, the
# read-back, the board and the hand-in outcomes, and its accepted answer forms.
SIZE_WORDS = {
    2: CONTENT.text('size_2'), 3: CONTENT.text('size_3'), 4: CONTENT.text('size_4'),
    5: CONTENT.text('size_5'), 6: CONTENT.text('size_6'), 7: CONTENT.text('size_7'),
    8: CONTENT.text('size_8'), 9: CONTENT.text('size_9'), 11: CONTENT.text('size_11'),
    12: CONTENT.text('size_12'),
}
SIZE_FORMS = {
    2: frozenset(CONTENT.answers('size_2')), 3: frozenset(CONTENT.answers('size_3')),
    4: frozenset(CONTENT.answers('size_4')), 5: frozenset(CONTENT.answers('size_5')),
    6: frozenset(CONTENT.answers('size_6')), 7: frozenset(CONTENT.answers('size_7')),
    8: frozenset(CONTENT.answers('size_8')), 9: frozenset(CONTENT.answers('size_9')),
    11: frozenset(CONTENT.answers('size_11')), 12: frozenset(CONTENT.answers('size_12')),
}
ALL_SIZES = tuple(SIZE_FORMS)
NEEDS = {'notice': CONTENT.feedback('need_notice'), 'request': CONTENT.feedback('need_request')}

# Answer lists of the interview, all from the content file.
HOUR_ANSWERS = {MORNING: frozenset(CONTENT.answers('interview_hour_10')),
                AFTERNOON: frozenset(CONTENT.answers('interview_hour_14'))}
OTHER_NUMBERS = frozenset(CONTENT.answers('interview_other_numbers'))
SIZE_UNITS = frozenset(CONTENT.answers('interview_size_units'))
BOOKING_ANSWERS = {True: frozenset(CONTENT.answers('interview_yes')),
                   False: frozenset(CONTENT.answers('interview_no'))}
QUOTES = '"\'“”‘’«»()…'
TRAILING = '.,;:!?'
# The closed list of frames around the one number (TAAL-I1-1); `{n}` stands for exactly one word. A
# unit (`personen`, `man`) may follow a bare number only; inside a frame only where the frame names it
# (spec section 3: *het zijn er vier personen* stays refused).
SLOT = '{n}'
# The tails that may follow ja or nee, after an optional comma (TAAL-I1-2).
BOOKING_TAILS = {True: CONTENT.answers('interview_yes_tails'), False: CONTENT.answers('interview_no_tails')}
# An hour typed where a size was asked (CR-I1-3): `om` before it, `uur` or `u` after it, or `u` glued
# to the digits. These are the time words of Ada's own question, not answers the game teaches.
HOUR_BEFORE, HOUR_AFTER, HOUR_GLUED = 'om', 'uur', 'u'
# The four questions, in order: (tour hour, what is asked). The answers are stored in this order.
SIZE_STEP, BOOKING_STEP = 'size', 'booking'
STEPS = ((MORNING, SIZE_STEP), (MORNING, BOOKING_STEP), (AFTERNOON, SIZE_STEP), (AFTERNOON, BOOKING_STEP))
# Next-step commands for `quest stand` (quest_system.resume_destination).
PLAN_COMMAND, ANSWER_COMMAND, HANDIN_COMMAND = 'quest plan', 'quest antwoord', 'quest inleveren'
ANSWER_MODE = 'interview'
# Save key set next to a draft made by the interview (CR-I1-1).
INTERVIEW_DRAFT = 'interview_draft'
# Error codes stored in the save.
TIME, THRESHOLD_MISSED, EXCEPTION_MISSED, THRESHOLD_STRICT, UNKNOWN = (
    'time', 'threshold_missed', 'exception_missed', 'threshold_strict', 'unknown_group')

# Seedable for tests: museum_visit.RANDOM = random.Random(seed).
RANDOM = random.Random()


def state(s):
    return foundation.initialize(s).setdefault('museum_visit', {})


def scenario(task):
    """The scenario of this playthrough; drawn once, 's1' for saves made before scenarios."""
    if 'scenario' not in task:
        legacy = any(key in task for key in ('request', 'draft', 'complete'))
        task['scenario'] = LEGACY_SCENARIO if legacy else RANDOM.choice(sorted(SCENARIOS))
    return task['scenario']


def interviewing(task):
    """Whether Ada's interview is running (its answers so far are saved under `interview`).

    A damaged list (too long, or a value of the wrong kind for its step) counts as no interview:
    `quest plan` then starts a new one.
    """
    answers = task.get('interview')
    if not isinstance(answers, list) or len(answers) >= len(STEPS):
        return False
    return all(type(value) is int and value in SIZE_WORDS if kind == SIZE_STEP else type(value) is bool
               for value, (_, kind) in zip(answers, STEPS))


def progress(s):
    task = state(s)
    # The same order as `answer_question` and `hand_in`: a running interview first (CR-I1-4).
    if interviewing(task):
        return CONTENT.text('progress_interview', answered=len(task['interview']), total=len(STEPS))
    if task.get('draft'):
        return CONTENT.text('progress_draft')
    return CONTENT.text('progress_sources', count=len(SOURCES.intersection(task)))


def plan_text(plan):
    lines = []
    for size, hour, booked in plan:
        if booked:
            lines.append(CONTENT.text('plan_line_with', size=SIZE_WORDS[size], hour=hour))
        else:
            lines.append(CONTENT.text('plan_line_without', size=SIZE_WORDS[size], hour=hour))
    return ' '.join(lines)


def draft_plan(task):
    """The draft as a plan; a save from before scenarios stored only `draft: True` for the s1 plan."""
    return [list(group) for group in LEGACY_PLAN] if task['draft'] is True else task['draft']


def board(task):
    if task.get('complete'):
        return CONTENT.text('planning_display', notice=NOTICE, plan=plan_text(task.get('plan') or LEGACY_PLAN))
    if task.get('failed_plan'):
        return CONTENT.text('planning_display_failed', notice=NOTICE, plan=plan_text(task['failed_plan']))
    return NOTICE


def observe(g, command):
    room = g.s['room']
    if room == START and any(source.matches(command) for source in BOARD):
        key, task = 'notice', state(g.s)
        message = board(task)
    elif room == GALLERY and any(source.matches(command, person_names(g.room)) for source in IVO):
        key, task = 'request', state(g.s)
        message = CONTENT.text('request_done') if task.get('complete') else REQUESTS[scenario(task)]
    else:
        return False
    print(message)
    if task.get('complete'):
        return True
    if KEY in g.s.get('acceptedQuests', []):
        task[key] = True
    else:
        # Reading before accepting gives no credit (charter 5.1); it is remembered for the hint.
        task['previewed'] = True
    g.save()
    return True


def judge(draft, sizes):
    """Per group, in the order of the draft: (outcome line, tip or None, error code or None)."""
    expected = dict(zip(sizes, (MORNING, AFTERNOON)))
    results = []
    for size, hour, booked in draft:
        word = SIZE_WORDS[size]
        if size not in expected:
            # A group of a size Ivo never mentioned; the real group got no message.
            results.append((CONTENT.feedback('outcome_unknown_group', size=word),
                            CONTENT.feedback('hint_unknown_group'), UNKNOWN))
            continue
        required = expected[size] == AFTERNOON or size > THRESHOLD
        if hour != expected[size]:
            if expected[size] == MORNING:
                outcome = CONTENT.feedback('outcome_waited', size=word)
            else:
                outcome = CONTENT.feedback('outcome_missed', size=word)
            results.append((outcome, CONTENT.feedback('hint_time', size=word), TIME))
        elif required and not booked:
            outcome = CONTENT.feedback('outcome_refused', size=word, hour=hour)
            if size > THRESHOLD:
                results.append((outcome, CONTENT.feedback('hint_threshold_missed', size=word), THRESHOLD_MISSED))
            else:
                results.append((outcome, CONTENT.feedback('hint_exception_missed'), EXCEPTION_MISSED))
        elif booked and not required:
            results.append((CONTENT.feedback('outcome_unneeded', size=word, hour=hour),
                            CONTENT.feedback('hint_threshold_strict', size=word), THRESHOLD_STRICT))
        else:
            results.append((CONTENT.feedback('outcome_ok', size=word, hour=hour), None, None))
    return results


def missing_sources(task):
    return [key for key in ('notice', 'request') if key not in task]


def normalise(answer):
    """Composed accents (NFC), lower case, no quotes or brackets, no trailing . , ; : ! ?, single spaces.

    Nothing else is read.
    """
    answer = unicodedata.normalize('NFC', answer)
    for quote in QUOTES:
        answer = answer.replace(quote, ' ')
    return ' '.join(answer.lower().split()).rstrip(TRAILING + ' ')


# The frames, normalised like an answer and split around the slot: (before, after). A frame
# without exactly one slot is ignored here and refused by the test.
FRAMES = tuple(dict.fromkeys(
    tuple(normalise(frame).split(SLOT)) for frame in CONTENT.answers('interview_size_frames')
    if normalise(frame).count(SLOT) == 1))
# The tails, compared without commas or extra spaces.
TAILS = {booked: frozenset(' '.join(tail.replace(',', ' ').split()) for tail in tails)
         for booked, tails in BOOKING_TAILS.items()}


# How Ada writes the number one, with its accents; `een` and `één` typed by the player both mean it.
ONE_DISPLAY = CONTENT.text('number_een_display')


ZERO = str(0)
MAX_DIGITS = 9  # longer digit strings are not read as a value
OVERLONG = 10 ** MAX_DIGITS  # their stand-in: a number far outside every group size


def number_value(word):
    """The number a single word stands for, or None if it is no number.

    ASCII digits read as their integer (`06` is 6, `010` is 10). Number words: the size forms, the
    hour forms and `interview_other_numbers` (the last have no value the game needs: -1).
    """
    if word.isascii() and word.isdigit():
        # Python refuses `int()` of a very long digit string (4300 digits): such a number is out of range
        # anyway. Leading zeros do not count, so `0000...6` is still 6.
        return int(word.lstrip(ZERO) or ZERO) if len(word.lstrip(ZERO)) <= MAX_DIGITS else OVERLONG
    for value, forms in (*SIZE_FORMS.items(), *HOUR_ANSWERS.items()):
        if word in forms:
            return value
    return -1 if word in OTHER_NUMBERS else None


def typed_hour(answer):
    """The hour (10 or 14) if the answer is an hour: `10`, `tien`, `om 10`, `10 uur`, `om 10 uur`, `10u`, `10 u`."""
    words = answer.split()
    if words[:1] == [HOUR_BEFORE]:
        words = words[1:]
    if len(words) == 2 and words[1] in (HOUR_AFTER, HOUR_GLUED):
        words = words[:1]
    if len(words) != 1:
        return None
    word = words[0]
    if word.endswith(HOUR_GLUED) and word[:-1].isascii() and word[:-1].isdigit():
        word = word[:-1]
    value = number_value(word)
    if value in HOUR_ANSWERS:
        return value
    return None


def framed_number(answer):
    """(number word, value) for a number alone, a number and a unit, or a frame around one number word.

    Otherwise None. Each frame is matched exactly: the text before and after its slot, and one
    word in the slot. A unit is dropped only after a bare number.
    """
    for before, after in FRAMES:
        if len(answer) <= len(before) + len(after) or not (answer.startswith(before) and answer.endswith(after)):
            continue
        words = answer[len(before):len(answer) - len(after)].split()
        if len(words) == 1 and (value := number_value(words[0])) is not None:
            return words[0], value
    words = answer.split()
    if len(words) == 2 and words[1] in SIZE_UNITS:
        words = words[:1]
    if len(words) == 1 and (value := number_value(words[0])) is not None:
        return words[0], value
    return None


def bare_letters(word):
    """The word without accents (`één` -> `een`)."""
    return ''.join(char for char in unicodedata.normalize('NFD', word) if not unicodedata.combining(char))


def shown_number(word, value):
    """The number as Ada repeats it: digits without leading zeros; `een`/`één`/`1` as `één` (TAAL-I1-4)."""
    if value == 1 or bare_letters(word) == bare_letters(ONE_DISPLAY):
        return ONE_DISPLAY
    if value == OVERLONG:
        return word.lstrip(ZERO)[:MAX_DIGITS]  # the first digits only: the whole string is not echoed
    return str(value) if word.isdigit() else word


def check_size(answer, earlier):
    """Read a size answer: (size, None, {}) or (None, feedback key, fields) for a refused answer.

    `earlier` is the size already given for 10 uur (at the 14 uur step), else None. The scenario
    plays no part: every size 2-9, 11, 12 is accepted (CR1-1). An hour alone (with `om`, `uur` or `u`)
    is an hour; a 10 or 14 with a unit or inside a frame is a size out of range.
    """
    hour = typed_hour(answer)
    if hour is not None:
        return None, 'interview_hour_as_size', {'hour': hour}
    found = framed_number(answer)
    if found is None:
        return None, 'interview_invalid_size', {}
    word, size = found
    if size not in SIZE_WORDS:
        return None, 'interview_size_out_of_range', {'number': shown_number(word, size)}
    if size == earlier:
        return None, 'interview_same_group', {'size': SIZE_WORDS[size]}
    return size, None, {}


def check_booking(answer):
    """Read a ja/nee answer: (True or False, None, {}) or (None, feedback key, {}).

    The answer is a yes or no word, then optionally a comma, then optionally a tail from the
    matching list. A tail from the other list (`nee, dat moet`) is refused.
    """
    for booked, forms in BOOKING_ANSWERS.items():
        for form in forms:
            if answer == form:
                return booked, None, {}
            rest = answer[len(form):]
            if not answer.startswith(form) or rest[:1] not in (' ', ','):
                continue
            tail = ' '.join(rest.replace(',', ' ').split())
            if tail in TAILS[booked]:
                return booked, None, {}
    return None, 'interview_invalid_booking', {}


def ask(answers):
    """Print the current question (step `len(answers)`) and its format line."""
    hour, kind = STEPS[len(answers)]
    if kind == SIZE_STEP:
        print(CONTENT.text('interview_ask_size', hour=hour))
        print(CONTENT.text('interview_format_size'))
    else:
        print(CONTENT.text('interview_ask_booking', size=SIZE_WORDS[answers[-1]]))
        print(CONTENT.text('interview_format_booking'))


def refuse(answers, error, fields):
    """Print the message for a refused answer and what to type now."""
    hour, kind = STEPS[len(answers)]
    if error == 'interview_same_group':
        print(CONTENT.feedback('interview_same_group', size=fields['size'], other_hour=MORNING, hour=hour))
        print(CONTENT.text('interview_format_size'))
        return
    if error == 'interview_hour_as_size':
        print(CONTENT.feedback('interview_hour_as_size', hour=fields['hour']))
    elif error == 'interview_size_out_of_range':
        print(CONTENT.feedback('interview_size_out_of_range', number=fields['number']))
    elif error == 'interview_invalid_size':
        print(CONTENT.feedback('interview_invalid_size'))
    else:
        print(CONTENT.feedback('interview_invalid_booking'))
    ask(answers)


def echo(answers):
    """Print the full sentence the last answer stands for."""
    hour, kind = STEPS[len(answers) - 1]
    if kind == SIZE_STEP:
        print(CONTENT.text('interview_echo_size', size=SIZE_WORDS[answers[-1]], hour=hour))
    elif answers[-1]:
        print(CONTENT.text('interview_echo_booked', size=SIZE_WORDS[answers[-2]]))
    else:
        print(CONTENT.text('interview_echo_not_booked', size=SIZE_WORDS[answers[-2]]))


def readback(task):
    print(CONTENT.text('interview_readback', plan=plan_text(draft_plan(task))))


def start_interview(g, task, text):
    missing = missing_sources(task)
    if missing:
        print(CONTENT.feedback('read_sources'))
        if task.get('previewed'):
            print(CONTENT.feedback('read_sources_again'))
        for key in missing:
            print(NEEDS[key])
        return
    if interviewing(task) or task.get('draft'):
        # A new sheet: an old free-text draft, `draft: True` or a finished or half-finished interview.
        print(CONTENT.feedback('interview_restart'))
        task.pop('draft', None)
        task.pop(INTERVIEW_DRAFT, None)
    if text:
        # An old habit (`quest plan zes 10 nee, ...`): the text is not read.
        print(CONTENT.feedback('interview_plan_text_ignored'))
    task['interview'] = []
    g.save()
    print(CONTENT.text('interview_start'))
    ask(task['interview'])


def answer_question(g, task, answer):
    if not interviewing(task):
        if task.get('draft'):
            print(CONTENT.feedback('interview_already_done'))
        else:
            print(CONTENT.feedback('interview_not_started'))
        return
    answers = task['interview']
    answer = normalise(answer)
    if not answer:
        ask(answers)
        return
    hour, kind = STEPS[len(answers)]
    if kind == SIZE_STEP:
        earlier = answers[0] if hour == AFTERNOON else None
        value, error, fields = check_size(answer, earlier)
    else:
        value, error, fields = check_booking(answer)
    if error:
        # Free, not an attempt; none of these depends on the scenario.
        task['format_errors'] = task.get('format_errors', 0) + 1
        g.save()
        refuse(answers, error, fields)
        return
    answers.append(value)
    echo(answers)
    if len(answers) < len(STEPS):
        g.save()
        ask(answers)
        return
    size_10, booked_10, size_14, booked_14 = answers
    task['draft'] = [[size_10, MORNING, booked_10], [size_14, AFTERNOON, booked_14]]
    # The one place an interview draft is made: marked, so its hand-in records the interview as
    # the answer mode (CR-I1-1). An old free-text draft or `draft: True` has no mark.
    task[INTERVIEW_DRAFT] = True
    del task['interview']
    g.save()
    readback(task)


def hand_in(g, task):
    if interviewing(task):
        print(CONTENT.feedback('interview_handin_early'))
        ask(task['interview'])
        return
    if not task.get('draft'):
        print(CONTENT.feedback('interview_need_plan'))
        return
    code = scenario(task)
    if task['draft'] is not True:
        # A save from before scenarios only stored `draft: True` after the one correct s1 answer,
        # and had already counted that answer as an attempt.
        task['attempts'] = task.get('attempts', 0) + 1
    draft = draft_plan(task)
    results = judge(draft, SCENARIOS[code])
    errors = [error for _, _, error in results if error]
    if errors:
        print(CONTENT.feedback('handin_wrong'))
        for outcome, _, _ in results:
            print(outcome)
        unknown = errors.count(UNKNOWN)
        # One closing line after the per-group outcomes (TAAL2-3).
        if unknown == 1:
            print(CONTENT.feedback('outcome_unknown_group_close_one'))
        elif unknown:
            print(CONTENT.feedback('outcome_unknown_group_close_both'))
        for tip in dict.fromkeys(tip for _, tip, _ in results if tip):
            print(tip)
        print(CONTENT.feedback('handin_retry'))
        task['failed_plan'] = draft
        del task['draft']
        task.pop(INTERVIEW_DRAFT, None)
        task['errors'] = task.get('errors', []) + errors
        cleared = [key for key, reasons in (('notice', {THRESHOLD_MISSED, EXCEPTION_MISSED, THRESHOLD_STRICT}),
                                            ('request', {TIME, UNKNOWN}))
                   if reasons.intersection(errors) and key in task]
        for key in cleared:
            del task[key]
            print(NEEDS[key])
        g.save()
        return
    print(CONTENT.feedback('handin_ok'))
    for outcome, _, _ in results:
        print(outcome)
    attempts = task.get('attempts', 1)
    task['complete'] = True
    task['plan'] = draft
    task.pop('draft', None)
    from_interview = bool(task.pop(INTERVIEW_DRAFT, False))
    first_try = attempts == 1
    threshold_tested = code in THRESHOLD_TESTED
    if not first_try:
        result = CONTENT.feedback('result_after_retry', attempts=attempts)
    elif threshold_tested and not from_interview:
        # An old free-text draft: the result line it was written with before the interview.
        result = CONTENT.feedback('result')
    elif threshold_tested:
        result = CONTENT.feedback('result_first_try_threshold')
    else:
        # In s5-s8 the threshold decided nothing, whatever the answer mode (PT3-1).
        result = CONTENT.feedback('result_first_try_exception')
    evidence = {
        'task': KEY, 'scenario': code, 'attempts': attempts, 'first_try': first_try,
        'errors': list(task.get('errors', [])), 'format_errors': task.get('format_errors', 0),
        'verification': 'verified', 'result': result, 'threshold_tested': threshold_tested,
    }
    if from_interview:
        evidence.update(assessment_limits=CONTENT.feedback('assessment_limits_interview'), answer_mode=ANSWER_MODE)
    else:
        # A sentence typed before the interview existed: the free-text limits, no interview mode (CR-I1-1).
        evidence['assessment_limits'] = CONTENT.feedback('assessment_limits')
    foundation.finish_paid_quest(g.s, 'geleerde', REWARD, evidence)
    g.save()
    print(CONTENT.feedback('paid', amount=REWARD))


def resume(save):
    """(room, command) for the next step, for `quest stand` (spec section 5, PT3-4)."""
    task = state(save)
    # A running interview first, as in `answer_question` and `hand_in` (CR-I1-4).
    if interviewing(task):
        return START, ANSWER_COMMAND
    if task.get('draft'):
        return START, HANDIN_COMMAND
    if 'notice' not in task:
        return START, OPENING_HINT
    if 'request' not in task:
        return GALLERY, IVO[0].command
    return START, PLAN_COMMAND


def perform(g, action):
    task = state(g.s)
    verb, _, rest = action.partition(' ')
    if task.get('complete'):
        print(CONTENT.feedback('completed'))
    elif action in {'start', 'lees'}:
        if action == 'start':
            scenario(task)
            g.save()
        print(CONTENT.text('brief'))
        if interviewing(task):
            # Not "typ quest plan": that would start again (TAAL-I1-9).
            print(CONTENT.text('interview_instructions_running'))
            ask(task['interview'])
        else:
            print(CONTENT.text('interview_instructions'))
            if task.get('draft'):
                readback(task)
    elif g.s['room'] != START:
        print(CONTENT.feedback('wrong_room'))
    elif verb == 'plan':
        start_interview(g, task, rest.strip())
    elif verb == 'antwoord':
        answer_question(g, task, rest)
    elif action == 'inleveren':
        hand_in(g, task)
    else:
        print(CONTENT.feedback('interview_usage'))
    return True
