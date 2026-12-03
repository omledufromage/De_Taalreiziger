"""Narrated echo, phase 2 batch B3 (docs/design/02-narrated-echo.md, 10.1): the answer echoes of `werk antwoord` and
`opdracht antwoord`, with D2 (Marcio, 2026-12-03): always shown, also under `vertelling uit`.

The Dutch used here is test fixture text, not game content: the answer echoes, the reaction and the remainder lines
are the writer's. Every game test patches fixture content in; the section "no content" runs without it.
"""
from contextlib import contextmanager, redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.content_loader import read_content
from taalreiziger.engine import careers, echo, foundation, professions, purse

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
SAVES = Path(TEMP.name)
patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups').start()
echo.use_content(copy.deepcopy(BASE))
echo.seed(3)

JOB_KEYS = [f'echo_jobs_{c}_{n}' for c in ('koerier', 'handelaar', 'geleerde') for n in (1, 2, 3)] + \
           [f'echo_guild_board_{c}_{n}' for c in ('koerier', 'handelaar', 'geleerde') for n in (1, 2)] + \
           [f'echo_jobs_nood_{n}' for n in range(1, 11)]
ECHOES = {key: [f'Fixture {key} A.', f'Fixture {key} B.'] for key in JOB_KEYS}
TEXTS = {'accept_answer_print_echo': 'Het levert {pay:cijfer} en 1 beroepservaring op.',
         'accept_answer_print_2_echo': 'Je krijgt {pay:cijfer} voor reiskosten.',
         'accept_answer_print_7_echo': 'De opleidingsopdracht is geregistreerd.'}
OLD = {'new': careers.CONTENT.text('accept_answer_print', pay=25), 'training': careers.CONTENT.text('accept_answer_print_7'),
       'repeat': careers.CONTENT.text('accept_answer_print_2', pay=25)}
CONTRACT_ECHO = ['Fixture contract A voor {price:cijfer}.', 'Fixture contract B voor {price:cijfer}.']
CONTRACT_REACTION = ['{Person} schuift het pakket over de toonbank: “Alsjeblieft.”', '{Person} knikt kort: “Veel succes.”']
CONTRACT_TEXTS = {'run_print_16_echo': 'Rest: {reward:cijfer}.'}


@contextmanager
def job_content(echoes=True, texts=True):
    with patch.dict(professions.CONTENT.record, {'echoes': ECHOES if echoes else {}}), \
            patch.dict(careers.CONTENT.record['texts'], TEXTS if texts else {}):
        yield


@contextmanager
def contract_content(choice=True, reaction=True, texts=True):
    echoes = {**({'echo_contract_choice': CONTRACT_ECHO} if choice else {}),
              **({'reaction_contract_accepted': CONTRACT_REACTION} if reaction else {})}
    with patch.dict(foundation.CONTENT.record, {'echoes': echoes}), \
            patch.dict(foundation.CONTENT.record['texts'], CONTRACT_TEXTS if texts else {}):
        yield


def new_game(slot, room='fd_wd_guild', **settings):
    save = terminal.fresh()
    save['room'] = room
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def job_game(slot, mode, **settings):
    """A game with a pending job in `mode`; returns (game, job id)."""
    game = new_game(slot, room='fd_wd_stop' if mode == 'recovery' else 'fd_wd_guild', **settings)
    f = game.s['foundation']
    if mode == 'recovery':
        f['purse'] = purse.from_legacy(0)
        say(game, 'werk nood')
    else:
        say(game, 'beroep koerier')
        if mode == 'training':
            f['career']['placements']['koerier']['paid'] = False
        if mode == 'repeat':
            f['career']['paid_jobs'] += ['k1', 'k2', 'k3']
            f['purse'] = purse.from_legacy(0)          # the repeat pay only tops up a low purse
        say(game, 'werk')
    check(f['job_pending'] and f['job_mode'] == mode if mode in ('recovery',) else f['job_pending'], mode, f)
    return game, f['job_info']


