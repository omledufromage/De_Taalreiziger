"""Hunger and thirst as nudges, not penalties (spec docs/design/05-hunger-and-thirst.md).

Needs (0-100, stored in `save['wilderness']`) rise with game time everywhere; stages 0-3 are shown as words only
(prompt, `personage`); a rise to a higher stage prints one line, a stage that stays high is reminded sparsely. Nothing
here blocks or changes movement, answers, work, prices or quests. `begin` and `finish` wrap one command of the game.

Rates, thresholds and the window are module constants (the spec's proposals, "marked as guesses" in section 8); the
designer can move them to a data file later. Every Dutch word lives in `resources/content/engine/needs.json`.
"""
from weakref import WeakKeyDictionary

from taalreiziger.content_loader import load_content
from taalreiziger.engine import echo, foundation, purse
from taalreiziger.engine.world_clock import clock_minutes

CONTENT = load_content(__name__)

NEEDS = ('thirst', 'hunger')                 # prompt order: thirst first, then hunger
RATE_PER_HOUR = {'hunger': 2, 'thirst': 3}   # spec 3.2; Marcio 2026-12-03 (was 3 and 4)
STAGE_FROM = (40, 65, 85)                    # stage 1, 2, 3 start here (spec 3.1)
JUMP_CAP_MINUTES = 120                       # a single clock jump of MORE than this stops at JUMP_CAP_VALUE
JUMP_CAP_VALUE = 84                          # the top of stage 2 (spec 3.2)
REMIND_HOURS = {2: 4, 3: 2}                  # at most one reminder per this many game hours (spec 3.3)
REMIND_COMMANDS = 10                         # and never more often than once per this many commands
FAST_WINDOW_MINUTES = 24 * 60                # the "returns sooner" window after a severe-stage meal (spec 3.4)
FAST_FACTOR_NUM, FAST_FACTOR_DEN = 3, 2      # 1.5 times as fast
PENDING = WeakKeyDictionary()                 # per game, not saved: greedy lines waiting for a command that is not an answer
UNITS = 120                                  # fractions of a point kept as 1/UNITS (2/h = 4 and 3/h = 6 units/min, exact)

# New keys of `save['wilderness']` and their defaults (the stage keys are recomputed silently for an old save).
DEFAULTS = {'hunger_fast_until': 0, 'thirst_fast_until': 0, 'hunger_stage': 0, 'thirst_stage': 0,
            'need_note_at': 0, 'need_note_cmds': 0, 'hunger_rem': 0, 'thirst_rem': 0}


def stage(value):
    """0 none, 1 mild, 2 strong, 3 severe."""
    return sum(value >= edge for edge in STAGE_FROM)


def _int(value):
    return type(value) is int


def repair(wild):
    """Fill and repair the presentation state of a loaded save without refusing it (spec 5). A missing or
    invalid stage becomes the current one, so an old save announces nothing on its first command."""
    for need in ('hunger', 'thirst'):
        value = wild.get(need)
        current = stage(value) if _int(value) else 0
        key = need + '_stage'
        if not _int(wild.get(key)) or not 0 <= wild[key] <= 3:
            wild[key] = current
        key = need + '_fast_until'
        if not _int(wild.get(key)) or wild[key] < 0:
            wild[key] = 0
        key = need + '_rem'
        if not _int(wild.get(key)) or not 0 <= wild[key] < UNITS:
            wild[key] = 0
    for key in ('need_note_at', 'need_note_cmds'):
        if not _int(wild.get(key)) or wild[key] < 0:
            wild[key] = 0


# ---- words shown to the player ------------------------------------------------------------------------------

def _word(need, level):
    if need == 'hunger':
        return (CONTENT.text('needs.stage_word.hunger.0'), CONTENT.text('needs.stage_word.hunger.1'),
                CONTENT.text('needs.stage_word.hunger.2'), CONTENT.text('needs.stage_word.hunger.3'))[level]
    return (CONTENT.text('needs.stage_word.thirst.0'), CONTENT.text('needs.stage_word.thirst.1'),
            CONTENT.text('needs.stage_word.thirst.2'), CONTENT.text('needs.stage_word.thirst.3'))[level]


def stage_word(save, need):
    """The word for `personage`: also stage 0 ("geen honger")."""
    return _word(need, stage(save['wilderness'][need]))


