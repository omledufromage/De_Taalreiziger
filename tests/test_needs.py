"""Hunger and thirst (spec docs/design/05): time rise, caps, stage lines, reminders, the greedy window, broke hint."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import echo, needs, purse, transit
from taalreiziger.engine.world_clock import advance_clock, clock_minutes

C = needs.CONTENT
HR, TR = needs.RATE_PER_HOUR['hunger'], needs.RATE_PER_HOUR['thirst']   # points per game hour
HUNGER_STAGE = {n: [C.text(f'needs.hunger.{n}.v1'), C.text(f'needs.hunger.{n}.v2'), C.text(f'needs.hunger.{n}.v3')] for n in (1, 2, 3)}
THIRST_STAGE = {n: [C.text(f'needs.thirst.{n}.v1'), C.text(f'needs.thirst.{n}.v2'), C.text(f'needs.thirst.{n}.v3')] for n in (1, 2, 3)}
REMIND = {(lv, kind): [C.text(f'needs.remind.{lv}.{kind}.v1'), C.text(f'needs.remind.{lv}.{kind}.v2')]
          for lv in (2, 3) for kind in ('hunger', 'thirst', 'both')}
BROKE = [C.text('needs.broke_hint.v1'), C.text('needs.broke_hint.v2')]
GREEDY = {k: [C.text(f'needs.greedy.{k}.v1'), C.text(f'needs.greedy.{k}.v2')] for k in ('hunger', 'thirst')}


def shown(text, pool):
    return sum(text.count(line) for line in pool)


def any_need_line(text):
    pools = [*HUNGER_STAGE.values(), *THIRST_STAGE.values(), *REMIND.values(), BROKE, *GREEDY.values()]
    return any(shown(text, pool) for pool in pools)


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    n_slots = iter(range(100))

    def new_game(**wild):
        slot = f'n{next(n_slots)}'
        save = terminal.fresh()
        save['wilderness'].update(wild)
        for need in ('hunger', 'thirst'):                       # a state set by hand counts as already announced
            save['wilderness'][need + '_stage'] = needs.stage(save['wilderness'][need])
        terminal.persist(slot, save)
        return terminal.Game(slot)

    def run(game, command):
        out = StringIO()
        with redirect_stdout(out):
            assert game.run(command), command
        return out.getvalue()

    def jump(game, minutes, command='kijk'):
        """A clock jump inside one command, as a journey or a shift makes it."""
        snap = needs.begin(game)
        advance_clock(game.s, minutes)
        out = StringIO()
        with redirect_stdout(out):
            needs.finish(game, snap, command)
        return out.getvalue()

    # 1. time rise: wacht 5 -> 5 hours of the rates; sleep adds nothing
    g = new_game()
    run(g, 'wacht 5')
    w = g.s['wilderness']
    assert (w['hunger'], w['thirst']) == (5 * HR, 5 * TR), w
    run(g, 'slaap')
    assert (w['hunger'], w['thirst']) == (5 * HR, 5 * TR), w
    # fractions are kept: 20 walks of 7 minutes (140 minutes) keep their fractions (not 0)
    g = new_game()
    for _ in range(20):
        jump(g, 7)
    assert g.s['wilderness']['hunger'] == 140 * HR // 60 and g.s['wilderness']['thirst'] == 140 * TR // 60, g.s['wilderness']

    # 2. jump cap: more than 2 game hours stops at 84; 90 rises normally; a 2-hour shift from 80 ends at 80 + 2 hours of the rate
    g = new_game(hunger=60)
    jump(g, 48 * 60)
    assert g.s['wilderness']['hunger'] == 84 and g.s['wilderness']['thirst'] == 84, g.s['wilderness']
    g = new_game(hunger=90, thirst=0)
    jump(g, 48 * 60)
    assert g.s['wilderness']['hunger'] == 100
    g = new_game(thirst=80)
    jump(g, 120)
    assert g.s['wilderness']['thirst'] == 80 + 2 * TR == 86
    g = new_game(thirst=80)
    jump(g, 121)
    assert g.s['wilderness']['thirst'] == 84
    g = new_game(hunger=60)
    run(g, 'wacht 12')
    assert g.s['wilderness']['hunger'] == 84

    # 3. the wilderness rise per move stays on top
    g = new_game(turns=2)
    run(g, 'n')                                             # r0_0_0 -> wild_3_7 (area 33), the third such move
    w = g.s['wilderness']
    assert terminal.ROOMS[g.s['room']]['area'] == 33 and w['turns'] == 3
    minutes = clock_minutes(g.s['worldClock']) - (0 * 1440 + 480)
    w = g.s['wilderness']
    # the move adds 3 thirst on top of the time rise (the move is the third wilderness step, 7 minutes on foot or more)
    assert w['thirst'] == 3 + minutes * TR // 60 and w['hunger'] == minutes * HR // 60, (w, minutes)

    # 4. a stage change prints one line, once; two stages in one command print only the higher one
    g = new_game(hunger=38, thirst=0)
    text = run(g, 'wacht 1')
    assert g.s['wilderness']['hunger'] == 38 + HR == 40
    assert shown(text, HUNGER_STAGE[1]) == 1 and shown(text, [*HUNGER_STAGE[2], *HUNGER_STAGE[3]]) == 0, text
    assert not any_need_line(run(g, 'kijk'))
    g = new_game(hunger=45, thirst=0)
    text = run(g, 'wacht 12')                              # 45 -> 69
    assert shown(text, HUNGER_STAGE[2]) == 1 and shown(text, HUNGER_STAGE[1]) == 0, text
    g = new_game(hunger=0, thirst=10)
    text = run(g, 'wacht 12')                              # 12 hours: hunger 24, thirst 46: only thirst crosses
    assert shown(text, THIRST_STAGE[1]) == 1 and shown(text, HUNGER_STAGE[1]) == 0, text
    # eating down a stage prints nothing new; rising again prints again
    g = new_game(hunger=66)
    g.s['foundation']['goods']['brood'] = 2
    text = run(g, 'eet brood')
    assert g.s['wilderness']['hunger'] == 31 and not any_need_line(text) and g.s['wilderness']['hunger_stage'] == 0
    text = run(g, 'wacht 6')                              # 31 -> 43
    assert shown(text, HUNGER_STAGE[1]) == 1, text

    # 5. reminder timing: stage 2 not within 4 hours, stage 3 not within 2 hours, never within 10 commands
    g = new_game(hunger=66, thirst=0)
    g.s['wilderness']['need_note_at'] = clock_minutes(g.s['worldClock'])
    first = None
    for i in range(1, 13):
        text = run(g, 'wacht 1')
        g.s['wilderness'].update(hunger=66, thirst=0)         # hold the stage; the count and time still run
        if shown(text, REMIND[(2, 'hunger')]):
            first = i
            break
    assert first == 10, first                                  # 4 hours were over at command 4, the 10 commands at 10
    assert g.s['wilderness']['need_note_cmds'] == 0
    g = new_game(hunger=90, thirst=0)
    now = clock_minutes(g.s['worldClock'])
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=now - 30)
    assert not shown(run(g, 'wacht 1'), REMIND[(3, 'hunger')]), 'only 90 minutes since the last line: stage 3 needs 120'
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=clock_minutes(g.s['worldClock']) - 119)
    assert shown(run(g, 'wacht 1'), REMIND[(3, 'hunger')]) == 1
    g = new_game(hunger=90, thirst=0)
    g.s['wilderness'].update(need_note_cmds=8, need_note_at=0)
    assert not shown(run(g, 'wacht 1'), REMIND[(3, 'hunger')])                   # this is only the 9th command
    assert shown(run(g, 'wacht 1'), REMIND[(3, 'hunger')]) == 1                  # the 10th
    g = new_game(hunger=90, thirst=0)
    g.s['wilderness'].update(need_note_cmds=9, need_note_at=0)
    assert shown(run(g, 'wacht 1'), REMIND[(3, 'hunger')]) == 1
    # stage 1 never reminds; both due -> one combined line
    g = new_game(hunger=45, thirst=45)
    g.s['wilderness'].update(need_note_cmds=50, need_note_at=0)
    assert not any_need_line(run(g, 'kijk') + run(g, 'wacht 1'))
    g = new_game(hunger=90, thirst=90)
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=0)
    text = run(g, 'wacht 1')
    assert shown(text, REMIND[(3, 'both')]) == 1 and shown(text, REMIND[(3, 'hunger')] + REMIND[(3, 'thirst')]) == 0, text
    g = new_game(hunger=70, thirst=90)
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=0)
    assert shown(run(g, 'wacht 1'), REMIND[(3, 'both')]) == 1             # the higher of the two stages

    # 6. nothing inside an answer or during transit; the line comes with the next command
    g = new_game(hunger=30)
    snap = needs.begin(g)
    advance_clock(g.s, 600)
    for answer in ('werk antwoord 12', 'opdracht antwoord x', 'quest antwoord x', 'praat ivo over groepsbezoek'):
        out = StringIO()
        with redirect_stdout(out):
            needs.finish(g, snap, answer)
        assert out.getvalue() == '', answer
    assert g.s['wilderness']['hunger_stage'] == 0
    g.s['foundation']['transit'] = {'x': 1}
    out = StringIO()
    with redirect_stdout(out):
        needs.finish(g, snap, 'onderweg')
    assert out.getvalue() == '' and g.s['wilderness']['hunger_stage'] == 0
    g.s['foundation'].pop('transit')
    text = run(g, 'kijk')
    assert shown(text, HUNGER_STAGE[2]) == 1, text

    # 6b. the answer forms: vraag ... naar/over ..., geef ... aan ... and the existing ones; plain commands are not answers
    for form in ('werk antwoord 12', 'quest vervolg antwoord x', 'onderweg antwoord 1', 'praat ivo over groepsbezoek',
                 'spreek met ivo over de reis', 'vraag ivo naar de weg', 'vraag ivo over het werk', 'geef pakket aan fien'):
        assert needs.is_answer(form), form
    for form in ('kijk', 'wacht 3', 'praat ivo', 'vraag ivo', 'geef pakket', 'eet brood', 'koop brood', 'werk', 'quest', 'onderweg'):
        assert not needs.is_answer(form), form
    g = new_game(hunger=30)
    snap = needs.begin(g)
    advance_clock(g.s, 600)
    for form in ('vraag ivo naar de weg', 'geef pakket aan fien'):
        with redirect_stdout(StringIO()) as out:
            needs.finish(g, snap, form)
        assert out.getvalue() == '' and g.s['wilderness']['hunger_stage'] == 0, form

    # 6c. real commands through Game.run: a work answer crosses a stage silently; the line comes with the next command
    g = new_game(hunger=62)
    g.s['room'] = 'fd_bg_r05'
    g.s['foundation']['purse'] = purse.from_legacy(300)
    run(g, 'beroep koerier')
    run(g, 'werk')
    assert g.s['wilderness']['hunger'] < 65 and g.s['wilderness']['hunger_stage'] == 1
    job = next(j for j in terminal.foundation.PROFESSION_JOBS['koerier'] if j['id'] == g.s['foundation']['job_info'])
    text = run(g, 'werk antwoord ' + job['answers'][0])
    assert g.s['wilderness']['hunger'] >= 65 and g.s['wilderness']['hunger_stage'] == 1, g.s['wilderness']
    assert 'verdien' in text and not any_need_line(text), text
    assert shown(run(g, 'kijk'), HUNGER_STAGE[2]) == 1
    assert not any_need_line(run(g, 'kijk'))
    # a quest answer and an `opdracht antwoord` (the contract quest answers through both spellings)
    for spelling in ('quest', 'opdracht'):
        g = new_game(hunger=30)
        g.s['room'] = 'fd_wd_stop'
        run(g, 'quest neem ' + terminal.quest_system.CONTRACT_ID)
        g.s['wilderness']['hunger'] = 66              # a stage crossing that is pending when the answer is given
        text = run(g, spelling + ' antwoord de gewone karavaan veertig koperstukken twee dagen')
        assert g.s['foundation']['quest_state'] == 'delivery' and not any_need_line(text), (spelling, text)
        assert g.s['wilderness']['hunger_stage'] == 0
        assert shown(run(g, 'kijk'), HUNGER_STAGE[2]) == 1

    # 6d. a real journey: silent on the road (departure, practice, answer), the lines on arrival, never above 84
    scene_key, scene = next((k, v) for k, v in transit.SCENES.items() if v['medium'] == 'road')
    origin, destination = scene['endpoints']
    kind = 'gewone'
    name = terminal.foundation.destination_name(destination)
    g = new_game(hunger=60, thirst=60)
    g.s['room'] = origin
    g.s['foundation']['purse'] = purse.from_legacy(300)
    text = run(g, f'reis {name} {kind} verken')
    assert g.s['foundation'].get('transit') and not any_need_line(text), text
    assert g.s['wilderness']['hunger'] > 60 and g.s['wilderness']['hunger_stage'] == 1
    text = run(g, 'onderweg') + run(g, f'onderweg antwoord {scene["correct"]}')
    assert not any_need_line(text) and g.s['wilderness']['hunger_stage'] == 1
    text = run(g, 'verder')
    assert g.s['room'] == destination and 'transit' not in g.s['foundation']
    assert shown(text, HUNGER_STAGE[2]) == 1 and shown(text, THIRST_STAGE[2]) == 1, text
    assert not shown(text, [*HUNGER_STAGE[3], *THIRST_STAGE[3]])
    assert g.s['wilderness']['hunger'] <= 84 and g.s['wilderness']['thirst'] <= 84, g.s['wilderness']
    assert not any_need_line(run(g, 'kijk'))
    # the one-command journey (no scene) prints its line after its own output, once
    g = new_game(hunger=60, thirst=0)
    g.s['room'] = origin
    g.s['foundation']['purse'] = purse.from_legacy(300)
    text = run(g, f'reis {name} {kind}')
    assert shown(text, HUNGER_STAGE[2]) == 1 and g.s['wilderness']['hunger'] <= 84, text

    # 7. greedy window
    def meal(game, need, before):
        game.s['wilderness'][need] = before
        game.s['foundation']['goods']['appel'] = 3
        game.s['wilderness'][need + '_stage'] = needs.stage(before)
        game.s['wilderness']['water'] = 3
        return run(game, 'eet gekochte appel' if need == 'hunger' else 'drink')

    g = new_game()
    now = clock_minutes(g.s['worldClock'])
    text = meal(g, 'hunger', 84)
    assert g.s['wilderness']['hunger_fast_until'] == 0 and not shown(text, GREEDY['hunger']), text
    text = meal(g, 'hunger', 85)
    now = clock_minutes(g.s['worldClock'])
    assert g.s['wilderness']['hunger_fast_until'] == now + 1440 and shown(text, GREEDY['hunger']) == 1, text
    run(g, 'wacht 2')
    later = clock_minutes(g.s['worldClock'])
    text = meal(g, 'hunger', 90)                                  # second severe meal inside the window: reset, no new line
    assert g.s['wilderness']['hunger_fast_until'] == later + 1440 and not shown(text, GREEDY['hunger']), text
    g.s['wilderness'].update(hunger=10, thirst=0, hunger_rem=0, thirst_rem=0)
    run(g, 'wacht 2')                                              # 1.5 times the rate for 2 hours, not 1 times
    assert g.s['wilderness']['hunger'] == 10 + 2 * HR * 3 // 2 and 2 * HR * 3 // 2 != 2 * HR, g.s['wilderness']
    run(g, 'wacht 12')
    run(g, 'wacht 12')                                             # the window ends after 24 hours
    g.s['wilderness'].update(hunger=10, hunger_rem=0)
    run(g, 'wacht 2')
    assert g.s['wilderness']['hunger'] == 10 + 2 * HR
    # thirst: water at 85+
    g = new_game()
    text = meal(g, 'thirst', 95)
    assert g.s['wilderness']['thirst'] == 55 and shown(text, GREEDY['thirst']) == 1, text
    g.s['wilderness'].update(thirst=0, thirst_rem=0, hunger=0)
    run(g, 'wacht 1')
    assert g.s['wilderness']['thirst'] == TR * 3 // 2, g.s['wilderness']       # 1.5 times the rate inside the window (4.5 -> 4, the half is carried)
    # every relief source: whatever lowers the need from 85+ opens the window (the guild travel kit does it directly)
    g = new_game(hunger=90, thirst=90)
    snap = needs.begin(g)
    g.s['wilderness'].update(hunger=55, thirst=10)
    with redirect_stdout(StringIO()) as out:
        needs.finish(g, snap, 'gebruik reispakket')
    assert g.s['wilderness']['hunger_fast_until'] > 0 and g.s['wilderness']['thirst_fast_until'] > 0
    assert shown(out.getvalue(), GREEDY['hunger']) == 1 and shown(out.getvalue(), GREEDY['thirst']) == 1
    # a relief inside an answer or on a journey does not print the greedy line there: it waits for the next command
    for hold in ('werk antwoord 12', 'vraag ivo naar de weg', 'onderweg'):
        g = new_game(hunger=90)
        snap = needs.begin(g)
        g.s['wilderness']['hunger'] = 55
        if hold == 'onderweg':
            g.s['foundation']['transit'] = {'x': 1}
        with redirect_stdout(StringIO()) as out:
            needs.finish(g, snap, hold)
        assert out.getvalue() == '' and g.s['wilderness']['hunger_fast_until'] > 0, hold
        g.s['foundation'].pop('transit', None)
        text = run(g, 'kijk')
        assert shown(text, GREEDY['hunger']) == 1, (hold, text)
        assert not shown(run(g, 'kijk'), GREEDY['hunger'])
    # a kitchen dish and a bought brood
    g = new_game(hunger=90)
    g.s['foundation']['goods']['brood'] = 1
    text = run(g, 'eet brood')
    assert g.s['wilderness']['hunger_fast_until'] > 0 and shown(text, GREEDY['hunger']) == 1
    g = new_game(hunger=90)
    dish = next(iter(terminal.foundation.KITCHEN_MENU))
    g.s['foundation']['goods'][dish] = 1
    run(g, f'eet {dish}')
    assert g.s['wilderness']['hunger_fast_until'] > 0

    # 8. broke hint: with a stage-2/3 reminder when the purse is below the cheapest food, never at stage 1
    g = new_game(hunger=70, thirst=0)
    g.s['foundation']['purse'] = purse.empty()
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=0)
    text = run(g, 'wacht 1')
    assert shown(text, REMIND[(2, 'hunger')]) == 1 and shown(text, BROKE) == 1, text
    g = new_game(hunger=70, thirst=0)
    g.s['foundation']['purse'] = purse.from_legacy(500)
    g.s['wilderness'].update(need_note_cmds=10, need_note_at=0)
    text = run(g, 'wacht 1')
    assert shown(text, REMIND[(2, 'hunger')]) == 1 and shown(text, BROKE) == 0, text
    g = new_game(hunger=45, thirst=0)
    g.s['foundation']['purse'] = purse.empty()
    g.s['wilderness'].update(need_note_cmds=50, need_note_at=0)
    assert not any_need_line(run(g, 'wacht 1'))

    # 9. nothing else changes at 100 (compare a scripted run with needs at 0)
    def market_room():
        return next(r for r, d in terminal.ROOMS.items()
                    if any(i.get('type') in ('food', 'prepared_food') for i in terminal.foundation.market_items(r, terminal.fresh()).values()))

    def scripted(hunger, thirst):
        """Movement, waiting, a purchase, a work shift with its answer and a quest answer; need lines are taken out."""
        game = new_game(hunger=hunger, thirst=thirst)
        game.s['foundation']['purse'] = purse.from_legacy(300)
        trail = []
        pools = [*HUNGER_STAGE.values(), *THIRST_STAGE.values(), *REMIND.values(), BROKE, *GREEDY.values()]

        def step(command):
            random.seed(7); echo.RNG.seed(7)                 # shop and quest flavour lines are random
            text = run(game, command)
            for pool in pools:
                for line in pool:
                    text = text.replace(line, '')
            text = '\n'.join(l for l in text.splitlines() if l.strip())         # the removed lines leave blank ones
            trail.append((command, text, game.s['room'], dict(game.s['worldClock']), purse.purse_value(game.s['foundation']),
                          sorted(game.s['done']), list(game.s['visited']), game.s['foundation']['quest_state'],
                          len(game.s['foundation']['career']['paid_jobs']), len(game.s['foundation']['learning_evidence'])))
        for command in ('n', 's', 'wacht 3', 'inventaris', 'geld', 'o', 'w', 'wacht 12', 'kijk'):
            step(command)
        game.s['room'] = market_room()
        market = terminal.foundation.market_items(game.s['room'], game.s)
        food = next(k for k, i in market.items() if i.get('type') in ('food', 'prepared_food'))
        step('koop ' + (market[food]['nl'] if 'nl' in market[food] else food))
        game.s['room'] = 'fd_bg_r05'
        step('beroep koerier')
        step('werk')
        job = next(j for j in terminal.foundation.PROFESSION_JOBS['koerier'] if j['id'] == game.s['foundation']['job_info'])
        step('werk antwoord ' + job['answers'][0])
        game.s['room'] = 'fd_wd_stop'
        step('quest neem ' + terminal.quest_system.CONTRACT_ID)
        step('quest antwoord de gewone karavaan veertig koperstukken twee dagen')
        step('kijk')
        return trail
    zero, full = scripted(0, 0), scripted(100, 100)
    for a, b in zip(zero, full):
        assert a == b, (a, b)
    assert zero == full
    assert any(step[0].startswith('werk antwoord') and step[1].strip() for step in zero)
    assert any(step[8] == 1 for step in zero) and zero[-1][7] == 'delivery', zero[-1]

    # 11. `vertelling`: uit shows stage lines only; kort and volledig show reminders and the greedy line too
    for mode, extra in (('uit', False), ('kort', True), ('volledig', True)):
        g = new_game(hunger=45, thirst=0)
        g.s.setdefault('magicSettings', {})['echo'] = mode
        text = run(g, 'wacht 12')
        assert shown(text, HUNGER_STAGE[2]) == 1, (mode, text)
        g.s['wilderness'].update(need_note_cmds=10, need_note_at=0)
        text = run(g, 'wacht 1')
        assert bool(shown(text, REMIND[(2, 'hunger')])) is extra, (mode, text)
        g.s['wilderness'].update(hunger=90)
        g.s['wilderness']['hunger_stage'] = 3
        g.s['foundation']['goods']['brood'] = 1
        text = run(g, 'eet brood')
        assert g.s['wilderness']['hunger_fast_until'] > 0
        assert bool(shown(text, GREEDY['hunger'])) is extra, (mode, text)

    # the window and the counters survive a reload
    g = new_game(hunger=90)
    g.s['foundation']['goods']['brood'] = 1
    run(g, 'eet brood')
    until = g.s['wilderness']['hunger_fast_until']
    assert until and terminal.load(g.slot)['wilderness']['hunger_fast_until'] == until

print('needs: ok')