def answer_of(game, job_id):
    return next(job for jobs in (*professions.JOBS.values(), professions.NOOD_JOBS, *professions.GUILD_BOARD.values()) for job in jobs
                if job['id'] == job_id)['answers'][0]


# --- the echo keys ----------------------------------------------------------------------------------------------------------------
check(sorted(professions.ECHOES) == sorted(job['id'] for jobs in (*professions.JOBS.values(), *professions.GUILD_BOARD.values(), professions.NOOD_JOBS) for job in jobs))
check(len(professions.ECHOES) == 25 == len(JOB_KEYS))
with job_content():
    check(all(professions.echo_variants(job) == tuple(ECHOES[key]) for key, job in zip(
        JOB_KEYS, [j for c in ('koerier', 'handelaar', 'geleerde') for j in professions.JOBS[c]] +
        [j for c in ('koerier', 'handelaar', 'geleerde') for j in professions.GUILD_BOARD[c]] + professions.NOOD_JOBS)))
with job_content(echoes=False):
    check(professions.echo_variants(professions.JOBS['koerier'][0]) == ())            # no echo content: an empty list

# --- werk antwoord: each mode prints echo + the right remainder ---------------------------------------------------------------------
for mode, remainder in (('new', 'Het levert 25 koperstukken en 1 beroepservaring op.'), ('training', TEXTS['accept_answer_print_7_echo']),
                        ('repeat', 'Je krijgt {pay} voor reiskosten.'), ('recovery', 'Je krijgt {pay} voor reiskosten.')):
    with job_content():
        game, job_id = job_game(f'b3-{mode}', mode)
        f = game.s['foundation']
        before_coins, before_clock = purse.purse_value(f), dict(game.s['worldClock'])
        text = say(game, 'werk antwoord ' + answer_of(game, job_id))
        lines = [line for line in text.splitlines() if line.startswith(('Fixture', 'Het levert', 'Je krijgt', 'De opleidingsopdracht'))]
        key = next(k for k in JOB_KEYS if any(line.startswith(f'Fixture {k} ') for line in lines))
        paid = purse.purse_value(f) - before_coins
        check(len(lines) == 2 and lines[0] in ECHOES[key], mode, text)                       # echo first, then the remainder
        check(lines[1] == remainder.replace('{pay}', f'{paid} koperstukken'), mode, lines, paid)
        check('Correct begrepen' not in text and not f['job_pending'], mode, text)
        check(mode != 'training' or paid == 0)
        check(mode == 'training' or paid > 0, mode, paid)
        check(game.s['worldClock'] != before_clock)
        # reload: nothing pending, so no second echo
        game = terminal.Game(f'b3-{mode}')
        again = say(game, 'werk antwoord ' + answer_of(game, job_id))
        check(again == careers.CONTENT.text('accept_answer_print_3') + '\n', again)

# the same job answered again (repeat mode) does not repeat the echo text of the time before
with job_content():
    game = new_game('b3-vary')
    texts = []
    for _ in range(4):
        with redirect_stdout(StringIO()) as out:
            echo.answer(game, ECHOES['echo_jobs_koerier_1'])
        texts.append(out.getvalue())
    check(all(a != b for a, b in zip(texts, texts[1:])) and len(set(texts)) == 2, texts)