def prompt_words(save):
    """The need part of the prompt: only needs above stage 0, thirst first, joined; '' when there is none."""
    wild = save['wilderness']
    words = {need: _word(need, stage(wild[need])) for need in NEEDS if stage(wild[need]) > 0}
    if len(words) == 2:
        return CONTENT.text('needs.prompt.both', thirst=words['thirst'], hunger=words['hunger'])
    return next(iter(words.values()), '')


def _variants(key):
    """Literal text calls (the validator reads literal keys); one tuple per message kind."""
    a = {
        'hunger.1': (CONTENT.text('needs.hunger.1.v1'), CONTENT.text('needs.hunger.1.v2'), CONTENT.text('needs.hunger.1.v3')),
        'hunger.2': (CONTENT.text('needs.hunger.2.v1'), CONTENT.text('needs.hunger.2.v2'), CONTENT.text('needs.hunger.2.v3')),
        'hunger.3': (CONTENT.text('needs.hunger.3.v1'), CONTENT.text('needs.hunger.3.v2'), CONTENT.text('needs.hunger.3.v3')),
        'thirst.1': (CONTENT.text('needs.thirst.1.v1'), CONTENT.text('needs.thirst.1.v2'), CONTENT.text('needs.thirst.1.v3')),
        'thirst.2': (CONTENT.text('needs.thirst.2.v1'), CONTENT.text('needs.thirst.2.v2'), CONTENT.text('needs.thirst.2.v3')),
        'thirst.3': (CONTENT.text('needs.thirst.3.v1'), CONTENT.text('needs.thirst.3.v2'), CONTENT.text('needs.thirst.3.v3')),
        'remind.2.hunger': (CONTENT.text('needs.remind.2.hunger.v1'), CONTENT.text('needs.remind.2.hunger.v2')),
        'remind.2.thirst': (CONTENT.text('needs.remind.2.thirst.v1'), CONTENT.text('needs.remind.2.thirst.v2')),
        'remind.2.both': (CONTENT.text('needs.remind.2.both.v1'), CONTENT.text('needs.remind.2.both.v2')),
        'remind.3.hunger': (CONTENT.text('needs.remind.3.hunger.v1'), CONTENT.text('needs.remind.3.hunger.v2')),
        'remind.3.thirst': (CONTENT.text('needs.remind.3.thirst.v1'), CONTENT.text('needs.remind.3.thirst.v2')),
        'remind.3.both': (CONTENT.text('needs.remind.3.both.v1'), CONTENT.text('needs.remind.3.both.v2')),
        'broke': (CONTENT.text('needs.broke_hint.v1'), CONTENT.text('needs.broke_hint.v2')),
        'greedy.hunger': (CONTENT.text('needs.greedy.hunger.v1'), CONTENT.text('needs.greedy.hunger.v2')),
        'greedy.thirst': (CONTENT.text('needs.greedy.thirst.v1'), CONTENT.text('needs.greedy.thirst.v2')),
    }
    return a[key]


