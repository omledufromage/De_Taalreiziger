"""PT1 fix pass (playtest 2026-12-03, echo phase 2): no silent commands around eating, filling, clothing and trade.

Checks state and that every command prints something; the wording of the PENDING refusals is the writer's.
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.engine import echo, foundation, purse

TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups').start()
echo.seed(4)
CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


def new_game(slot, room, coins=500, hunger=0, thirst=0, **goods):
    save = terminal.fresh()
    save['room'] = room
    save['foundation']['purse'] = purse.from_legacy(coins)
    save['foundation']['goods'].update(goods)
    save['wilderness'].update(hunger=hunger, thirst=thirst)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def goods(game, key):
    return game.s['foundation']['goods'].get(key, 0)


HARBOR = 'fd_bg_r04'
MARKET = 'fd_df_market'
FEATURE = next(room['id'] for room in terminal.ROOMS.values() if room.get('feature') == 'appelboom')

# --- PT1-1: `eet appel` eats the bought apple everywhere; bare `eet`, `vul` never silent ------------------------------------
game = new_game('eat', MARKET, hunger=60, appel=3)
text = say(game, 'eet appel')
check(text.strip() and goods(game, 'appel') == 2 and game.s['wilderness']['hunger'] == 35, text)
text = say(game, 'eet een appel')
check(text.strip() and goods(game, 'appel') == 1, text)
check(say(game, 'eet').strip() and goods(game, 'appel') == 1)                 # bare eet: the usage line, nothing eaten
check(say(game, 'vul fles').strip() and say(game, 'vul').strip())               # no water here: a refusal, not silence
check(game.s['wilderness']['water'] == 0)
game = new_game('eat0', MARKET, hunger=60)
check(say(game, 'eet appel').strip() and game.s['wilderness']['hunger'] == 60)   # no apple at all: a refusal
# a room with wild apples: the plucked apple goes first, then the bought one
game = new_game('eat-wild', FEATURE, hunger=90, appel=1)
say(game, 'pluk appel')
check(game.s['wilderness']['apples'] == 1)
check(say(game, 'eet appel').strip() and game.s['wilderness']['apples'] == 0 and goods(game, 'appel') == 1)
check(say(game, 'eet appel').strip() and goods(game, 'appel') == 0)
check(say(game, 'eet appel').strip() and game.s['wilderness']['hunger'] == 40)

# --- PT1-6: no eating or drinking at 0% -------------------------------------------------------------------------------------------
game = new_game('full', MARKET, hunger=0, thirst=0, brood=2, appel=1)
game.s['wilderness']['water'] = 2
for command in ('eet brood', 'eet het brood', 'eet gekochte appel', 'eet appel', 'drink water'):
    check(say(game, command).strip(), command)
check(goods(game, 'brood') == 2 and goods(game, 'appel') == 1 and game.s['wilderness']['water'] == 2)
game.s['wilderness'].update(hunger=50, thirst=50)
say(game, 'eet brood'); say(game, 'drink water')
check(goods(game, 'brood') == 1 and game.s['wilderness']['water'] == 1 and game.s['wilderness']['hunger'] < 50
      and game.s['wilderness']['thirst'] < 50)

# --- PT1-3: an ambiguous head noun asks; a singular head noun with a count is understood or asks -----------------------------
game = new_game('which', HARBOR, coins=500)
before = (purse.purse_value(game.s['foundation']), dict(game.s['foundation']['goods']))
for command in ('koop 2 doeken', 'koop 2 doek', 'koop drie doeken'):
    text = say(game, command)
    check('katoenen doek' in text and 'zeildoek' in text, command, text)
    check((purse.purse_value(game.s['foundation']), dict(game.s['foundation']['goods'])) == before, command)
say(game, 'koop 2 reismantel')                    # one match: the singular head noun is accepted with a count
check(goods(game, 'reismantel') == 2)
say(game, 'koop 2 zeildoeken')
check(goods(game, 'zeildoek') == 2)
check(say(game, 'koop doek').strip())           # without a count: unchanged, still an answer
# an article after a count is accepted, as `koop de brood` already is (the game does not grade grammar here)
say(game, 'koop 2 de brood')
check(goods(game, 'brood') == 2)

# --- PT1-4: clothing usage, refusal; `verkoop <aantal>` sells the count since E1 (phase 2b) --------------------------------------------------------------------
game = new_game('wear', MARKET, brood=10)
for command in ('draag', 'trek aan', 'zet op', 'doe aan', 'trek uit', 'draag zwaard', 'draag het zwaard'):
    check(say(game, command).strip(), command)
    check('Onbekend commando' not in say(game, command), command)
text = say(game, 'verkoop 5 brood')
check(text.strip() and 'bezit' not in text and goods(game, 'brood') == 5, text)
say(game, 'verkoop brood')
check(goods(game, 'brood') == 4)
say(game, 'verkoop een brood')
check(goods(game, 'brood') == 3)

# --- TODO 45: `een` before countable food and drink gives the same result as the bare form ---------------------------------
def snapshot(game):
    return (dict(game.s['wilderness']), dict(game.s['foundation']['goods']))


for bare, variants, goods_kw in (
        ('eet brood', ('eet een brood', 'eet het brood'), {'brood': 3}),
        ('eet appel', ('eet een appel',), {'appel': 3}),
        ('drink water', ('drink wat water', 'drink een slok water'), {})):
    for variant in variants:
        pair = []
        for command in (bare, variant):
            game = new_game('een', MARKET, hunger=60, thirst=60, **goods_kw)
            game.s['wilderness']['water'] = 3
            echo.seed(11)
            text = say(game, command)
            pair.append((text, snapshot(game)))
        check(pair[0][0].strip() and pair[0] == pair[1], bare, variant, pair)
        # refusals are identical too: nothing to eat or drink
        refusal = []
        for command in (bare, variant):
            game = new_game('een0', MARKET, hunger=60, thirst=60)
            game.s['wilderness']['water'] = 0
            refusal.append(say(game, command))
        check(refusal[0].strip() and refusal[0] == refusal[1], bare, variant, refusal)

print(f'test_pt1_fixes: {CHECKS} checks passed')