# --- refusals and wrong answers print no echo -----------------------------------------------------------------------------------------
with job_content():
    game, job_id = job_game('b3-wrong', 'new')
    f = game.s['foundation']
    before = copy.deepcopy(game.s)
    text = say(game, 'werk antwoord onzin')
    check(text.startswith('Dat is niet de gezochte informatie') and 'Fixture' not in text, text)
    check(game.s == before)                                                         # a wrong answer changes nothing
    game.s['room'] = 'fd_wd_gate'                                                   # the wrong place
    text = say(game, 'werk antwoord ' + answer_of(game, job_id))
    check(text == careers.CONTENT.text('accept_answer_print_4') + '\n' and f['job_pending'], text)
    game.s['room'] = 'fd_wd_guild'
    f['job_pending'] = False                                                        # no pending job
    check(say(game, 'werk antwoord ' + answer_of(game, job_id)) == careers.CONTENT.text('accept_answer_print_3') + '\n')
    f.update(job_pending=True, job_info='zzz')                                      # a job that no longer exists
    check(say(game, 'werk antwoord x') == careers.CONTENT.text('accept_answer_print_5') + '\n')
    # the recovery limit: no pay, no echo
    game, job_id = job_game('b3-limit', 'recovery')
    game.s['foundation']['purse'] = purse.from_legacy(careers.TRAVEL_FUND + 100)
    text = say(game, 'werk antwoord ' + answer_of(game, job_id))
    check('Fixture' not in text and text == careers.CONTENT.text('show_recovery_limit_print', TRAVEL_FUND=careers.TRAVEL_FUND) + '\n', text)
    check(game.s['foundation']['job_pending'])

# --- the echo changes nothing else: pay, clock, evidence, attempts are the same with and without it -----------------------------------------
def outcome(with_content, slot):
    context = job_content() if with_content else job_content(False, False)
    with context:
        game, job_id = job_game(slot, 'new')
        say(game, 'werk antwoord ' + answer_of(game, job_id))
        return copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})


check(outcome(True, 'b3-same-a') == outcome(False, 'b3-same-b'))

# --- D2: shown under `uit`, the reaction-free `kort` too -------------------------------------------------------------------------------
for setting in ('uit', 'kort', 'volledig'):
    with job_content():
        game, job_id = job_game(f'b3-{setting}', 'new', echo=setting)
        text = say(game, 'werk antwoord ' + answer_of(game, job_id))
        check('Fixture echo_' in text and 'Het levert 25 koperstukken' in text and 'Correct begrepen' not in text, setting, text)
with patch.object(echo, 'ANSWER_ECHO_ALWAYS', False), job_content():              # the constant is the one switch
    game, job_id = job_game('b3-switch', 'new', echo='uit')
    check(say(game, 'werk antwoord ' + answer_of(game, job_id)).endswith(OLD['new'] + '\n'))
    game, job_id = job_game('b3-switch2', 'new', echo='volledig')
    check('Fixture echo_' in say(game, 'werk antwoord ' + answer_of(game, job_id)))
check(echo.ANSWER_ECHO_ALWAYS is True)                                              # Marcio: "D2 yes"

# --- no content: the old line, whichever half is missing ------------------------------------------------------------------------------------------
for mode in ('new', 'training', 'repeat'):
    for echoes, texts in ((False, False), (False, True)):       # (echo text without remainder: the remainder texts are required content now)
        with job_content(echoes, texts):
            game, job_id = job_game(f'b3-none-{mode}-{echoes}-{texts}', mode, echo='uit')
            text = say(game, 'werk antwoord ' + answer_of(game, job_id))
            check(text.endswith(OLD[mode].replace('25', str(25)) + '\n') or OLD[mode].split('.')[0] in text, mode, echoes, texts, text)
            check('Fixture' not in text and 'Het levert' not in text, text)
# the unfilled variant: an echo with an unknown field is dropped, the old line stays
with patch.dict(professions.CONTENT.record, {'echoes': {key: ['Fixture {onbekend}.'] for key in JOB_KEYS}}), \
        patch.dict(careers.CONTENT.record['texts'], TEXTS):
    game, job_id = job_game('b3-unfilled', 'new')
    check(OLD['new'] in say(game, 'werk antwoord ' + answer_of(game, job_id)))

# --- opdracht antwoord ------------------------------------------------------------------------------------------------------------------------------------------
FARE = foundation.contract_fare()
OLD16 = foundation.CONTENT.text('run_print_16', price=foundation.ROUTES['gewone']['price'], reward=foundation.CONTRACT['reward_money'])
REWARD = format(foundation.CONTRACT['reward_money'], 'cijfer')