def _pick(game, key):
    """One variant; not the one shown last for this kind when there is a choice (memory per session, not saved)."""
    options = _variants(key)
    memory = game.__dict__.setdefault('_needs_last', {})
    last = memory.get(key)
    index = (clock_minutes(game.s['worldClock']) // 7) % len(options) if last is None else (last + 1) % len(options)
    memory[key] = index
    return options[index]


# ---- one command ---------------------------------------------------------------------------------------------

def begin(game):
    """Snapshot before a command."""
    wild = game.s['wilderness']
    repair(wild)
    return {'clock': clock_minutes(game.s['worldClock']), 'hunger': wild['hunger'], 'thirst': wild['thirst'],
            'wild': dict(wild)}


def is_answer(command):
    """A quest, work or interview answer: no need line is printed inside it (the line waits for the next command)."""
    words = command.split()
    inner = words[1:-1]                      # a joining word needs something before and after it
    return ('antwoord' in words[:3]
            or (words[:1] in (['praat'], ['spreek']) and 'over' in inner)
            or (words[:1] == ['vraag'] and ('naar' in inner or 'over' in inner))
            or (words[:1] == ['geef'] and 'aan' in inner))


def _rise(game, snap, command):
    wild = game.s['wilderness']
    start, now = snap['clock'], clock_minutes(game.s['worldClock'])
    elapsed = now - start
    if elapsed <= 0 or command == 'slaap':               # sleep pauses the needs
        return
    for need in ('hunger', 'thirst'):
        per_minute = RATE_PER_HOUR[need] * UNITS // 60
        fast_minutes = max(0, min(now, wild[need + '_fast_until']) - start)
        units = per_minute * elapsed + per_minute * fast_minutes * (FAST_FACTOR_NUM - FAST_FACTOR_DEN) // FAST_FACTOR_DEN
        total = wild[need + '_rem'] + units
        points, wild[need + '_rem'] = divmod(total, UNITS)
        value = wild[need]
        # the wilderness rise of this very command is already in `value`: only the time rise is capped on a long jump
        new = min(100, value + points)
        if elapsed > JUMP_CAP_MINUTES and value < JUMP_CAP_VALUE + 1:
            new = min(new, max(value, JUMP_CAP_VALUE))
            wild[need + '_rem'] = 0
        if new >= 100:
            wild[need + '_rem'] = 0
        wild[need] = new


def _severe_meals(game, snap):
    """The needs relieved by this command while at the severe stage before it (checked before the time rise)."""
    wild = game.s['wilderness']
    return [need for need in ('hunger', 'thirst') if wild[need] < snap[need] and snap[need] >= STAGE_FROM[2]]


def _start_windows(game, snap, needs):
    """Eating or drinking at the severe stage opens (or resets) the 1.5x window; the line only the first time."""
    wild = game.s['wilderness']
    now = clock_minutes(game.s['worldClock'])
    lines = []
    for need in needs:
        if wild[need + '_fast_until'] <= snap['clock']:
            lines.append(need)
        wild[need + '_fast_until'] = now + FAST_WINDOW_MINUTES
    return lines


def _cheapest_food(game):
    market = foundation.market_items(game.s['room'], game.s)
    prices = [item['price'] for item in market.values() if item.get('type') in ('food', 'prepared_food')]
    return min(prices) if prices else foundation.SHOP['appel']['price']


def _is_broke(game):
    return purse.purse_value(foundation.initialize(game.s)) < _cheapest_food(game)


def finish(game, snap, command):
    """After a command: window, time rise, nudges. Returns True when the saved state changed."""
    s = game.s
    wild = s['wilderness']
    severe = _severe_meals(game, snap)
    relieved = {need for need in NEEDS if wild[need] < snap[need]}      # eaten or drunk: the stage only goes down
    _rise(game, snap, command)
    greedy = _start_windows(game, snap, severe)
    if any(stage(wild[need]) >= 2 for need in NEEDS) and clock_minutes(s['worldClock']) > snap['clock']:
        wild['need_note_cmds'] += 1      # counts commands that took game time: a command that changes nothing leaves the save as it was
    mode = echo.mode_of(s)
    pending = PENDING.setdefault(game, [])      # a greedy line that had to wait (session memory, not saved)
    pending.extend(need for need in greedy if need not in pending)
    if s['foundation'].get('transit') or is_answer(command):
        return wild != snap['wild']
    if mode != 'uit':
        for need in pending:
            print(_pick(game, f'greedy.{need}'))
    pending.clear()
    now = clock_minutes(s['worldClock'])
    announced = False
    for need in NEEDS:
        level = stage(wild[need])
        shown = wild[need + '_stage']
        if level > shown and level > 0 and need not in relieved:
            print(_pick(game, f'{need}.{level}'))
            announced = True
        if level != shown:
            wild[need + '_stage'] = level
    if announced:
        wild['need_note_at'] = now
        wild['need_note_cmds'] = 0
    if mode != 'uit' and not announced:
        _remind(game, now)
    return wild != snap['wild']


def _remind(game, now):
    wild = game.s['wilderness']
    if wild['need_note_cmds'] < REMIND_COMMANDS:
        return
    due = [need for need in NEEDS if stage(wild[need]) >= 2
           and now - wild['need_note_at'] >= REMIND_HOURS[stage(wild[need])] * 60]
    if not due:
        return
    level = max(stage(wild[need]) for need in due)
    kind = 'both' if len(due) == 2 else due[0]
    print(_pick(game, f'remind.{level}.{kind}'))
    if _is_broke(game):
        print(_pick(game, 'broke'))
    wild['need_note_at'] = now
    wild['need_note_cmds'] = 0
