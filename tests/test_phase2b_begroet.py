"""Narrated echo, phase 2b brief E2: known NPCs greet on the first plain `praat` of a visit (docs/design/02-narrated-echo.md
[R31] [R32] [R33], 10.2 E2). The tests check which texts were printed (from the pools) and the session state, not the wording."""
from contextlib import redirect_stdout
import copy
import json
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.engine import echo, purse
from taalreiziger.quests import quest_system


CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
patch.multiple(terminal, SAVES=Path(TEMP.name), BACKUPS=Path(TEMP.name) / 'backups').start()
echo.seed(11)

GUILD = 'fd_nw_guild'          # Fien, formeel, contract:caravan
STOP = 'fd_wd_stop'            # Ilse, druk, contract:caravan
ELSEWHERE = 'fd_wd_museum'


def new_game(slot, room=GUILD, done=True, **settings):
    save = terminal.fresh()
    save['room'] = room
    save['magicSettings'].update(settings)
    save['foundation']['purse'] = purse.from_legacy(20)
    if done:
        save['foundation']['quest_state'] = 'complete'
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def greetings(game, record=None):
    """Every text the `.bekend` pool of the room's resident can print (and the NPC's own begroet)."""
    record = record or game.room
    person = echo.Person(record)
    pools = echo.reaction_pool('begroet', person, True)
    return {echo.fill(template, None, person, {}) for _, templates in pools for template in templates} - {None}


def greeted(game, text, record=None):
    return any(line in text for line in greetings(game, record))


def leave_and_return(game, room=GUILD):
    game.s['room'] = ELSEWHERE
    say(game, 'woorden')
    game.s['room'] = room


# --- the pools and the event -----------------------------------------------------------------------------------------
check('begroet' in echo.EVENTS and echo.KNOWN_ONLY_EVENTS == {'begroet'})
person = echo.Person({'npc': 'Bibliothecaris Fien', 'npc_manner': 'formeel', 'npc_register': 'u'})
check(echo.reaction_pool('begroet', person, False) == [])                               # a stranger: no pool at all
pools = echo.reaction_pool('begroet', person, True)
check(pools and all(key.endswith('.bekend') for key, _ in pools), pools)               # never a plain pool
check(all(len(templates) >= 3 for _, templates in pools))

# --- a known NPC greets once per visit -------------------------------------------------------------------------------
game = new_game('begroet-1')
before = json.dumps(game.s, sort_keys=True)
text = say(game, 'praat fien')
check(greeted(game, text), text)
check(text.index(next(line for line in greetings(game) if line in text)) < text.index(game.room['dialogue'][:20]), text)   # before the dialogue
check(game.room['dialogue'][:20] in text)
text = say(game, 'praat fien')
check(not greeted(game, text) and game.room['dialogue'][:20] in text, text)            # the second praat: no greeting
leave_and_return(game)
check(greeted(game, say(game, 'praat met fien')))                                       # a new visit greets again
check(not greeted(game, say(game, 'praat met fien')))

# `spreek`, `spreek met`, bare `praat` with one person
for command in ('spreek fien', 'spreek met fien', 'praat', 'praat met fien'):
    game = new_game('begroet-forms')
    check(greeted(game, say(game, command)), command)

# the visit state is session state only: the saved game has no new key, the envelope is unchanged
game = new_game('begroet-save')
keys = set(game.s)
say(game, 'praat fien')
game.save()
saved = json.dumps(game.s)
check(set(game.s) == keys and 'visit_' not in saved and 'talked' not in saved, set(game.s) ^ keys)
check(json.loads(Path(TEMP.name, 'begroet-save.json').read_text(encoding='utf-8')).get('version') == 6)
# a reload starts a new visit
game = terminal.Game('begroet-save')
check(greeted(game, say(game, 'praat fien')))

# --- who greets ------------------------------------------------------------------------------------------------------
game = new_game('begroet-stranger', done=False)
text = say(game, 'praat fien')
check(not greeted(game, text) and game.room['dialogue'][:20] in text, text)            # a stranger: the dialogue only
leave_and_return(game)
check(not greeted(game, say(game, 'praat fien')))