def contract_game(slot, room='fd_wd_stop', **settings):
    game = new_game(slot, room=room, **settings)
    game.s['foundation']['quest_state'] = 'active'
    game.save()
    return game


with contract_content():
    game = contract_game('b3-contract')
    f = game.s['foundation']
    coins = purse.purse_value(f)
    text = say(game, 'opdracht antwoord gewone 40 2')
    lines = text.splitlines()
    check(len(lines) == 3 and lines[0] in {t.replace('{price:cijfer}', format(FARE, 'cijfer')) for t in CONTRACT_ECHO}, text)
    check(lines[1] in {'Ilse schuift het pakket over de toonbank: “Alsjeblieft.”', 'Ilse knikt kort: “Veel succes.”'}, lines)
    check(lines[2] == f'Rest: {REWARD}.', lines)                                       # the remainder of the old line
    check(OLD16 not in text and 'Goed gekozen' not in text)
    check(f['quest_state'] == 'delivery' and f['quest_due'] > 0 and purse.purse_value(f) == coins)   # no money moves
    check(f['quest_attempts'] == 1)
    game = terminal.Game('b3-contract')                                                # reload: no second echo
    again = say(game, 'opdracht antwoord gewone 40 2')
    check('Fixture contract' not in again, again)
    # a wrong answer: no echo, the attempt is counted as before
    game = contract_game('b3-contract-wrong')
    text = say(game, 'opdracht antwoord gewone 41 2')
    check('Fixture contract' not in text and 'Ilse' not in text and text.startswith(foundation.CONTENT.text('run_print_53')), text)
    check(game.s['foundation']['quest_attempts'] == 1 and game.s['foundation']['quest_state'] == 'active')
    # a form slip: no echo, no attempt
    text = say(game, 'opdracht antwoord gewone 40 koperstuk 2')
    check('Fixture contract' not in text and game.s['foundation']['quest_attempts'] == 1 and 'Ilse' not in text, text)
    check(text != foundation.CONTENT.text('run_print_53') + '\n' and game.s['foundation']['quest_state'] == 'active', text)
    # the same output ends with the old state: delivery and the old prices
    game = contract_game('b3-contract-same')
    say(game, 'opdracht antwoord gewone 40 2')
    base_state = copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'})
with contract_content(False, False, False):
    game = contract_game('b3-contract-same2')
    say(game, 'opdracht antwoord gewone 40 2')
    check(copy.deepcopy({k: v for k, v in game.s.items() if k != 'savedAt'}) == base_state)       # the echo changes no state

# modes: D2 under `uit` (echo + remainder, no reaction); `kort` and `volledig`
with contract_content():
    for setting, reaction in (('volledig', True), ('kort', False), ('uit', False)):
        game = contract_game(f'b3-contract-{setting}', echo=setting)
        text = say(game, 'opdracht antwoord gewone 40 2')
        check('Fixture contract' in text and f'Rest: {REWARD}.' in text and OLD16 not in text, setting, text)
        check(('Ilse' in text) == reaction, setting, text)
        check(text.count('\n') == (3 if reaction else 2), setting, text)
    game = contract_game('b3-contract-away', room='fd_wd_gate')                         # the handler is not there
    text = say(game, 'opdracht antwoord gewone 40 2')
    check('Fixture contract' in text and 'Ilse' not in text and game.s['foundation']['quest_state'] == 'delivery', text)
    with patch.object(echo, 'ANSWER_ECHO_ALWAYS', False):
        game = contract_game('b3-contract-switch', echo='uit')
        check(say(game, 'opdracht antwoord gewone 40 2') == OLD16 + '\n')

# no content: the old line, whichever part is missing; the reaction alone may be missing
for choice, reaction, texts in ((False, False, False), (False, True, True)):
    with contract_content(choice, reaction, texts):
        game = contract_game(f'b3-contract-none-{choice}-{texts}')
        check(say(game, 'opdracht antwoord gewone 40 2') == OLD16 + '\n', choice, reaction, texts)
