"""Spec 03, B1: the exchange counter (`wissel`, the polite frames, the rules and refusals, the pointer outside a bank).

The bank room is a fixture: a copy of a market room with the data flag "bank": true. Exactly one real room carries the flag (B2: fd_wd_wisselkantoor).
Saves are temporary; the real saves are never touched."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal
from taalreiziger.engine import bank, purse

T = bank.CONTENT.text
MARKET = 'fd_wd_market'
BANK = 'test_bank_room'


def counts(g=0, s=0, c=0):
    return {'goud': g, 'zilver': s, 'koper': c}


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(command), command
    return out.getvalue()


def new_game(name, wallet, room=BANK):
    state = terminal.fresh()
    state['room'] = room
    state['foundation']['purse'] = dict(wallet)
    terminal.persist(name, state)
    return terminal.Game(name)


fixture = {**terminal.ROOMS[MARKET], 'id': BANK, 'bank': True}
assert not terminal.ROOMS[MARKET].get('bank')
assert [r['id'] for r in terminal.ROOMS.values() if r.get('bank')] == ['fd_wd_wisselkantoor'], 'exactly one real bank (B2)'

with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'), \
        patch.dict(terminal.ROOMS, {BANK: fixture}):

    def check(wallet, command, expect_purse, text_part=None):
        game = new_game('t', wallet)
        before = purse.purse_value(game.s['foundation'])
        out = run(game, command)
        f = game.s['foundation']
        assert f['purse'] == expect_purse, (command, f['purse'], out)
        assert purse.purse_value(f) == before, ('value changed', command)
        if text_part is not None:
            assert text_part in out, (command, out)
        return out

    # The happy path, every direction.
    check(counts(2, 0, 0), 'wissel 1 goudstuk in zilverstukken', counts(1, 10, 0), '1 goudstuk in 10 zilverstukken')
    check(counts(2, 0, 0), 'wissel 1 goudstuk in koperstukken', counts(1, 0, 100), '1 goudstuk in 100 koperstukken')
    check(counts(0, 5, 0), 'wissel 2 zilverstukken in koperstukken', counts(0, 3, 20))
    check(counts(0, 0, 50), 'wissel 30 koperstukken in zilverstukken', counts(0, 3, 20), '30 koperstukken in 3 zilverstukken')
    check(counts(0, 0, 250), 'wissel 200 koperstukken in goudstukken', counts(2, 0, 50))
    check(counts(0, 25, 0), 'wissel 20 zilverstukken in goudstukken', counts(2, 5, 0))
    check(counts(0, 0, 10), 'wissel 10 koperstukken in zilverstukken', counts(0, 1, 0), '10 koperstukken in 1 zilverstuk')
    check(counts(0, 0, 1), 'wissel 1 koperstuk in koperstukken', counts(0, 0, 1), T('same_coin'))
    # The purse line follows the exchange.
    out = check(counts(1, 0, 0), 'wissel 1 goudstuk in zilverstukken', counts(0, 10, 0))
    assert T('purse_after', purse=bank.money_format.purse_of(counts(0, 10, 0))) in out

    # Number words, case, spacing, punctuation, diacritics.
    check(counts(0, 5, 0), 'Wissel  Twee   zilverstukken IN koperstukken.', counts(0, 3, 20))
    check(counts(3, 0, 0), 'wissel een goudstuk in zilverstukken', counts(2, 10, 0))
    check(counts(3, 0, 0), 'wissel één goudstuk in zilverstukken', counts(2, 10, 0))
    check(counts(0, 0, 500), 'wissel honderdtwintig koperstukken in zilverstukken', counts(0, 12, 380))
    check(counts(0, 0, 500), 'wissel 1.20 koperstukken in zilverstukken', counts(0, 0, 500), T('usage'))

    # The request frames: the prepositions in, voor, tegen; the phrase before or after the verb; omwisselen; the polite frames.
    ok = counts(1, 10, 0)
    for line in ['Kunt u 1 goudstuk in zilverstukken wisselen?', 'Kunt u 1 goudstuk wisselen in zilverstukken?',
                 'Ik wil 1 goudstuk omwisselen in zilverstukken.', 'Ik zou graag 1 goudstuk willen omwisselen voor zilverstukken',
                 'Kunt u 1 goudstuk wisselen in zilverstukken, alstublieft?', 'Ik wil 1 goudstuk in zilverstukken wisselen.',
                 'Ik wil graag 1 goudstuk in zilverstukken wisselen.',
                 'Kan ik 1 goudstuk in zilverstukken wisselen?', 'Ik zou graag 1 goudstuk in zilverstukken willen wisselen.',
                 'Kunt u 1 goudstuk voor zilverstukken wisselen?', 'wissel 1 goudstuk voor zilverstukken',
                 'wissel 1 goudstuk tegen zilverstukken', 'Kunt u 1 goudstuk tegen zilverstukken omwisselen?',
                 'Kan ik 1 goudstuk in zilverstukken omwisselen?', 'omwisselen 1 goudstuk in zilverstukken',
                 'wisselen 1 goudstuk in zilverstukken', 'Kunt u mij 1 goudstuk in zilverstukken wisselen, alstublieft?',
                 # B-2/B-3: more frames, fillers, "bij u", "om", aub
                 'Kan u 1 goudstuk in zilverstukken wisselen?', 'Zou u 1 goudstuk in zilverstukken kunnen wisselen?',
                 'Mag ik 1 goudstuk in zilverstukken wisselen?', 'Kun je 1 goudstuk in zilverstukken wisselen?',
                 'Kunnen jullie 1 goudstuk in zilverstukken wisselen?', 'Kunt u hier 1 goudstuk in zilverstukken wisselen?',
                 'Kunt u voor mij 1 goudstuk in zilverstukken wisselen?',
                 'Kunt u 1 goudstuk in zilverstukken wisselen, aub?', 'Kunt u 1 goudstuk in zilverstukken wisselen a.u.b.',
                 'Kan ik bij u 1 goudstuk in zilverstukken wisselen?', 'Kunt u bij u 1 goudstuk in zilverstukken omwisselen?',
                 'wissel 1 goudstuk om in zilverstukken', 'Wissel 1 goudstuk om voor zilverstukken.']:
        check(counts(2, 0, 0), line, ok, '1 goudstuk in 10 zilverstukken')

    # B-1: inside a polite frame the full infinitive comes last; every wrong form is refused, nothing changes.
    w = counts(2, 0, 0)
    for line, key in [('Kunt u wisselen 1 goudstuk in zilverstukken?', 'frame_order'),
                      ('Kunt u 1 goudstuk wisselen in zilverstukken graag?', 'frame_order'),
                      ('Kunt u 1 goudstuk wisselen zilverstukken?', 'frame_order'),
                      ('Ik wil 1 goudstuk omwisselen in zilverstukken hier nu.', 'frame_order'),
                      ('Kunt u 1 goudstuk in zilverstukken wissel?', 'frame_infinitive'),
                      ('Kunt u wissel 1 goudstuk in zilverstukken?', 'frame_infinitive'),
                      ('Ik wil 1 goudstuk in zilverstukken wissel', 'frame_infinitive'),
                      ('Ik wil willen 1 goudstuk in zilverstukken wisselen', 'usage')]:
        out = check(w, line, w)
        assert T(key) in out, (line, out)
        assert T('reaction') not in out
    # omwissel is not a command (and "wissel" alone as a verb in a frame is not the infinitive)
    assert 'omwissel' not in bank._commands()
    assert not bank.is_request(bank.tokens_of('omwissel 1 goudstuk in zilverstukken'))
    assert bank.parse('wissel 1 goudstuk om in zilverstukken') == ('ok', 1, 'goud', 'zilver')
    assert bank.parse('Kan ik bij u 1 goudstuk in zilverstukken wisselen') == ('ok', 1, 'goud', 'zilver')
    assert bank.parse('wisselen 1 goudstuk om in zilverstukken') == ('usage',)   # "om" only with the verb wissel

    # B-7: a coin alias gets its own line with the right noun, not unknown_coin.
    out = check(w, 'wissel 1 draak in zilverstukken', w)
    assert T('coin_alias', alias='draak') in out and T('unknown_coin') not in out
    out = check(w, 'wissel 2 draken in zilverstukken', w)
    assert T('coin_alias', alias='draken') in out
    out = check(w, 'wissel 1 goudstuk in draken', w)
    assert T('coin_alias', alias='draken') in out

    # B-8: the reaction follows the echo and comes before the purse line.
    out = check(counts(1, 0, 0), 'wissel 1 goudstuk in zilverstukken', counts(0, 10, 0))
    echo = T('echo', given=bank.money(1, 'goud'), got=bank.money(10, 'zilver'))
    after = T('purse_after', purse=bank.money_format.purse_of(counts(0, 10, 0)))
    assert out.index(echo) < out.index(T('reaction')) < out.index(after), out

    # Refusals, each with its reason, and nothing changes.
    wallet = counts(1, 3, 25)
    for command, reason in [
        ('wissel 25 koperstukken in zilverstukken', T('not_whole', noun='zilverstukken', lower=bank.money(20, 'koper'), upper=bank.money(30, 'koper'))),
        ('wissel 5 koperstukken in zilverstukken', T('not_whole_small', noun='zilverstukken', upper=bank.money(10, 'koper'))),
        ('wissel 150 koperstukken in goudstukken', T('not_whole', noun='goudstukken', lower=bank.money(100, 'koper'), upper=bank.money(200, 'koper'))),
        ('wissel 15 zilverstukken in goudstukken', T('not_whole', noun='goudstukken', lower=bank.money(10, 'zilver'), upper=bank.money(20, 'zilver'))),
        ('wissel 4 zilverstukken in koperstukken', T('not_enough', have=bank.money(3, 'zilver'))),
        ('wissel 2 goudstukken in zilverstukken', T('not_enough', have=bank.money(1, 'goud'))),
        ('wissel 30 koperstukken in zilverstukken', T('not_enough', have=bank.money(25, 'koper'))),
        ('wissel 1 goudstuk in goudstukken', T('same_coin')),
        ('wissel 3 zilverstukken in zilverstukken', T('same_coin')),
        ('wissel 5 euro in zilverstukken', T('unknown_coin')),
        ('wissel 5 zilverstukken in euro', T('unknown_coin')),
        ('wissel 0 zilverstukken in koperstukken', T('zero')),
        ('wissel zilverstukken in koperstukken', T('usage')),
        ('wissel 2 zilverstukken', T('usage')),
        ('wissel', T('usage')),
        ('wissel 2 zilverstukken in', T('usage')),
        ('wissel in koperstukken', T('usage')),
        ('wissel veel zilverstukken in koperstukken', T('usage')),
        ('wissel 2 zilverstukken in 20 koperstukken', T('usage')),
        ('wissel 2 zilverstuk in koperstukken', bank.money_format.wrong_noun_number(2, 'zilverstukken')),
        ('wissel 1 zilverstukken in koperstukken', bank.money_format.wrong_noun_number(1, 'zilverstuk')),
        ('wissel 1 goudstuk in zilverstuk', T('target_plural', noun='zilverstukken')),
        ('wissel 1 goudstuk in koperstuk', T('target_plural', noun='koperstukken')),
    ]:
        out = check(wallet, command, wallet)
        assert reason in out, (command, reason, out)
    out = check(counts(0, 3, 0), 'wissel 1 goudstuk in zilverstukken', counts(0, 3, 0))
    assert T('none_of_coin', noun='goudstukken') in out
    out = check(counts(), 'wissel 1 koperstuk in zilverstukken', counts())   # an empty purse: not whole comes first
    assert T('not_whole_small', noun='zilverstukken', upper=bank.money(10, 'koper')) in out

    # Outside a bank: a pointer for the command and the frames, no exchange, no "unknown command".
    for line in ['wissel 1 goudstuk in zilverstukken', 'wissel', 'Kunt u 1 goudstuk in zilverstukken wisselen?',
                 'wisselen', 'omwisselen 1 goudstuk voor zilverstukken', 'wissel 5 ks in zs', 'wissel goudstukken']:
        game = new_game('o', counts(2, 0, 0), room=MARKET)
        out = run(game, line)
        assert out.strip() == T('outside'), (line, out)
        assert game.s['foundation']['purse'] == counts(2, 0, 0)

    # Lines that are not exchange requests are not taken (the ordinary command path stays).
    assert not bank.handle(new_game('n', counts(1), room=BANK), 'geld')
    assert not bank.handle(new_game('n', counts(1), room=BANK), 'ik wil een brood')
    assert not bank.handle(new_game('n', counts(1), room=MARKET), 'kunt u mij helpen')
    assert not bank.handle(new_game('n', counts(1), room=BANK), '')
    # CR1-1: outside a bank, a line that names no coin and is not the bare command is not taken.
    for line in ['ik wil van beroep wisselen', 'kan ik van specialisatie wisselen?', 'wissel van beroep', 'wissel kleren',
                 'Ik wil graag wisselen']:
        game = new_game('x', counts(2, 0, 0), room=MARKET)
        assert not bank.handle(game, line), line
        assert not bank.handle(game, line, probe=True), line
    # CR1-4: a probe prints nothing (and still says "ours").
    game = new_game('p', counts(2, 0, 0), room=MARKET)
    out = StringIO()
    with redirect_stdout(out):
        assert bank.handle(game, 'wissel 1 goudstuk in zilverstukken', probe=True)
        assert game.dispatch('wissel 1 goudstuk in zilverstukken', probe=True)
        assert not game.dispatch('wissel van beroep', probe=True)
    assert out.getvalue() == '', out.getvalue()
    # CR1-2: through Game.run the "not taken" lines reach the ordinary path, not the pointer.
    for line in ['wissel van beroep', 'wissel kleren', 'ik wil van beroep wisselen']:
        game = new_game('r', counts(2, 0, 0), room=MARKET)
        out = StringIO()
        with redirect_stdout(out):
            game.run(line)
        assert T('outside') not in out.getvalue(), (line, out.getvalue())

    # Save and reload: the exchange is on disk.
    game = new_game('s', counts(1, 0, 7))
    run(game, 'wissel 1 goudstuk in zilverstukken')
    assert terminal.Game('s').s['foundation']['purse'] == counts(0, 10, 7)

    # Value is unchanged by any exchange, and every accepted exchange comes out in whole coins (seeded sweep).
    rng = Random(2026)
    for _ in range(400):
        wallet = counts(rng.randint(0, 4), rng.randint(0, 30), rng.randint(0, 300))
        f = {'purse': dict(wallet)}
        source, target = rng.sample(purse.KINDS, 2)
        n = rng.randint(0, 320)
        before = purse.value_of(f['purse'])
        result = bank.exchange(f, n, source, target)
        assert purse.value_of(f['purse']) == before
        if result[0] == 'ok':
            assert n * purse.rate(source) == result[2] * purse.rate(target) and n <= wallet[source]
            assert f['purse'][source] == wallet[source] - n and f['purse'][target] == wallet[target] + result[2]
        else:
            assert f['purse'] == wallet, result

    # No crash on any input, in a bank and outside, whatever the characters.
    pool = ['wissel', 'wisselen', 'omwisselen', 'kunt', 'u', 'kan', 'ik', 'wil', 'zou', 'graag', 'willen', 'in', 'voor', 'tegen',
            '1', '0', '-3', '1.000', '99999999999', '10,5', 'een', 'honderd', 'duizend', 'twee', 'goudstuk', 'goudstukken',
            'zilverstuk', 'zilverstukken', 'koperstuk', 'koperstukken', 'euro', '?', '.', ',', 'ë', 'ij', '', '“', '\x00', '€']
    for room in (BANK, MARKET):
        game = new_game('f', counts(3, 20, 200), room=room)
        before = purse.value_of(game.s['foundation']['purse'])
        for _ in range(250):
            line = ' '.join(rng.choice(pool) for _ in range(rng.randint(1, 9)))
            tokens = bank.tokens_of(line)
            out = StringIO()
            with redirect_stdout(out):
                taken = bank.handle(game, line)
            assert taken == (bank.is_request(tokens) and (room == BANK or bank.names_coin_or_is_bare(tokens)))
            assert purse.value_of(game.s['foundation']['purse']) == before
    for odd in ['wissel ' + 'x' * 5000, 'wissel ' + '9' * 400 + ' goudstukken in zilverstukken', '   ', 'wissel\t1\tgoudstuk\nin zilverstukken']:
        game = new_game('f2', counts(1), room=BANK)
        with redirect_stdout(StringIO()):
            bank.handle(game, odd)

# The refusals pass the plural noun: "hele zilverstukken" / "hele goudstukken", never the singular
assert 'hele zilverstukken.' in bank.refusal_text(('not_whole', 3, 4), 'koper', 'zilver')
assert 'hele goudstukken.' in bank.refusal_text(('not_whole', 3, 4), 'zilver', 'goud')
assert 'hele goudstukken.' in bank.refusal_text(('not_whole', 0, 10), 'zilver', 'goud')
assert 'hele zilverstuk ' not in bank.refusal_text(('not_whole', 3, 4), 'koper', 'zilver')
with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'), \
        patch.dict(terminal.ROOMS, {BANK: fixture}):
    game = new_game('plural', counts(5, 5, 50), room=BANK)
    assert 'hele zilverstukken' in run(game, 'wissel 3 koperstukken in zilverstukken')
    assert 'hele goudstukken' in run(game, 'wissel 3 zilverstukken in goudstukken')
    assert 'in zilverstukken.' in run(game, 'wissel 10 koperstukken in zilverstuk')

# Symbols (ks/zs/gs) are accepted on both sides; they carry no number, the target side counts as plural
from taalreiziger.engine import money as _money
_ks, _zs, _gs = (_money.symbol(c) for c in ('koper', 'zilver', 'goud'))
assert bank.parse(f'wissel 1 {_gs} in zilverstukken') == ('ok', 1, 'goud', 'zilver')
assert bank.parse(f'wissel 10 {_ks} in {_zs}') == ('ok', 10, 'koper', 'zilver')
assert bank.parse(f'wissel 2 {_zs} in {_gs}') == ('ok', 2, 'zilver', 'goud')
assert bank.parse(f'wissel 1 {_zs} in koperstukken') == ('ok', 1, 'zilver', 'koper')
assert bank.parse(f'wissel 10 koperstukken in {_zs}') == ('ok', 10, 'koper', 'zilver')
assert bank.parse(f'wissel 10 {_ks} in {_ks}') == ('same_coin',)
assert bank.parse(f'wissel 0 {_ks} in {_zs}') == ('zero',)
assert bank.parse(f'wissel 1 {_ks} in zilverstuk') == ('target_plural', 'zilverstukken')
assert bank.parse('wissel 3 koperstuk in zilverstukken')[0] == 'noun_number'   # a word still has its number rule
assert bank.parse(f'wissel 10 {_ks} in xx')[0] == 'unknown_coin'
assert bank.names_coin_or_is_bare(bank.tokens_of(f'wissel 10 {_ks} in {_zs}'))
with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'), \
        patch.dict(terminal.ROOMS, {BANK: fixture}):
    game = new_game('symbols', counts(1, 5, 20), room=BANK)
    before = purse.value_of(game.s['foundation']['purse'])
    run(game, f'wissel 1 {_gs} in zilverstukken')
    run(game, f'wissel 10 {_ks} in {_zs}')
    assert purse.value_of(game.s['foundation']['purse']) == before
    assert game.s['foundation']['purse']['goud'] == 0 and game.s['foundation']['purse']['koper'] == 10

print('test_bank: ok')