# the hand-in that makes the NPC known: no greeting in this visit, one at the next
game = new_game('begroet-handin', done=False)
state = game.s['foundation']
state['quest_state'] = 'delivery'
state['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
say(game, 'geef pakket aan fien')
check(state['quest_state'] == 'complete')
check(not greeted(game, say(game, 'praat fien')))
leave_and_return(game)
check(greeted(game, say(game, 'praat fien')))

# other NPCs and manners: Ilse (druk)
game = new_game('begroet-ilse', room=STOP)
check(greeted(game, say(game, 'praat ilse')))

# --- modes ---------------------------------------------------------------------------------------------------------------
for mode in ('kort', 'uit'):
    game = new_game('begroet-' + mode, echo=mode)
    text = say(game, 'praat fien')
    check(not greeted(game, text) and game.room['dialogue'][:20] in text, mode, text)
    check(game.room['npc'] in game.echo_state['talked'])         # still marked: the second praat in volledig does not greet
    game.s['magicSettings']['echo'] = 'volledig'
    check(not greeted(game, say(game, 'praat fien')))

# --- the guild greeting is the more specific recognition ---------------------------------------------------------------
game = new_game('begroet-guild')
guild = {'badge': 'x', 'greeting': 'Welkom, gildelid.'}
with patch.object(terminal.guilds, 'recognized', lambda g: guild):
    text = say(game, 'praat fien')
check(not greeted(game, text) and 'Welkom, gildelid.' in text, text)
check(not greeted(game, say(game, 'praat fien')))               # marked talked: no late greeting either

# --- a module answers `praat` before the generic branch -----------------------------------------------------------------
game = new_game('begroet-module')
with patch.object(terminal.language_practice, 'run', lambda g, s: print('SCENE') or True):
    text = say(game, 'praat fien')
check(text.strip() == 'SCENE' and not greeted(game, text), text)

# CR1-4: a module that answers `praat <persoon>` is contact: a later plain `praat` does not greet mid-conversation
for first in ('praat fien', 'praat met fien', 'spreek fien'):
    game = new_game('begroet-module2')
    with patch.object(terminal.language_practice, 'run', lambda g, s: print('SCENE') or True):
        text = say(game, first)
    check(text.strip() == 'SCENE' and game.room['npc'] in game.echo_state['talked'], first, text)
    check(not greeted(game, say(game, 'praat fien')), first)
    leave_and_return(game)
    check(greeted(game, say(game, 'praat fien')), first)          # the next visit greets again
game = new_game('begroet-module3')
with patch.object(terminal.language_practice, 'run', lambda g, s: print('SCENE') or True):
    check(say(game, 'praat').strip() == 'SCENE')                  # a bare `praat` answered by a module
check(not greeted(game, say(game, 'praat')))

# --- a topic conversation counts as contact ----------------------------------------------------------------------------
for command in ('praat fien over de brieven', 'praat met fien over de brieven', 'vraag fien naar de brieven', 'spreek fien over de brieven'):
    game = new_game('begroet-topic')
    text = say(game, command)
    check(not greeted(game, text), command, text)                 # decision F: no greeting over a topic question
    check(game.room['npc'] in game.echo_state['talked'], command)
    check(not greeted(game, say(game, 'praat fien')), command)    # nor afterwards, in the same visit
    leave_and_return(game)
    check(greeted(game, say(game, 'praat fien')), command)        # but at the next visit
# `vraag fien` without a topic is no conversation
game = new_game('begroet-vraag')
say(game, 'vraag fien')
check(greeted(game, say(game, 'praat fien')))

# --- visit state -------------------------------------------------------------------------------------------------------
game = new_game('begroet-visit')
say(game, 'woorden')
state = echo._state(game)
check(state['visit_room'] == GUILD and state['visit_known'] == {game.room['npc']} and state['talked'] == set(), state)
game.s['room'] = ELSEWHERE
say(game, 'woorden')
check(state['visit_room'] == ELSEWHERE and state['talked'] == set())
# `known` is evaluated on a room change only
calls = []
real_known = echo.known
game = new_game('begroet-cost')
with patch.object(echo, 'known', lambda g, r: calls.append(1) or real_known(g, r)):
    say(game, 'woorden'); say(game, 'woorden'); say(game, 'woorden')
check(len(calls) <= 1, calls)
# a game without `people` (a stub) has an empty visit and does not crash
class Stub:
    s = {'room': 'x'}
stub = Stub()
echo.begin_command(stub)
check(echo._state(stub)['visit_known'] == set())
check(echo.greet(stub, {'npc': 'Niemand'}) is False)

print(f'test_phase2b_begroet: {CHECKS} checks passed')