with contract_content(True, False, True):
    game = contract_game('b3-contract-noreaction')
    text = say(game, 'opdracht antwoord gewone 40 2')
    check(text.splitlines()[0].startswith('Fixture contract') and text.splitlines()[-1] == f'Rest: {REWARD}.' and 'Ilse' not in text, text)

# the reaction never repeats for the same person in a row
game = new_game('b3-contract-rep')
seen = []
for _ in range(6):
    with redirect_stdout(StringIO()) as out:
        echo.answer_reaction(game, CONTRACT_REACTION, {'npc': 'Handelaarster Ilse', 'npc_short_name': 'Ilse'})
    seen.append(out.getvalue())
check(all(a != b for a, b in zip(seen, seen[1:])) and len(set(seen)) == 2, seen)
for setting in ('kort', 'uit'):                                                             # a reaction only in `volledig`
    game = new_game(f'b3-rep-{setting}', echo=setting)
    with redirect_stdout(StringIO()) as out:
        check(echo.answer_reaction(game, CONTRACT_REACTION, {'npc': 'Ilse'}) is False)
    check(out.getvalue() == '')

# --- echo.answer / echo.answer_reaction on their own --------------------------------------------------------------------------------------------------------------
game = new_game('b3-unit')
with redirect_stdout(StringIO()) as out:
    check(echo.answer(game, ['Je ziet {price:cijfer}.'], price=FARE) is True)
    check(echo.answer(game, ['Je ziet {price:cijfer}.']) is False)                       # a missing field drops the variant
    check(echo.answer(game, ()) is False and echo.answer(game, None) is False)
    check(echo.answer_reaction(game, ['{Person} zegt: “Hoi.”'], None) is False)          # no person
    check(echo.answer_reaction(game, ['{Person} zegt: “Hoi.”'], {'npc': 'Ilse'}) is True)
check(out.getvalue().splitlines()[0] == f'Je ziet {format(FARE, "cijfer")}.' and 'Ilse zegt' in out.getvalue(), out.getvalue())

# --- the validator: the `echoes` group with a declared typed `price` ----------------------------------------------------------------------------------------
import tools.validate_content as vc   # noqa: E402
check(vc.PENDING_KEYS == set())   # every key has landed


def echoes_errors(echoes, fields):
    errors = []
    vc.check_echoes('x.json', {'echoes': echoes, 'echo_fields': fields}, errors)
    return errors


check(not echoes_errors({'echo_keuze': ['Je kiest voor {price:cijfer}.', 'De prijs is {price:woord}.'],
                         'reaction_ok': ['{Person} knikt: “Prima.”']}, {'echo_keuze': ['price']}))
check(any('price' in e and 'not available' in e for e in echoes_errors({'echo_keuze': ['Je kiest voor {price:cijfer}.']}, {})))   # undeclared
check(any('price' in e for e in echoes_errors({'echo_keuze': ['Je kiest voor {price:onzin}.']}, {'echo_keuze': ['price']})))      # unknown form
check(any('price' in e and 'not available' in e for e in echoes_errors(
    {'reaction_x': ['{Person} zegt: “Dat kost {price:cijfer}.”']}, {'echo_keuze': ['price']})))                                    # declared for another key
# the real content files validate with the pending keys, and a pending key that is used by no code is stale
check(vc.validate(ROOT) is not None)
with patch.object(vc, 'PENDING_KEYS', vc.PENDING_KEYS | {('careers', 'echoes', 'echo_niets')}):
    try:
        vc.validate(ROOT)
        check(False, 'a stale pending echo key was accepted')
    except ValueError as error:
        check('stale entries in PENDING_KEYS' in str(error) and 'echo_niets' in str(error), error)

print(f'test_echo_b3: {CHECKS} checks passed')
