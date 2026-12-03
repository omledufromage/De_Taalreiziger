"""Narrated echo (docs/design/02-narrated-echo.md): field resolution, variant choice, no-repeat, repeat-guard,
the `vertelling` setting and its save, the hooks in the pilot commands, refusals, NO_COLOR, the capitalising
helper, the validator rules and the sample tool.

The Dutch used here is a test fixture (`tests/fixtures/echo_sample.json`), not game content: the real
`resources/content/engine/echo.json` is the writer's. Every game test below runs with the fixture; the section
"no content" runs without it.
"""
from contextlib import redirect_stdout
import copy
from io import StringIO
import json
import os
from pathlib import Path
import random
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.paths import PACKAGE_DIR, CONTENT_DIR, DATA_DIR, PROJECT_ROOT
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)
DATA_REL = DATA_DIR.relative_to(PROJECT_ROOT)

from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.content_loader import read_content
from taalreiziger.engine import echo, foundation
from taalreiziger.engine import money as money_format
from taalreiziger.quests import museum_visit
from tools import echo_samples
from tools.validate_content import validate_echo

FIXTURE = read_content(ROOT / 'tests/fixtures/echo_sample.json')
CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


def fixture(**changes):
    data = copy.deepcopy(FIXTURE)
    data.update(changes)
    return data


def item(nl, **fields):
    return {'id': 'x', 'nl': nl, **fields}


FOLDER = item('de folder', number='sg', countable=True, pronoun='hem')
MES = item('het mes', number='sg', countable=True, pronoun='het')
LAARZEN = item('de leren laarzen', number='pl', countable=True, pronoun='ze', indef='een paar leren laarzen',
               indef_number='sg')
VEST = item('het groene handelaarsvest', number='sg', countable=True, pronoun='het', indef='een groen handelaarsvest')
WATER = item('het drinkwater', number='sg', countable=False, pronoun='het', indef='een portie drinkwater')
SPELD = item('de Speld van Twee Vakken', number='sg', pronoun='ze', proper=True)
BARE = item('de sleutel')
FIEN = {'npc': 'Bibliothecaris Fien', 'npc_short_name': 'Fien', 'npc_pronoun': 'zij', 'npc_manner': 'formeel'}
BAS = {'npc': 'Handelaar Bas', 'npc_short_name': 'Bas', 'npc_pronoun': 'hij', 'npc_register': 'je'}
LINDE = {'npc': 'Koopvrouw Linde', 'npc_pronoun': 'zij', 'npc_register': 'u'}
JORIS = {'npc': 'Stalmeester Joris'}
LIESBETH = {'npc': 'Liesbeth'}

echo.use_content(fixture())


def filled(template, record=None, person=None, **extra):
    return echo.fill(template, record, person, extra)


# --- the capitalising helper and the name key ---------------------------------------------------------------
check(echo.capitalize_first('de Speld van Twee Vakken') == 'De Speld van Twee Vakken')
check(echo.capitalize_first('de leren laarzen') == 'De leren laarzen')
check(echo.capitalize_first('De folder') == 'De folder')
check(echo.capitalize_first('') == '' and echo.capitalize_first('3 bundels') == '3 bundels')
check(echo.capitalize_first('ijs') == 'IJs' and echo.capitalize_first('de ijsbeer') == 'De ijsbeer')
check(echo.capitalize_first('“de folder') == '“De folder')
check(echo.capitalize_first('élan') == 'Élan')
only_first = 'de speld van Twee Vakken, en nog een Woord'
check(echo.capitalize_first(only_first)[1:] == only_first[1:])
check(echo.name_key('De Gewaxte  verzendkoker') == echo.name_key('gewaxte verzendkoker')
      == echo.name_key('de gewaxte verzendkoker') == 'gewaxte verzendkoker')

# --- field resolution: de-singular, het-singular, plural, mass noun, proper name, missing data ------------------
check(filled('{Item} / {item} / {item_bare} / {item_een} / {item_deze} / {it} / {It}', FOLDER)
      == 'De folder / de folder / folder / een folder / deze folder / hem / Hij')
check(filled('{item_een} {item_deze} {it} {It} {it_subj}', MES) == 'een mes dit mes het Het het')
check(filled('{item_een} / {item_deze} / {it} / {It}', item('de laars', number='sg', countable=True, pronoun='ze'))
      == 'een laars / deze laars / ze / Ze')
check(filled('{item} {item_deze} {it}', item('de leren laarzen', number='pl', countable=True, pronoun='ze'))
      == 'de leren laarzen deze leren laarzen ze')
check(filled('{item_een}', item('de leren laarzen', number='pl', countable=True, pronoun='ze')) == 'leren laarzen')
check(filled('{item} {item_een}', WATER) == 'het drinkwater een portie drinkwater')
check(filled('{item_een}', item('het water', number='sg', countable=False)) is None)    # mass noun without indef
check(filled('{item_een}', VEST) == 'een groen handelaarsvest')
check(filled('{item_deze}', VEST) == 'dit groene handelaarsvest')
check(filled('{item}', SPELD) == 'de Speld van Twee Vakken' and filled('{Item}', SPELD) == 'De Speld van Twee Vakken')
check(filled('{it}', SPELD) == 'ze')
for field in ('item_bare', 'item_een', 'item_deze'):                      # [R3] unknown for a proper name
    check(filled('{%s}' % field, SPELD) is None, field)
# a capitalised name that is not proper is unusable: never `De Speld` in the middle of a sentence
check(filled('{item}', item('De opvangkaart')) is None and filled('{Item}', item('De opvangkaart')) is None)
check(filled('{item}', item('Gewaxte verzendkoker')) is None)
check(filled('{item}', item('De Speld van Twee Vakken', proper=True)) is None)
check(filled('{item}', item('Prisma', proper=True)) == 'Prisma' and filled('{Item}', item('Prisma', proper=True)) == 'Prisma')
# missing data: nothing is guessed
for field in ('item_bare', 'item', 'Item'):
    check(filled('{%s}' % field, BARE) is not None, field)
for field in ('item_een', 'item_deze', 'it', 'It'):
    check(filled('{%s}' % field, BARE) is None, field)
check(filled('{n:ligt|liggen}', BARE) is None)
check(filled('{item}', None) is None and filled('{item}', {}) is None)
check(filled('{item_een}', item('de folder', number='sg')) is None)                       # countable unknown
check(filled('{item_een}', item('de folder', countable=True)) is None)                    # number unknown
check(filled('{item_een}', item('het droge takje', number='sg', countable=True)) is None)  # [R6] runtime guard
check(filled('{item_een}', item('het droge takje', number='sg', countable=True, indef='een droog takje'))
      == 'een droog takje')
check(filled('{it}', item('de dinges', number='sg')) is None)                              # de-noun: no default pronoun
check(filled('{it}', item('de folder', number='sg', pronoun='het')) is None)               # inconsistent data
check(filled('{it}', item('het mes', number='sg', pronoun='hem')) is None)
check(filled('{it}', item('de laarzen', number='pl', pronoun='hem')) is None)
check(filled('{it}', item('het mes')) == 'het')                                           # het-name: always `het`
# number and pronoun from the lexicon (pluralOf, pronoun)
check(filled('{n:ligt|liggen}', item('de laarzen')) == 'liggen' and filled('{it}', item('de laarzen')) == 'ze')
check(filled('{it}', item('de brief')) == 'hem')                                           # lexicon `pronoun`
check(filled('{n:ligt|liggen}', item('de brief')) is None)                                 # `de brief`: number still unknown

# --- agreement ([R2]) ------------------------------------------------------------------------------------------------
check(filled('Er {n:ligt|liggen} {item_een}.', LAARZEN) == 'Er ligt een paar leren laarzen.')
check(filled('{Item} {n:ligt|liggen} in je rugzak.', LAARZEN) == 'De leren laarzen liggen in je rugzak.')
check(filled('Je koopt {item_een} en trekt {it} aan.', LAARZEN) == 'Je koopt een paar leren laarzen en trekt ze aan.')
check(filled('{Item} {n:ligt|liggen} hier.', FOLDER) == 'De folder ligt hier.')
check(filled('Er {n:ligt|liggen} {item_een}.', FOLDER) == 'Er ligt een folder.')
check(filled('Er {n:ligt|liggen} {item_een}.', item('de leren laarzen', number='pl', countable=True, indef='een paar'))
      == 'Er liggen een paar.')                                                            # no indef_number: follows `number`
check(filled('{Item} en {item_een} {n:ligt|liggen}', LAARZEN) is None)                       # ambiguous: refused
check(filled('{n:ligt}', FOLDER) is None and filled('{n:a|b|c}', FOLDER) is None and filled('{n}', FOLDER) is None)

# --- {person}, pronouns, register ([R4] [R5]) -------------------------------------------------------------------------
check(filled('{person}|{Person}', None, FIEN) == 'Fien|Fien')                               # short name
check(filled('{person}|{Person}', None, LIESBETH) == 'Liesbeth|Liesbeth')                   # one word
check(filled('{person}|{Person}', None, LINDE) == 'koopvrouw Linde|Koopvrouw Linde')        # known title, lower-cased
check(filled('{person}', None, JORIS) is None)                                              # unknown first word: dropped
check(filled('{Person}', None, JORIS) == 'Stalmeester Joris')                               # the raw name is right at sentence start
check(filled('{Person}', None, None) is None and filled('{person}', None, {'npc': ''}) is None)
check(filled('{P_subj} {p_subj} {p_obj} {p_poss}', None, FIEN) == 'Ze ze haar haar')
check(filled('{P_subj} {p_subj} {p_obj} {p_poss}', None, BAS) == 'Hij hij hem zijn')
check(filled('{p_subj}', None, LIESBETH) is None)                                           # no npc_pronoun
check(filled('{p_subj}', None, {'npc': 'Koen', 'npc_pronoun': 'hen'}) is None)              # not approved
check(filled('{p:Dank je|Dank u}', None, BAS) == 'Dank je' and filled('{p:dank je|dank u}', None, LINDE) == 'dank u')
check(filled('{p:je|u}', None, FIEN) is None)                                               # formeel is a manner, not a register
check(filled('{p:alsjeblieft|alstublieft}', None, LIESBETH) is None)
# titles come from the content: without the list the title name is unknown
echo.use_content(fixture(person_titles=[]))
check(filled('{person}', None, LINDE) is None and filled('{Person}', None, LINDE) == 'Koopvrouw Linde')
echo.use_content({})
check(filled('{person}', None, LINDE) is None)
echo.use_content(fixture())
# quest fields and money
check(filled('Je betaalt {price}.', FOLDER, None, price='8 koperstukken') == 'Je betaalt 8 koperstukken.')
check(filled('Je betaalt {price}.', FOLDER) is None)
check(filled('De groep van {size}.', None, None, size='zes') == 'De groep van zes.')
check(filled('{rubbish}', FOLDER) is None and filled('Een { open', FOLDER) is None)

# --- a game to run the commands -------------------------------------------------------------------------------------------
TEMP = TemporaryDirectory()
SAVES = Path(TEMP.name)
PATCH = patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups')
PATCH.start()


def new_game(slot, **settings):
    save = terminal.fresh()
    save['magicSettings'].update(settings)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        check(game.run(command), command)
    return out.getvalue()


def lines(game, command):
    return say(game, command).strip().splitlines()


def to_market(game):
    say(game, 'oost')
    say(game, 'oost')
    check(game.room['id'] == 'fd_wd_market')


# --- selection: unknown fields drop a variant, the safe variant is always reachable, fallback --------------------------------------
game = new_game('select')
echo.seed(3)
only_unknown = ['{Item} {n:ligt|liggen} hier.', 'Je pakt {item_een}.', 'Je neemt {item_deze} mee.']
check(echo.pick(game, 'k', only_unknown, BARE, None, {}) is None)
check(echo.pick(game, 'k', [*only_unknown, 'Je neemt {item} mee.'], BARE, None, {})[2] == 'Je neemt de sleutel mee.')
for number in range(30):                       # the safe variant stays reachable whatever the seed
    chosen = echo.pick(game, 'k2', [*only_unknown, 'Je neemt {item} mee.'], BARE, None, {})
    check(chosen[2] == 'Je neemt de sleutel mee.')
echo.use_content(fixture(echo={'neem': ['Je pakt {item_een}.', 'Je neemt {item_deze} mee.']}))
with redirect_stdout(StringIO()) as out:
    check(echo.act(game, 'neem', item=BARE) is False)            # even the variants cannot be filled: caller's fallback
check(out.getvalue() == '')
echo.use_content(fixture(echo={'neem': ['Je neemt {item} mee.']}))
with redirect_stdout(StringIO()) as out:
    check(echo.act(game, 'neem', item=item('Gewaxte verzendkoker')) is False)    # no article: fallback, nothing printed
    check(echo.act(game, 'neem', item=None) is False)
    check(echo.act(game, 'neem', item=BARE) is True)
check(out.getvalue() == 'Je neemt de sleutel mee.\n', out.getvalue())
echo.use_content(fixture())

# an item's own variants win; if none can be filled the generic ones are used
echo.use_content(fixture(item={'lantaarn': {'in_rugzak': ['Je dooft {item} en stopt {it} in je rugzak.']}}))
lantern = item('de lantaarn', number='sg', pronoun='ze')
lantern['id'] = 'lantaarn'
check(lines(game, 'wacht') is not None)
with redirect_stdout(StringIO()) as out:
    echo.act(game, 'in_rugzak', item=lantern)
check(out.getvalue() == 'Je dooft de lantaarn en stopt ze in je rugzak.\n', out.getvalue())
lantern_unknown = {'id': 'lantaarn', 'nl': 'de lantaarn'}
with redirect_stdout(StringIO()) as out:
    echo.act(game, 'in_rugzak', item=lantern_unknown)                      # {it} unknown: generic variants
check(out.getvalue().startswith(('Je stopt de lantaarn', 'De lantaarn', 'Voorzichtig leg je de lantaarn')), out.getvalue())
echo.use_content(fixture())

# --- no-repeat window --------------------------------------------------------------------------------------------------------------
game = new_game('repeat')
templates = ['a {item}', 'b {item}', 'c {item}', 'd {item}', 'e {item}']
echo.seed(11)
history = [echo.pick(game, 'window', templates, FOLDER, None, {})[0] for _ in range(60)]
for at in range(2, len(history)):
    check(history[at] not in history[at - 2:at], at, history[at - 2:at + 1])
check(len(set(history)) == 5)                                         # all variants get used
two = ['a {item}', 'b {item}']                                         # fewer than 3 variants: the window is n-1
history = [echo.pick(game, 'two', two, FOLDER, None, {})[0] for _ in range(20)]
check(all(a != b for a, b in zip(history, history[1:])))
one = ['a {item}']
check([echo.pick(game, 'one', one, FOLDER, None, {})[0] for _ in range(3)] == [0, 0, 0])
# when unknown data leaves fewer fillable variants than the window, one is still chosen
three = ['a {item}', 'b {item}', 'c {it}']
history = [echo.pick(game, 'three', three, BARE, None, {})[0] for _ in range(10)]
check(set(history) == {0, 1} and all(a != b for a, b in zip(history, history[1:])), history)
# determinism: the same seed gives the same choices
echo.seed(5)
first = [echo.pick(new_game('seeded'), 'k', templates, FOLDER, None, {})[0] for _ in range(5)]
echo.seed(5)
second = [echo.pick(new_game('seeded'), 'k', templates, FOLDER, None, {})[0] for _ in range(5)]
check(first == second)

# --- reactions: precedence, manner, never the same twice in a row ------------------------------------------------------------------
game = new_game('react')
echo.seed(2)
fixed = {'bedankt': {'formeel': ['{Person} zegt: “Een.”', '{Person} zegt: “Twee.”', '{Person} zegt: “Drie.”'],
                     'vriendelijk': ['{Person} lacht: “Vier.”', '{Person} lacht: “Vijf.”', '{Person} lacht: “Zes.”']}}
echo.use_content(fixture(reaction=fixed))
seen = [echo.react(game, 'bedankt', FOLDER, echo.Person(FIEN), {}) for _ in range(40)]
check(all(text.startswith('Fien zegt') for text in seen))                       # Fien is `formeel`
check(all(a != b for a, b in zip(seen, seen[1:])))                              # never twice in a row
check(len(set(seen)) == 3)
bas_seen = [echo.react(game, 'bedankt', FOLDER, echo.Person(BAS), {}) for _ in range(5)]
check(all(text.startswith('Bas lacht') for text in bas_seen))                   # no npc_manner: vriendelijk
nors = {**BAS, 'npc_manner': 'nors'}
check(echo.react(game, 'bedankt', FOLDER, echo.Person(nors), {}).startswith('Bas lacht'))   # missing pool: vriendelijk
check(echo.react(game, 'weigert', FOLDER, echo.Person(FIEN), {}) is None)       # no pool for the event: no reaction
own = {**FIEN, 'npc_reactions': {'bedankt': ['{Person} sluit het dossier: “Mijn eigen woorden.”']}}
check(echo.react(game, 'bedankt', FOLDER, echo.Person(own), {}) == 'Fien sluit het dossier: “Mijn eigen woorden.”')
check(echo.react(game, 'bedankt', FOLDER, echo.Person(own), {}, quest_variants=['Het quest-antwoord: “Dank.”'])
      == 'Het quest-antwoord: “Dank.”')                                           # quest first, then the NPC, then generic
unfillable = {**FIEN, 'npc_reactions': {'bedankt': ['{Person} zegt: “{p:Dank je|Dank u}.”']}}   # no npc_register: skipped
check(echo.react(game, 'bedankt', FOLDER, echo.Person(unfillable), {}).startswith('Fien zegt: “'))
check('Dank' not in echo.react(game, 'bedankt', FOLDER, echo.Person(unfillable), {}))
known = {'bedankt': {'vriendelijk': ['{Person} lacht: “Een.”', '{Person} lacht: “Twee.”', '{Person} lacht: “Drie.”'],
                     'vriendelijk.bekend': ['{Person} straalt: “Fijn je weer te zien!”', '{Person} straalt: “Twee.”',
                                            '{Person} straalt: “Drie.”']}}
echo.use_content(fixture(reaction=known))
check(echo.react(game, 'bedankt', FOLDER, echo.Person(BAS), {}, known=True).startswith('Bas straalt'))
check(echo.react(game, 'bedankt', FOLDER, echo.Person(BAS), {}).startswith('Bas lacht'))
echo.use_content(fixture())

# --- the setting: `vertelling`, saved and reloaded -----------------------------------------------------------------------------------------
game = new_game('setting')
check(game.s['magicSettings']['echo'] == 'volledig')
check(say(game, 'vertelling') == 'Vertelling: volledig.\n')
check(say(game, 'vertelling kort') == 'Vertelling staat nu op kort.\n')
check(game.s['magicSettings']['echo'] == 'kort')
check(terminal.Game('setting').s['magicSettings']['echo'] == 'kort')                 # saved
check(say(game, 'vertelling uit') == 'Vertelling staat nu op uit.\n')
check(terminal.Game('setting').s['magicSettings']['echo'] == 'uit')
check(say(game, 'vertelling volledig') == 'Vertelling staat nu op volledig.\n')
check(terminal.Game('setting').s['magicSettings']['echo'] == 'volledig')
check(say(game, 'vertelling nu') == 'Typ vertelling volledig, vertelling kort of vertelling uit.\n')
check(game.s['magicSettings']['echo'] == 'volledig')                               # unchanged by a wrong argument
check(say(game, 'Vertelling  KORT') == 'Vertelling staat nu op kort.\n')            # case and spaces are normalised
# an old save without the key loads as `volledig`; a damaged value is reset
old = terminal.fresh()
del old['magicSettings']['nouns']
terminal.persist('old-save', old)
check(terminal.Game('old-save').s['magicSettings']['echo'] == 'volledig')
check(terminal.Game('old-save').s['magicSettings']['nouns'] is True)
old['magicSettings']['echo'] = 'hard'
terminal.persist('damaged', old)
check(terminal.Game('damaged').s['magicSettings']['echo'] == 'volledig')
check((SAVES / 'old-save.json').exists())
raw = json.loads((SAVES / 'old-save.json').read_text(encoding='utf-8'))
check(raw['version'] == 6)                                                  # the envelope stays version 6
check('echo_state' not in json.dumps(game.s) and 'recent' not in json.dumps(game.s))   # the variant memory is not saved

# without echo content the command still sets the mode and prints the bare mode name
echo.use_content({})
game = new_game('no-messages')
check(say(game, 'vertelling kort') == 'vertelling: kort\n' and game.s['magicSettings']['echo'] == 'kort')
# CR2-1: the placeholder names the command and the choices, never a bare word
check(say(game, 'vertelling xx') == 'vertelling: volledig | kort | uit [kort]\n')
check(say(game, 'vertelling') == 'vertelling: kort\n')
echo.use_content(fixture())

# --- the pilot commands through the game ---------------------------------------------------------------------------------------------------------
game = new_game('pilot')
echo.seed(7)
out = say(game, 'neem notitieboekje')
check('Gevonden' not in out and 'notitieboekje' in out and out.strip().endswith('.'), out)
check(len(game.s['inventory']) == 1)
to_market(game)
text = say(game, 'koop rugzak')
check('Gekocht' not in text and 'rugzak' in text and 'Linde' in text and '80 koperstukken' in text, text)
coins = purse.purse_value(game.s['foundation'])
text = say(game, 'koop brood')
bought = text.strip().splitlines()
check(game.s['foundation']['goods']['brood'] == 1 and purse.purse_value(game.s['foundation']) == coins - 8)
check(sum('8 koperstukken' in line for line in bought) == 1, text)         # the price is said once, in the echo or on the status line
check(bought[0].count('.') >= 1 and 'Gekocht' not in text)
text = say(game, 'leg brood in rugzak')
check('brood' in text and 'voorwerp' not in text, text)
check(game.s['foundation']['bag'] == ['brood'])
text = say(game, 'haal brood uit rugzak')
check('brood' in text and 'voorwerp' not in text, text)
coins = purse.purse_value(game.s['foundation'])
text = say(game, 'verkoop brood')
check('Verkocht.' not in text and 'brood' in text and purse.purse_value(game.s['foundation']) == coins + 3, text)
check(sum('3 koperstukken' in line for line in text.strip().splitlines()) == 1, text)

# status line after the echo: with a template that has no {price}, the status line follows on its own line
echo.use_content(fixture(echo={**FIXTURE['echo'], 'koop': ['Je koopt {item}.']}, reaction={}))
game = new_game('status')
to_market(game)
text = say(game, 'koop brood')
check(text.startswith('Je koopt het brood.\n') and text.count('8 koperstukken') == 1 and 'terug' in text.splitlines()[-1] and len(text.splitlines()) == 3, text)   # + the change line (E5)
echo.use_content(fixture(echo={**FIXTURE['echo'], 'koop': ['Je betaalt {price} voor {item}.']}, reaction={}))
text = say(game, 'koop brood')
check(text.startswith('Je betaalt 8 koperstukken voor het brood.\n') and text.count('Je betaalt 8') == 1, text)   # not duplicated; a change line may follow (E5)                # not duplicated
# an echo for `koop` without the status template is not printed: the price would be lost
status_less = fixture(echo={**FIXTURE['echo'], 'koop': ['Je koopt {item}.']}, reaction={})
del status_less['status']['betaald']
echo.use_content(status_less)
check(say(game, 'koop brood').startswith('Gekocht: het brood voor 8 koperstukken'))
echo.use_content(fixture())

# --- repeat guard: the third identical action in a row shows the `kort` form -------------------------------------------------------------------------------
game = new_game('guard')
to_market(game)
say(game, 'koop rugzak')
echo.seed(9)
reactions = []
for number in range(5):
    text = say(game, 'koop brood')
    reactions.append('Linde' in text)
check(reactions == [True, True, False, False, False], reactions)
say(game, 'koop appel')                                      # another item: the streak starts again
check('Linde' in say(game, 'koop appel'))                  # the second appel is only the second in a row
check(game.s['foundation']['goods']['brood'] == 5)
state = echo._state(game)
check(state['streak'] == 2 and state['last_action'][1] == 'appel')
say(game, 'oost')                                            # moving away resets it
say(game, 'west')
echo.seed(9)
check('Linde' in say(game, 'koop brood') or 'Linde' in say(game, 'koop brood'))

# `kort`: echo only; `uit`: the old terse lines
game = new_game('modes')
to_market(game)
echo.seed(4)
say(game, 'koop rugzak')
say(game, 'vertelling kort')
text = say(game, 'koop brood')
check('Linde' not in text and 'Gekocht' not in text and 'koperstukken' in text, text)
say(game, 'vertelling uit')
def with_change(text, first):   # `first`, then at most the change line (spec 03 E5: printed in every mode)
    return text.startswith(first) and all('terug' in line for line in text[len(first):].splitlines())


check(with_change(say(game, 'koop brood'), 'Gekocht: het brood voor 8 koperstukken.\n'))
check(say(game, 'verkoop brood') == 'Verkocht. Je ontvangt 3 koperstukken.\n')
check(say(game, 'leg brood in rugzak') == 'Je stopt het brood in de rugzak.\n')
check(say(game, 'haal brood uit rugzak') == 'Je haalt het brood uit de rugzak.\n')
say(game, 'west')
say(game, 'west')
check(say(game, 'neem notitieboekje').startswith('Gevonden:'))   # `uit`: the old line

# --- refusals print no echo -------------------------------------------------------------------------------------------------------------------------------------
game = new_game('refuse')
echo.use_content(fixture())
text = say(game, 'neem sleutelbos')
check('Je neemt' not in text and 'Je pakt' not in text, text)
text = say(game, 'koop brood')                                   # not in a shop
check('Linde' not in text and 'Je koopt' not in text and 'betaal' not in text.lower(), text)
to_market(game)
game.s['foundation']['purse'] = purse.from_legacy(0)
text = say(game, 'koop brood')                                   # no money
check(game.s['foundation']['goods'].get('brood', 0) == 0 and 'Je koopt' not in text and 'Linde' not in text, text)
game.s['foundation']['purse'] = purse.from_legacy(500)
text = say(game, 'koop zwaard')                                  # not for sale
check('Je koopt' not in text and 'betaal' not in text.lower(), text)
text = say(game, 'verkoop brood')                                # nothing to sell
check('Je verkoopt het brood' not in text and 'Linde' not in text, text)      # the refusal starts `Je verkoopt niets:`; the echo would name the item
text = say(game, 'leg brood in rugzak')                          # no rugzak, no brood
check('stopt' not in text and 'rugzak gaat' not in text and 'Voorzichtig' not in text, text)
text = say(game, 'haal brood uit rugzak')
check('Je haalt' not in text, text)
say(game, 'koop rugzak')
say(game, 'koop brood')
bag = game.s['foundation']['bag']
text = say(game, 'leg zwaard in rugzak')
check(game.s['foundation']['bag'] == bag and 'Linde' not in text, text)
game.s['foundation']['goods']['brood'] = 999                      # full: buying is refused
text = say(game, 'koop brood')
check(game.s['foundation']['goods']['brood'] == 999 and 'Je koopt' not in text and 'Linde' not in text, text)
game.s['foundation']['goods']['brood'] = 0
game.s['foundation']['bag'] = ['appel'] * 12                       # a full rugzak
game.s['foundation']['goods']['brood'] = 1
text = say(game, 'leg brood in rugzak')
check('Voorzichtig' not in text and game.s['foundation']['goods']['brood'] == 1, text)

# --- geef: hand-in, offer + refusal, errors ------------------------------------------------------------------------------------------------------------------------
game = new_game('geef')
state = game.s['foundation']
game.s['room'] = 'fd_nw_guild'
state['quest_state'] = 'delivery'
state['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
coins = purse.purse_value(state)
echo.seed(1)
text = say(game, 'geef pakket aan fien')
check(state['quest_state'] == 'complete' and purse.purse_value(state) > coins)
check('pakket' in text.splitlines()[0] and 'Fien' in text.splitlines()[0], text)    # echo first, with the item named
# then the quest's own reaction (reaction_parcel_handin) and the short outcome line (run_print_84_echo), not the full line
check(text.splitlines()[1] == foundation.CONTENT.text('reaction_parcel_handin').replace('{Person}', 'Fien'), text)
check(text.splitlines()[-1] == foundation.CONTENT.text('run_print_84_echo', reward=foundation.CONTRACT['reward_money']), text)
check('Fien neemt het pakket aan' not in text and len(text.strip().splitlines()) == 3, text)
# with the echo off the full outcome line stays, with the reward as a number
game = new_game('geef-uit')
game.s['magicSettings']['echo'] = 'uit'
state = game.s['foundation']
game.s['room'] = 'fd_nw_guild'
state['quest_state'] = 'delivery'
state['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
text = say(game, 'geef pakket aan fien')
check(text.strip() == foundation.CONTENT.text('run_print_84', reward=foundation.CONTRACT['reward_money']), text)
echo.seed(1)
# a hand-in that fails prints no echo
game = new_game('geef-fail')
state = game.s['foundation']
game.s['room'] = 'fd_nw_guild'
state['quest_state'] = 'delivery'
text = say(game, 'geef pakket aan fien')                           # no journey with the contract parcel
check('Fien' not in text.splitlines()[0] and state['quest_state'] == 'delivery', text)
check('het pakket aan Fien' not in text and 'Fien neemt het pakket van je aan' not in text, text)
# outside a hand-in: offer + polite refusal, the item stays
game = new_game('offer')
to_market(game)
say(game, 'koop brood')
before = copy.deepcopy(game.s['foundation']['goods'])
echo.seed(2)
text = say(game, 'geef brood aan linde')
check(game.s['foundation']['goods'] == before, text)
check('Linde' in text and 'brood' in text and 'je mag het brood zelf houden' not in text, text)
text = say(game, 'geef zwaard aan linde')                           # not carried: the existing error, no echo
check('niet bij je' in text and 'Je biedt' not in text, text)
text = say(game, 'geef brood aan olaf')                             # nobody here by that name: the existing message
check('Je biedt' not in text and game.s['foundation']['goods'] == before, text)
say(game, 'vertelling uit')
text = say(game, 'geef brood aan linde')                            # `uit`: the old refusal line
check('je mag het brood zelf houden' in text and game.s['foundation']['goods'] == before, text)

# --- no content: the game plays exactly as before ----------------------------------------------------------------------------------------------------------------------
for broken in (None, {}, {'echo': 'kapot'}, {'echo': {'neem': 'geen lijst'}}, {'echo': {'neem': [3, None, {'x': 1}]}}):
    echo.use_content({} if broken is None else broken)
    game = new_game('none')
    check(say(game, 'neem notitieboekje').startswith('Gevonden:'), broken)
    to_market(game)
    check(say(game, 'koop brood').startswith('Gekocht: het brood'), broken)
    check(say(game, 'vertelling') == 'vertelling: volledig\n', broken)       # no text: the placeholder, never silent
echo.use_content(None)                                              # the real file, whatever it holds right now
check(isinstance(echo.content(), dict))
with TemporaryDirectory() as folder:                                # a damaged file does not crash
    damaged = Path(folder) / 'echo.json'
    damaged.write_text('{ nee', encoding='utf-8')
    with patch.object(echo, 'CONTENT_FILE', damaged):
        echo.use_content(None)
        check(echo.content() == {})
        check(echo.act(new_game('damaged-file'), 'neem', item=FOLDER) is False)
    echo.use_content(None)
echo.use_content(fixture())

# CR1-1 / PT1-1: the refusal is always told; in `kort` and on a repeated offer as the plain line, no reaction
REFUSED = 'je mag het brood zelf houden'
for label, changes, mode, pre in (
        ('volledig', {}, 'volledig', 0), ('second offer', {}, 'volledig', 1), ('kort', {}, 'kort', 0), ('third offer', {}, 'volledig', 2),
        ('no pool', {'reaction': {}}, 'volledig', 0), ('unfillable', {'reaction': {'weigert': {m: ['{Person} zegt {onzin}.'] * 3 for m in echo.MANNERS}}}, 'volledig', 0)):
    echo.use_content(fixture(**changes))
    game = new_game('offer-' + label.replace(' ', '-'), echo=mode)
    to_market(game)
    say(game, 'koop brood')
    for _ in range(pre):
        say(game, 'geef brood aan linde')
    text = say(game, 'geef brood aan linde')
    check(game.s['foundation']['goods'] == before, label, text)
    check('Linde' in text, label, text)
    if label not in ('volledig', 'second offer'):
        check(REFUSED in text, label, text)                    # no reaction: the plain line follows the offer echo
    else:
        check(REFUSED not in text and len(text.strip().splitlines()) >= 2, label, text)   # volledig: offer + the reaction
echo.use_content(fixture())

# CR1-2: a malformed echo.json never crashes
for label, changes in (('reaction string', {'reaction': {'weigert': 'kapot', 'bedankt': ['x'], 'verkoopt': 3}}),
                       ('reaction list', {'reaction': {'weigert': ['a', 'b', 'c']}}),
                       ('reaction not dict', {'reaction': 'kapot'}),
                       ('messages attribute', {'messages': {'status': '{mode.foo}', 'set': '{mode[0]}', 'usage': '{0}'}}),
                       ('messages not text', {'messages': {'status': 5, 'set': ['x'], 'usage': None}})):
    echo.use_content(fixture(**changes))
    game = new_game('malformed-' + label.replace(' ', '-'))
    to_market(game)
    say(game, 'koop brood')
    say(game, 'geef brood aan linde')
    say(game, 'verkoop brood')
    for command in ('vertelling', 'vertelling kort', 'vertelling xx', 'vertelling volledig'):
        say(game, command)
echo.use_content(fixture())
check(echo.message('status', mode='kort') is not None)
echo.use_content(fixture(messages={'status': '{mode.foo}'}))
check(echo.message('status', mode='kort') is None)
echo.use_content(fixture(messages={}))
game = new_game('no-set')
check(say(game, 'vertelling kort') == 'vertelling: kort\n' and say(game, 'vertelling') == 'vertelling: kort\n')   # never silent
echo.use_content(fixture(messages={'status': 'Staat op {mode}.'}))
check(say(game, 'vertelling uit') == 'Staat op uit.\n')                  # `set` missing: falls back to `status`
echo.use_content(fixture())

# CR1-6: a damaged magicSettings does not crash
game = new_game('settings-broken')
to_market(game)
for broken in ('kapot', ['x'], 5):
    game.s['magicSettings'] = broken
    check(echo.mode_of(game.s) == echo.DEFAULT_MODE)
    say(game, 'koop brood')
    say(game, 'vertelling kort')
    check(game.s['magicSettings']['echo'] == 'kort')

# --- NO_COLOR and non-TTY: quotes stay, no escape codes -------------------------------------------------------------------------------------------------------------------
game = new_game('colour')
to_market(game)
say(game, 'koop rugzak')
echo.use_content(fixture(reaction={'verkoopt': {m: ['{Person} knikt: “Alsjeblieft.”'] * 3 for m in echo.MANNERS}}))
text = say(game, 'koop brood')
check('“Alsjeblieft.”' in text and '\x1b' not in text, text)                   # not a TTY in the tests
real_stdout = sys.stdout
class Terminal(StringIO):
    def isatty(self):
        return True
tty = Terminal()
with patch.dict(os.environ, {}, clear=False):
    os.environ.pop('NO_COLOR', None)
    game.echo_state = None                     # forget the streak: three buys in a row are `kort`
    with redirect_stdout(tty):
        game.run('koop brood')
check('\x1b[3m“Alsjeblieft.”\x1b[0m' in tty.getvalue(), tty.getvalue())          # on a TTY the speech is italic
check('Je koopt het brood' not in tty.getvalue() or '\x1b' not in tty.getvalue().split('\n')[0])   # the echo is plain
no_color = Terminal()
with patch.dict(os.environ, {'NO_COLOR': '1'}):
    game.echo_state = None
    with redirect_stdout(no_color):
        game.run('koop brood')
check('“Alsjeblieft.”' in no_color.getvalue() and '\x1b' not in no_color.getvalue(), no_color.getvalue())
echo.use_content(fixture())

# --- quest echoes are not silenced by `uit` (Marcio, question 4) ---------------------------------------------------------------------------------------------------------------
game = new_game('quest-echo', echo='uit')
with redirect_stdout(StringIO()) as out:
    museum_visit.echo([6])
check(out.getvalue().startswith('Ada schrijft op:'), out.getvalue())
source = (PACKAGE_DIR / 'quests/museum_visit.py').read_text(encoding='utf-8')
check('magicSettings' not in source and 'echo_settings' not in source)

# --- items with a tag fall back; item_record and the parcel ------------------------------------------------------------------------------------------------------------------------
game = new_game('tags')
record = echo.item_record(game.s, 'brood', foundation.SHOP, foundation.JEWEL)
check(record['id'] == 'brood' and record['nl'] if 'nl' in record else record['name'] == 'het brood')
parcel = echo.parcel_record()
check(filled('{Item} {it}', parcel) == 'Het pakket het')

# --- validator rules -----------------------------------------------------------------------------------------------------------------------------------------------------------
LEXICON = {'folder': {'article': 'de'}, 'mes': {'article': 'het'}, 'laarzen': {'article': 'de', 'pluralOf': 'de laars'},
           'takje': {'article': 'het'}}


def validate_root(echo_data=None, items=None, rooms=None, npcs=None, shops=None, quest_ids=None, modules=None):
    folder = TemporaryDirectory()
    root = Path(folder.name)
    data = root / DATA_REL
    (data / 'items').mkdir(parents=True)
    (data / 'npcs').mkdir()
    (data / 'placements').mkdir()
    (data / 'noun_lexicon.json').write_text(json.dumps(LEXICON), encoding='utf-8')
    base = {'trade.json': {'lantaarn': {'nl': 'de lantaarn'}, **(items or {})}, 'clothing.json': {}, 'room_items.json': {}, 'equipment.json': {}}
    for name, records in base.items():
        (data / 'items' / name).write_text(json.dumps(records), encoding='utf-8')
    (data / 'world_export.json').write_text(json.dumps({'rooms': rooms or []}), encoding='utf-8')
    (data / 'npcs/x.json').write_text(json.dumps(npcs or {}), encoding='utf-8')
    (data / 'placements/shops.json').write_text(json.dumps({'markets': shops or {}}), encoding='utf-8')
    if echo_data is not None:
        (root / CONTENT_REL / 'engine').mkdir(parents=True)
        (root / CONTENT_REL / 'engine/echo.json').write_text(json.dumps(echo_data), encoding='utf-8')
    for name, record in (modules or {}).items():
        (root / CONTENT_REL / 'quests').mkdir(parents=True, exist_ok=True)
        (root / CONTENT_REL / 'quests' / name).write_text(json.dumps(record), encoding='utf-8')
    try:
        return validate_echo(root, quest_ids=quest_ids)
    finally:
        folder.cleanup()


def has(problems, text):
    return any(text in problem for problem in problems)


errors, reports = validate_root(fixture(), items={'folder': dict(FOLDER, id=None)})
check(not errors, errors)
errors, reports = validate_root(None)
check(not errors and has(reports, 'does not exist yet'))


def bad(change, text, **kwargs):
    data = fixture()
    change(data)
    errors, _ = validate_root(data, **kwargs)
    check(has(errors, text), text, errors)


bad(lambda d: d['echo']['neem'].append('Je pakt {onzin} op.'), 'unknown field {onzin}')
bad(lambda d: d['echo']['neem'].append('Je pakt {person} op.'), 'not available here')
bad(lambda d: d['echo']['neem'].append('{Item} {n:ligt} nu hier.'), 'exactly two forms')
bad(lambda d: d['echo']['neem'].append('{Item} {n:ligt|liggen|ligt} nu hier.'), 'exactly two forms')
bad(lambda d: d['echo']['neem'].append('{Item} en {item_een} {n:ligt|liggen} hier.'), 'ambiguous agreement')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} mee {'), 'stray brace')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} voor twaalf koperstukken mee.'), 'money in the text')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} voor 12 goud mee.'), 'money in the text')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} mee'), 'ends with a period')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} mee. Daarna loop je weg.'), 'one sentence')
bad(lambda d: d['echo'].__setitem__('neem', ['Je pakt {item_een} op.'] * 5), 'no safe variant')
bad(lambda d: d['echo'].__setitem__('neem', d['echo']['neem'][:3]), 'at least 5 needed')
bad(lambda d: d['echo'].__setitem__('uit_rugzak', d['echo']['uit_rugzak'][:2]), 'at least 3 needed')
bad(lambda d: d['echo'].__setitem__('geef', ['Je geeft {item} aan {person}.'] * 4 + ['Je geeft {item} weg.']),
    'no safe variant')                                                     # a person action needs a {Person} variant
bad(lambda d: d['echo'].__setitem__('wegwerp', ['x']), 'unknown action')
bad(lambda d: d['echo']['neem'].append('Je neemt {item} mee.'), 'same text as')                       # duplicate after filling
bad(lambda d: d['echo']['neem'].append('Je neemt {item} mee en neemt nog veel meer mee, '
                                         'omdat je ' + 'heel lang ' * 12 + 'wilt nadenken over wat je doet.'),
    'characters after filling')
bad(lambda d: d['reaction']['bedankt']['formeel'].append('{Person} zegt: “Bedankt, je hebt goed gewerkt.”'),
    'bare address form "je"')
bad(lambda d: d['reaction']['bedankt']['formeel'].append('{Person} zegt: “Wat kan ik voor u doen?”'),
    'bare address form "u"')
bad(lambda d: d['reaction']['bedankt']['formeel'].append('{Person} zegt: “Dank u wel.”'), 'bare address form "u"')
bad(lambda d: d['reaction']['bedankt'].__setitem__('druk', ['{Person} zegt: “{p:Dank je|Dank u}.”'] * 3 + ['{P_subj} knikt.']),
    'no variant without')
bad(lambda d: d['reaction']['bedankt'].__setitem__('druk', ['{Person} knikt.', '{Person} wacht.']), 'at least 3 needed')
bad(lambda d: d['reaction']['bedankt'].pop('nors'), 'reaction.bedankt.nors: no pool')   # [R14] a missing manner is an error
bad(lambda d: d['reaction'].pop('weigert'), 'reaction.weigert.vriendelijk: no pool')       # an event without any pool too
bad(lambda d: d['reaction']['bedankt']['druk'].__setitem__(0, {'text': '{Person} knikt.', 'tags': 'vlot'}), 'tags must be a list of strings')
bad(lambda d: d['reaction'].__setitem__('feest', {'druk': ['a', 'b', 'c']}), 'unknown event')
bad(lambda d: d['reaction']['bedankt'].__setitem__('boos', ['a', 'b', 'c']), 'unknown manner')
bad(lambda d: d['reaction']['bedankt']['druk'].append('{Person} betaalt twee koperstukken.'), 'money in the text')
bad(lambda d: d['status'].pop('betaald'), 'status.betaald: missing')
bad(lambda d: d['status'].__setitem__('betaald', 'Je betaalt.'), 'must contain {price}')
bad(lambda d: d['messages'].__setitem__('set', 'Staat op {modus}.'), 'only {mode}')
bad(lambda d: d['messages'].__setitem__('set', 'Staat op {mode.foo}.'), 'only {mode}')
bad(lambda d: d['messages'].__setitem__('set', 'Staat op {mode[0]} {'), 'only {mode}')
bad(lambda d: d['messages'].__setitem__('set', 5), 'must be a text')
bad(lambda d: d['reaction'].__setitem__('weigert', 'kapot'), 'reaction.weigert: must be an object')
bad(lambda d: d['reaction'].__setitem__('weigert', ['a']), 'reaction.weigert: must be an object')
bad(lambda d: d['echo']['geef'].__setitem__(slice(None), ['Je geeft {item} aan {Person}.'] * 4 + ['Je geeft {Item} weg.']),
    'no safe variant')                                                     # {Person} must start the safe variant
errors, _ = validate_root(fixture(echo={**fixture()['echo'], 'neem': fixture()['echo']['neem'] + ['Je pakt de koperen ketel op.', 'Je neemt de gouden ring mee.']}))
check(not has(errors, 'money in the text'), errors)                        # koperen, gouden are not money
bad(lambda d: d['item'].__setitem__('bestaat_niet', {'neem': ['Je neemt {item}.']}), 'no such item')
bad(lambda d: d.__setitem__('person_titles', ['Koopvrouw']), 'person_titles')
bad(lambda d: d.__setitem__('vreemd', {}), 'unknown sections')

errors, _ = validate_root(fixture(), items={'x': {'nl': 'de folder', 'number': 'sg', 'countable': True}})
check(not errors)
# item data
for record, text in (
        ({'nl': 'de folder', 'number': 'veel'}, 'number must be sg or pl'),
        ({'nl': 'de folder', 'countable': 'ja'}, 'countable must be true or false'),
        ({'nl': 'de folder', 'pronoun': 'hij'}, 'pronoun must be hem, ze or het'),
        ({'nl': 'de folder', 'pronoun': 'het'}, 'pronoun het only for a singular het-name'),
        ({'nl': 'het mes', 'number': 'pl'}, 'a het-name is singular'),
        ({'nl': 'de laarzen', 'number': 'pl', 'pronoun': 'hem'}, 'a plural item takes pronoun ze'),
        ({'nl': 'het folder'}, 'disagrees with the lexicon'),
        ({'nl': 'de mes'}, 'disagrees with the lexicon'),
        ({'nl': 'de laarzen', 'indef': 'een paar laarzen', 'indef_number': 'veel'}, '[R2] indef_number must be sg or pl'),
        ({'nl': 'de laarzen', 'indef_number': 'sg'}, '[R2] indef_number only together with indef'),
        ({'nl': 'de folder', 'proper': 'ja'}, 'proper must be true'),
        ({'nl': 'Folder'}, '[R3]'),
        ({'nl': 'De Speld', 'proper': True}, '[R3] proper name'),
        ({'nl': 'speld', 'proper': True}, 'starts with a capital'),
        ({'nl': 'het droge takje', 'number': 'sg', 'countable': True}, '[R6]')):
    errors, reports = validate_root(fixture(), items={'x': record}, **{})
    check(has(errors, text), text, errors, reports)             # [R3] is an error since ECHO_NAMES_ARE_ERRORS is True
errors, reports = validate_root(fixture(), items={'x': {'nl': 'het droge takje'}})          # countable unknown: a report
check(not errors and has(reports, '[R6]'))
errors, reports = validate_root(fixture(), items={'x': {'nl': 'het droge takje', 'countable': False}})
check(not errors and not has(reports, '[R6]'))
errors, reports = validate_root(fixture(), items={'x': {'nl': 'het droge takje', 'indef': 'een droog takje'}})
check(not errors and not has(reports, '[R6]'))
errors, reports = validate_root(fixture(), items={'x': {'nl': 'de Speld van Twee Vakken', 'proper': True, 'pronoun': 'ze'}})
check(not errors and not has(reports, '[R3]'))
errors, reports = validate_root(fixture(), items={'x': {'nl': 'laarzen van de smid', 'proper': True}})
check(has(errors, 'starts with a capital'))
errors, reports = validate_root(fixture(), items={'x': {'nl': 'de laarzen', 'number': 'pl', 'indef': 'een paar laarzen',
                                                           'indef_number': 'sg'}})
check(not errors)
# [R3] on equipment.json: a report until strict, then an error
for strict in (False, True):
    folder = TemporaryDirectory()
    root = Path(folder.name)
    shutil.copytree(DATA_DIR, root / DATA_REL, ignore=shutil.ignore_patterns('world_export.json'))
    (root / DATA_REL / 'world_export.json').write_text(json.dumps({'rooms': []}), encoding='utf-8')
    errors, reports = validate_echo(root, strict_names=strict)
    names = [problem for problem in (errors if strict else reports) if 'equipment.json:' in problem and '[R3]' in problem]
    other = [problem for problem in (reports if strict else errors) if '[R3]' in problem]
    equipment = read_content(root / DATA_REL / 'items/equipment.json')
    wrong = [key for key, record in equipment.items()
             if not record.get('proper') and not record['nl'].startswith(('de ', 'het '))
             or record.get('proper') and record['nl'].startswith(('De ', 'Het '))]
    check(len(names) == len(wrong) and not other, strict, len(names), len(wrong), other)
    folder.cleanup()

# the missing-data report covers equipment.json too (an item without number or pronoun)
folder = TemporaryDirectory()
root = Path(folder.name)
shutil.copytree(DATA_DIR, root / DATA_REL, ignore=shutil.ignore_patterns('world_export.json'))
(root / DATA_REL / 'world_export.json').write_text(json.dumps({'rooms': []}), encoding='utf-8')
equipment = read_content(root / DATA_REL / 'items/equipment.json')
bare = next(iter(equipment))
(root / DATA_REL / 'items/equipment.json').write_text(json.dumps({**equipment, bare: {k: v for k, v in equipment[bare].items()
                                                                                       if k not in ('number', 'pronoun')}}), encoding='utf-8')
errors, reports = validate_echo(root)
check(has(reports, 'equipment.json: 1 item(s) without number or pronoun') and bare in ''.join(reports), [r for r in reports if 'equipment' in r])
folder.cleanup()

# people
rooms = [{'id': 'fd_a', 'npc': 'Koopvrouw Linde', 'npc_pronoun': 'zij', 'npc_register': 'u', 'npc_manner': 'vriendelijk'},
         {'id': 'fd_b', 'npc': 'Stalmeester Joris'}, {'id': 'fd_c', 'npc': 'Bas', 'npc_pronoun': 'hij'}]
errors, reports = validate_root(fixture(), rooms=rooms, shops={'fd_a': 'x', 'fd_b': 'x', 'fd_c': 'x'})
check(not errors and has(reports, '[R4]') and has(reports, 'Stalmeester Joris') and has(reports, 'without npc_pronoun'), reports)
check(not has(reports, 'Koopvrouw Linde;') and 'Bas' not in ''.join(r for r in reports if '[R4]' in r))
for field, value, text in (('npc_pronoun', 'hen', 'npc_pronoun must be one of'), ('npc_register', 'jij', 'npc_register must'),
                           ('npc_manner', 'boos', 'npc_manner must'), ('npc_short_name', '', 'non-empty'),
                           ('npc_short_name', 'Koopvrouw Linde', 'capitalised title')):
    errors, _ = validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Koopvrouw Linde', field: value}])
    check(has(errors, text), text, errors)
errors, reports = validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Koopvrouw Linde', 'npc_short_name': 'Linde'}],
                                shops={'fd_a': 'x'})
check(not errors and not has(reports, '[R4]'))
# npc_reactions: the bare address form must match npc_register
FILLER_LINES = ('{Person} knikt.', '{Person} glimlacht.')
for register, line, ok in (('je', '{Person} zegt: “Dank je wel.”', True), ('u', '{Person} zegt: “Dank je wel.”', False),
                           ('u', '{Person} zegt: “Dank u wel.”', True), ('je', '{Person} zegt: “Dank u wel.”', False),
                           ('je', '{Person} zegt: “{p:Dank je|Dank u} wel.”', True)):
    errors, _ = validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Linde', 'npc_register': register,
                                                 'npc_reactions': {'bedankt': [line, *FILLER_LINES]}}])
    check(bool(errors) != ok, register, line, errors)
errors, reports = validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Linde',
                                                   'npc_reactions': {'bedankt': ['{Person} zegt: “Dank je wel.”', *FILLER_LINES]}}])
check(not errors and has(reports, 'without npc_register'))
errors, _ = validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Linde', 'npc_reactions': {'feest': ['x']}}])
check(has(errors, 'unknown event'))
# [R14] an NPC's own reactions: at least 3, tags a list of strings, the length limit and the sample fill as generic pools
def npc_errors(lines):
    return validate_root(fixture(), rooms=[{'id': 'fd_a', 'npc': 'Linde', 'npc_reactions': {'bedankt': lines}}])[0]
check(not npc_errors(list(FILLER_LINES) + ['{Person} knikt kort.']), npc_errors(list(FILLER_LINES) + ['{Person} knikt kort.']))
check(has(npc_errors(FILLER_LINES[:2]), 'at least'), npc_errors(FILLER_LINES[:2]))
check(has(npc_errors([*FILLER_LINES, {'text': '{Person} wuift.', 'tags': 'vlot'}]), 'tags must be a list of strings'))
check(has(npc_errors([*FILLER_LINES, {'text': '{Person} wuift.', 'tags': [1]}]), 'tags must be a list of strings'))
check(not has(npc_errors([*FILLER_LINES, {'text': '{Person} wuift.', 'tags': ['vlot']}]), 'tags'))
check(has(npc_errors([*FILLER_LINES, '{Person} ' + 'praat ' * 80]), 'characters after filling'))
check(has(npc_errors([*FILLER_LINES, FILLER_LINES[0]]), 'same text'))
check(has(npc_errors([*FILLER_LINES, '{onbekend} knikt.']), 'onbekend'), npc_errors([*FILLER_LINES, '{onbekend} knikt.']))

# --- the real data and content pass the validator (reports are not errors) ---------------------------------------------------------------------------------------------------------------
errors, reports = validate_echo(ROOT)
check(not errors, errors)

# --- batch 2 (TODO 23-25): validator on item-specific and shared variants, strict names ----------------------------------------------------------------------------------
from tools import validate_content
check(validate_content.ECHO_NAMES_ARE_ERRORS is True)
errors, reports = validate_echo(ROOT)
check(not errors and not has(reports, '[R3]'), errors)                    # the real item names pass strictly


def with_item(action, *variants, item_id='lantaarn'):
    def change(d):
        d['item'].setdefault(item_id, {})[action] = list(variants)
    return change


good = fixture()
with_item('koop', 'Je koopt {item} voor {price} bij {person}.')(good)
errors, _ = validate_root(good)
check(not errors, errors)                                                 # {price} and person fields in koop/verkoop
bad(with_item('neem', 'Je pakt {item} op voor {price}.'), 'not available here')
bad(with_item('neem', 'Je pakt {item} op voor {person}.'), 'not available here')
bad(with_item('koop', 'Je koopt {onzin}.'), 'unknown field {onzin}')
bad(with_item('neem', 'Je pakt {item} op'), 'ends with a period')
bad(with_item('neem', 'Je pakt {item} op. Daarna loop je door.'), 'one sentence')
bad(with_item('neem', 'Je pakt {item} op ' + 'en kijkt heel lang rond ' * 8 + '.'), 'characters after filling')
bad(with_item('neem', 'Je pakt {item} op.', 'Je pakt {item} op.'), 'same text as')
bad(with_item('neem', 'Je pakt {item} voor twaalf koperstukken op.'), 'money in the text')
bad(with_item('neem', 'Je pakt {item} op.', {'text': 'Je neemt {item} mee.', 'tags': 'nee'}), 'tags must be a list')
bad(with_item('neem', 'Je pakt {item} op.', 5), 'not a usable variant')
bad(with_item('neem', '{Item} en {item_een} {n:ligt|liggen} hier.'), 'ambiguous agreement')
bad(with_item('neem', 'Je pakt {item} op en {person}.'), 'not available here')
errors, _ = validate_root(fixture(item={'lantaarn': {'neem': ['Je pakt {item_een} op.']}}))
check(not errors, errors)                                                 # a single variant is fine: it falls back to echo.neem


def with_group(**groups):
    def change(d):
        d['item_group'] = groups
    return change


groups_ok = fixture()
with_group(wild={'items': ['lantaarn'], 'neem': ['Onderweg raap je {item} op.', 'Je raapt {item} op.']})(groups_ok)
errors, _ = validate_root(groups_ok)
check(not errors, errors)
bad(with_group(wild={'neem': ['Je raapt {item} op.']}), 'items" must be a non-empty list')
bad(with_group(wild={'items': [], 'neem': ['Je raapt {item} op.']}), 'items" must be a non-empty list')
bad(with_group(wild={'items': ['bestaat_niet'], 'neem': ['Je raapt {item} op.']}), 'no such item')
bad(with_group(wild={'items': ['lantaarn'], 'zwem': ['Je zwemt.']}), 'unknown action')
bad(with_group(wild={'items': ['lantaarn'], 'neem': ['Je raapt {item} op']}), 'ends with a period')
bad(with_group(wild={'items': ['lantaarn'], 'neem': ['Je raapt {onzin} op.']}), 'unknown field')
bad(with_group(wild={'items': ['lantaarn'], 'neem': ['Je raapt {item} op.']},
               bos={'items': ['lantaarn'], 'neem': ['Je vindt {item}.']}), 'is also in item_group')
bad(lambda d: d.__setitem__('item_group', 'kapot'), 'item_group must be an object')
bad(lambda d: d['status'].__setitem__('over', 'Je houdt geld over.'), 'must contain {left}')
bad(lambda d: d['status'].__setitem__('over', 'Je hebt {left:cijfer} en {price:cijfer}.'), 'not available here')
errors, _ = validate_root(fixture(status={**FIXTURE['status'], 'over': 'Je hebt nog {left:cijfer}.'}))
check(not errors, errors)

# --- batch 2: engine -------------------------------------------------------------------------------------------------------------------------------------------------------------
# {item_deze} is unknown for a mass noun (countable false); unknown countable still works
check(filled('Je neemt {item_deze}.', WATER) is None)
check(filled('Je neemt {item_deze}.', item('de lampolie', number='sg', countable=False, pronoun='ze')) is None)
check(filled('Je neemt {item_deze}.', FOLDER) == 'Je neemt deze folder.')
check(filled('Je neemt {item_deze}.', item('de sleutel', number='sg')) == 'Je neemt deze sleutel.')   # countable unknown: still known
check(filled('Je neemt {item_deze}.', item('het mes', number='sg', countable=False, pronoun='het')) is None)
game = new_game('mass')
echo.use_content(fixture(echo={**FIXTURE['echo'], 'neem': ['Je neemt {item_deze} mee.', 'Je neemt {item} mee.']}))
for number in range(15):
    with redirect_stdout(StringIO()) as out:
        echo.act(game, 'neem', item=WATER)
    check(out.getvalue() == 'Je neemt het drinkwater mee.\n', out.getvalue())   # the {item_deze} variant is dropped
echo.use_content(fixture())

# shared item variants: item_group.<name>.<action> with a list of item ids; the item's own variants win, then the group
shared = fixture(item={'brood': {'neem': ['Eigen: {Item}.']}},
                 item_group={'eten': {'items': ['brood', 'appel'], 'neem': ['Groep: {Item}.', 'Groep twee: {Item}.', 'Groep drie: {Item}.']}})
echo.use_content(shared)
game = new_game('group')
echo.seed(1)
brood, appel, peer = (dict(item('het ' + n, number='sg', countable=True, pronoun='het'), id=n) for n in ('brood', 'appel', 'peer'))
for what, prefix in ((brood, 'Eigen: '), (appel, 'Groep'), (peer, None)):
    for number in range(6):
        with redirect_stdout(StringIO()) as out:
            check(echo.act(game, 'neem', item=what) is True)
        check(out.getvalue().startswith(prefix) if prefix else not out.getvalue().startswith(('Groep', 'Eigen')), what['id'], out.getvalue())
        echo._state(game)['last_action'] = None
# a group whose variants cannot be filled falls back to the generic ones; a damaged group is ignored
echo.use_content(fixture(item_group={'eten': {'items': ['appel'], 'neem': ['Groep: {it_onbekend}.']}}))
with redirect_stdout(StringIO()) as out:
    check(echo.act(game, 'neem', item=appel) is True)
check(not out.getvalue().startswith('Groep'), out.getvalue())
for broken in ('kapot', {'eten': 'kapot'}, {'eten': {'items': 'appel', 'neem': ['Groep: {Item}.']}}, {'eten': {'items': ['appel'], 'neem': 'x'}}, ['x']):
    echo.use_content(fixture(item_group=broken))
    with redirect_stdout(StringIO()) as out:
        check(echo.act(game, 'neem', item=appel) is True)
    check(out.getvalue().strip() and not out.getvalue().startswith('Groep'), broken, out.getvalue())
echo.use_content(fixture())
# two groups' memories are separate from the generic list
echo.use_content(shared)
pools = echo.echo_pools('neem', 'appel')
check([key for key, _ in pools] == ['item_group.eten.neem', 'echo.neem'], pools)
check([key for key, _ in echo.echo_pools('neem', 'brood')] == ['item.brood.neem', 'item_group.eten.neem', 'echo.neem'])
echo.use_content(fixture())

# CR1-10: the repeat-guard streak starts again after any other command, also one that prints no echo
game = new_game('streak')
to_market(game)
say(game, 'koop rugzak')
echo.seed(9)
outputs = []
for command in ('koop brood', 'koop brood', 'wacht', 'koop brood', 'koop brood', 'omgeving', 'koop brood', 'koop brood', 'koop brood'):
    outputs.append(say(game, command))
    if command == 'koop brood':
        outputs[-1] = 'Linde' in outputs[-1]
check([o for o in outputs if isinstance(o, bool)] == [True, True, True, True, True, True, False], outputs)   # only the 3rd in a row is `kort`
check(echo._state(game)['streak'] == 3)
say(game, 'koop brood')
say(game, 'koop brood')
say(game, 'inventaris')                      # a command that is not an echo: the next buy is the first again
check(say(game, 'koop brood') and echo._state(game)['streak'] == 1)
# CR1-3: an empty line also starts the count again
say(game, 'koop brood')
say(game, 'koop brood')
say(game, '')
check(say(game, 'koop brood') is not None and echo._state(game)['streak'] == 1, echo._state(game)['streak'])
# direct calls (no command counter moves) still count in a row
game = new_game('streak-direct')
for number in range(3):
    with redirect_stdout(StringIO()):
        echo.act(game, 'neem', item=FOLDER)
check(echo._state(game)['streak'] == 3)

# PT1-4: the money left after koop and verkoop, an optional `status.over` ({left})
echo.use_content(fixture(status={**FIXTURE['status'], 'over': 'Je houdt nog {left:cijfer}.'}, reaction={}))
game = new_game('left')
to_market(game)
game.s['foundation']['purse'] = purse.from_legacy(100)
text = say(game, 'koop brood')
check(text.strip().splitlines()[-1] == 'Je houdt nog 92 koperstukken.', text)
text = say(game, 'verkoop brood')
check(text.strip().splitlines()[-1] == 'Je houdt nog 95 koperstukken.', text)
echo.use_content(fixture(echo={**FIXTURE['echo'], 'koop': ['Je betaalt {price} voor {item}.']}, status={**FIXTURE['status'], 'over': 'Je houdt nog {left:cijfer}.'}, reaction={}))
text = say(game, 'koop brood')
check(text == 'Je betaalt 8 koperstukken voor het brood.\nJe houdt nog 87 koperstukken.\n', text)   # also when the echo said the price
echo.use_content(fixture(reaction={}))                                    # no `over` text: nothing extra
check('houdt nog' not in say(game, 'koop brood'))
say(game, 'vertelling uit')
check(say(game, 'koop brood').count('\n') == 1)                           # `uit`: the old terse line, no status
echo.use_content(fixture())

# PT1-6: verkoop sells the loose copy when another copy is in the rugzak
game = new_game('loose')
to_market(game)
say(game, 'koop rugzak')
say(game, 'vertelling uit')
say(game, 'koop appel')
say(game, 'leg appel in rugzak')
check(game.s['foundation']['bag'] == ['appel'] and game.s['foundation']['goods'].get('appel', 0) == 0)
text = say(game, 'verkoop appel')
check('rugzak' in text and game.s['foundation']['bag'] == ['appel'], text)           # only the packed copy: still refused
say(game, 'koop appel')
coins = purse.purse_value(game.s['foundation'])
text = say(game, 'verkoop appel')
check(game.s['foundation']['bag'] == ['appel'] and game.s['foundation']['goods']['appel'] == 0
      and purse.purse_value(game.s['foundation']) == coins + 1, text)                          # the loose copy is sold
check(say(game, 'verkoop appel').count('\n') == 1 and game.s['foundation']['bag'] == ['appel'])   # the packed one stays

# the rugzak lines get the item (the text may use {item}; the current texts do not)
from taalreiziger.engine import natural_commands
check(say(game, 'haal appel uit rugzak') == 'Je haalt de appel uit de rugzak.\n')
with patch.dict(foundation.CONTENT.record['texts'], {'run_print_14': 'Je stopt {item} weg.', 'run_print_15': 'Je pakt {item} uit.'}):
    check(say(game, 'leg appel in rugzak') == 'Je stopt de appel weg.\n')
    check(say(game, 'haal appel uit rugzak') == 'Je pakt de appel uit.\n')
# give_refused: {item} is the item's name with its article, and may be used more than once
echo.use_content(fixture())
game = new_game('refused-item', echo='uit')
to_market(game)
say(game, 'koop brood')
with patch.dict(natural_commands.CONTENT.record['texts'], {'give_refused': '{name} weigert. Je houdt {item} zelf.'}):
    check(say(game, 'geef brood aan linde') == 'Koopvrouw Linde weigert. Je houdt het brood zelf.\n')

# PT1-3: the delivery parcel is listed while the contract holds it; after the hand-in an honest message
game = new_game('parcel')
state = game.s['foundation']
game.s['room'] = 'fd_nw_guild'
check('pakket' not in say(game, 'inventaris'))
state['quest_state'] = 'delivery'
state['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
text = say(game, 'inventaris')
check('het pakket' in text, text)
check(say(game, 'onderzoek pakket').strip() != '' and 'het pakket' in say(game, 'onderzoek pakket'))
check('Losse plaatsen 0/' in text)                                       # the parcel takes no place in the bag
say(game, 'geef pakket aan fien')
check(state['quest_state'] == 'complete')
check('pakket' not in say(game, 'inventaris'))
text = say(game, 'geef pakket aan fien')                                 # the writer's give_parcel_delivered text
check('Fien' in text and 'het pakket' in text and 'niet bij je' not in text, text)
check(text.strip() == natural_commands.CONTENT.text('give_parcel_delivered', receiver='bibliothecaris Fien', item='het pakket'), text)
with patch.dict(natural_commands.CONTENT.record['texts'], {'give_parcel_delivered': 'Dat heb je al aan {receiver} gegeven: {item}.'}):
    text = say(game, 'geef pakket aan fien')
    check(text.startswith('Dat heb je al aan bibliothecaris Fien gegeven: het pakket.'), text)   # title + name mid-sentence
    check('niet bij je' not in text)
    check('niet bij je' in say(game, 'geef zwaard aan fien'))             # another thing that is not carried: the old line
game = new_game('parcel-never')
game.s['room'] = 'fd_nw_guild'
check('niet bij je' in say(game, 'geef pakket aan fien'))                # never had it: the old line is the honest one
# the capacity does not count the parcel
check(foundation.parcel_held(game.s) is False and foundation.parcel_handed_in(game.s) is False)

# --- the sample tool ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
echo.use_content(fixture())
text = '\n'.join(echo_samples.sample_lines())
check('[echo.neem #1] Je neemt {item} mee.' in text and 'folder: Je neemt de folder mee.' in text)
check('een paar leren laarzen' in text)
check('Je koopt een paar leren laarzen en stopt ze weg.' in text)
check('laarzen: De leren laarzen liggen nu bij je.' in text)
check('onbekend: -' in text and 'koopvrouw Linde' in text)
check('onbekende_titel: -' in text and 'Stalmeester Joris neemt de folder van je aan.' in text)
check('Speld: ' not in text or 'de Speld van Twee Vakken' in text)
check('{item_een}' in text)
check(echo_samples.main(['--content', str(ROOT / 'tests/fixtures/echo_sample.json'), '--key', 'status']) == 0)
echo.use_content({})
with redirect_stdout(StringIO()) as out:
    check(echo_samples.main([]) == 0)
check('No echo content' in out.getvalue())
echo.use_content(None)

# --- the real echo.json: status.over after a purchase, item_group.wild for a wild item ---------------------------------------------------------------------------
echo.seed(5)
game = new_game('real-over', echo='volledig')
to_market(game)
coins = purse.purse_value(game.s['foundation'])
text = say(game, 'koop brood')
left = purse.purse_value(game.s['foundation'])
check(left < coins and [l for l in text.strip().splitlines() if 'terug' not in l][-1] == f'Je hebt nog {format(money_format.purse.of(game.s["foundation"]["purse"]), "cijfer")}.', text)      # E4: the purse, not its copper total
wild = [i for i in echo.content()['item_group']['wild']['items']]
check(len(wild) == 16 and all(echo._section('item', i, 'neem') in (None, {}, []) for i in wild[:1]))
pools = echo.echo_pools('neem', wild[0])
check([key for key, _ in pools][0] == 'item_group.wild.neem', pools)
check(any('raapt' in v if isinstance(v, str) else 'raapt' in v.get('text', '') for v in pools[0][1]), pools[0])
check(echo.echo_pools('neem', 'brood')[0][0] != 'item_group.wild.neem')


# --- phase 2, batch B1 ([R20] [R21] [R22]) ---------------------------------------------------------------------------------------------------------------------
from taalreiziger.engine.money import number
from taalreiziger.quests import quest_system

echo.use_content(fixture())
BROOD = item('het brood', number='sg', countable=True, pronoun='het')
TEKENING = item('de kleine tekening', number='sg', countable=True, pronoun='ze')
BROOD_PL = {'het brood', 'broden'}


def counted(template, record, n):
    return echo.fill(template, record, None, {'count': number(n)})


# `known`: true, false, unknown id, malformed field, no record
check(echo.known(game, {'npc_known_after': [quest_system.CONTRACT_ID]}) is False)       # the contract is not done yet
game.s['foundation']['quest_state'] = 'complete'
check(echo.known(game, {'npc_known_after': [quest_system.CONTRACT_ID]}) is True)
check(echo.known(game, {'npc_known_after': ['no_such_quest', quest_system.CONTRACT_ID]}) is True)   # any id counts
for field in ({'npc_known_after': ['no_such_quest']}, {'npc_known_after': []}, {'npc_known_after': 'x'}, {'npc_known_after': [3, None]},
              {'npc_known_after': {'a': 1}}, {}, None, 'text', {'npc_known_after': ['lesson:no_such']}):
    check(echo.known(game, field) is False, field)

# the hooks pass `known=`: koop and verkoop (the seller), geef (the person), the hand-in BEFORE it completes
passed = []
real_act = echo.act


def spy(g, action, **kwargs):
    passed.append((action, kwargs.get('known')))
    return real_act(g, action, **kwargs)


game = new_game('known-hooks')
to_market(game)
seller = game.room
check(seller.get('npc'))
with patch.object(echo, 'act', spy):
    say(game, 'koop brood')
    seller['npc_known_after'] = [quest_system.CONTRACT_ID]
    try:
        say(game, 'koop brood')                                    # not known yet
        game.s['foundation']['quest_state'] = 'complete'
        say(game, 'koop brood')
        say(game, 'verkoop brood')
        say(game, 'geef brood aan ' + seller['npc'].split()[-1].lower())
    finally:
        del seller['npc_known_after']
check([flag for action, flag in passed] == [False, False, True, True, True], passed)
check([action for action, _ in passed] == ['koop', 'koop', 'koop', 'verkoop', 'bied_aan'], passed)

# the parcel hand-in reads `known` before `quest_state` becomes `complete`
passed.clear()
game = new_game('known-handin')
state = game.s['foundation']
game.s['room'] = 'fd_nw_guild'
state['quest_state'] = 'delivery'
state['journeys'].append({'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True})
guild = game.room
guild['npc_known_after'] = [quest_system.CONTRACT_ID]
try:
    with patch.object(echo, 'act', spy):
        say(game, 'geef pakket aan fien')
    check(state['quest_state'] == 'complete' and passed == [('geef', False)], passed)   # done afterwards, not known at the hand-in
    check(echo.known(game, guild) is True)
finally:
    del guild['npc_known_after']

# the `.bekend` pool is chosen over the plain pool when known; the plain pool when the manner has no `.bekend`
pools = {'bedankt': {'formeel': ['{Person} zegt: “Een.”', '{Person} zegt: “Twee.”', '{Person} zegt: “Drie.”'],
                     'formeel.bekend': ['{Person} lacht: “Vier.”', '{Person} lacht: “Vijf.”', '{Person} lacht: “Zes.”'],
                     'vriendelijk': ['{Person} knikt: “Zeven.”', '{Person} knikt: “Acht.”', '{Person} knikt: “Negen.”']}}
echo.use_content(fixture(reaction=pools))
echo.seed(3)
check(all(echo.react(game, 'bedankt', FOLDER, echo.Person(FIEN), {}, known=True).startswith('Fien lacht') for _ in range(12)))
check(all(echo.react(game, 'bedankt', FOLDER, echo.Person(FIEN), {}).startswith('Fien zegt') for _ in range(12)))
nors_known = {**BAS, 'npc_manner': 'nors'}                          # no `nors` pool: vriendelijk (no `.bekend` there either)
check(echo.react(game, 'bedankt', FOLDER, echo.Person(nors_known), {}, known=True).startswith('Bas knikt'))
echo.use_content(fixture())

# `{count}` and `{item_count}`: 1, 3, 12; `:woord`; the plural from the lexicon, from `plural`, a mass noun, a proper name
check(counted('{item_count}', BROOD, 1) == 'een brood')
check(counted('{item_count}', BROOD, 3) == '3 broden')
check(counted('{item_count:woord}', BROOD, 3) == 'drie broden' and counted('{item_count:cijfer}', BROOD, 12) == '12 broden')
check(counted('{item_count:beide}', BROOD, 3) == 'drie (3) broden')
check(counted('{item_count:woord}', BROOD, 1) == 'een brood')
check(counted('{item_count:Woord}', BROOD, 3) == 'Drie broden' and counted('{item_count:Woord}', BROOD, 1) == 'Een brood')
check(counted('{item_count}', TEKENING, 3) == '3 kleine tekeningen')                    # the head noun, not the adjective
check(counted('{item_count}', TEKENING, 1) == 'een kleine tekening')
check(counted('{item_count}', item('de leren laarzen', number='pl', countable=True), 3) == '3 leren laarzen')
check(counted('{item_count}', LAARZEN, 1) == 'een paar leren laarzen')
check(counted('{item_count}', LAARZEN, 3) is None)                                      # a pair: 3 boots is wrong, `plural` needed [CR1-1]
check(counted('{item_count}', {**LAARZEN, 'plural': 'paar leren laarzen'}, 3) == '3 paar leren laarzen')
check(counted('{item_count}', {**LAARZEN, 'plural': 'paar leren laarzen'}, 1) == 'een paar leren laarzen')
PORTIES = item('het drinkwater', number='sg', countable=False, pronoun='het', indef='een portie drinkwater', plural='porties drinkwater')
check(counted('{item_count}', PORTIES, 3) == '3 porties drinkwater' and counted('{item_count}', PORTIES, 1) == 'een portie drinkwater')
check(counted('{item_count:woord}', PORTIES, 12) == 'twaalf porties drinkwater')
check(counted('{item_count}', WATER, 3) is None)                                         # a mass noun without `plural`
check(counted('{item_count}', item('het water', number='sg', countable=False), 1) is None)
check(counted('{item_count}', SPELD, 3) is None and counted('{item_count}', SPELD, 1) is None)   # proper
check(counted('{item_count}', item('de speld', number='sg', countable=True, proper=True, plural='spelden'), 3) is None)
check(counted('{item_count}', VEST, 3) is None)                                          # `handelaarsvest`: no lexicon plural
check(counted('{item_count}', item('het vest', number='sg', countable=True, plural='vesten'), 3) == '3 vesten')
check(counted('{item_count}', BARE, 3) is None)                                          # no number, no countable: nothing but the plural phrase
check(counted('{item_count}', BROOD, 0) is None)                                         # zero is no count of items
check(echo.fill('{item_count}', BROOD, None, {}) is None)                                # a hook without a count: unknown
check(echo.fill('{item_count}', BROOD, None, {'count': 3}) == '3 broden')                # a plain int is accepted
check(echo.fill('{item_count:kort}', BROOD, None, {'count': number(3)}) is None and
      echo.fill('{item_count:kort}', BROOD, None, {'count': number(1)}) is None and      # [CR1-4] unknown at every count
      echo.fill('{item_count:x|y}', BROOD, None, {'count': number(3)}) is None)
check(counted('{count}', BROOD, 3) == '3' and counted('{count:woord}', BROOD, 3) == 'drie' and counted('{count:kist|kisten}', BROOD, 1) == 'kist'
      and counted('{count:kist|kisten}', BROOD, 3) == 'kisten')
check(counted('Je hebt {count} {item_bare}.', BROOD, 3) == 'Je hebt 3 brood.')           # {count} is only the number
# agreement follows the count
check(counted('Er {n:ligt|liggen} {item_count}.', BROOD, 1) == 'Er ligt een brood.')
check(counted('Er {n:ligt|liggen} {item_count}.', BROOD, 3) == 'Er liggen 3 broden.')
check(counted('Er {n:ligt|liggen} {item_count}.', LAARZEN, 1) == 'Er ligt een paar leren laarzen.')   # indef_number sg
check(counted('{Item} {n:is|zijn} er {count}.', BROOD, 1) == 'Het brood is er 1.')
check(counted('{Item} {n:is|zijn} er {count}.', BROOD, 3) == 'Het brood zijn er 3.')    # the field follows the count; the writer writes sentences that fit
check(counted('{n:is|zijn} {count}', None, 3) == 'zijn 3' and counted('{n:is|zijn} {count}', None, 1) is None)
for clash in ('{item_count} {item}', '{item_count} {Item} {n:ligt|liggen}', '{item_count} {item_een} {n:ligt|liggen}',
              '{item_count} {item_deze} {n:ligt|liggen}'):
    check(counted(clash, BROOD, 3) is None if 'n:' in clash else True, clash)
check(echo.ambiguous_agreement(['item_count', 'item', 'n']) and echo.ambiguous_agreement(['item_count', 'item_een', 'n'])
      and not echo.ambiguous_agreement(['item_count', 'n']))
check(counted('Je {n:koopt|kopen} {item_count} en {item}.', BROOD, 3) is None)
# an action without the count column drops the count; one with it keeps it
check({name for name, row in echo.ACTIONS.items() if row.count} == {'koop', 'verkoop'})   # D1: koop is the first action with a count; E1: verkoop
passed_extra = []
with patch.dict(echo.ACTIONS, {'neem': echo.Action(5, False, True)}):
    echo.use_content(fixture(echo={**FIXTURE['echo'], 'neem': ['Je neemt {item_count}.'] * 5}))
    out = StringIO()
    with redirect_stdout(out):
        check(echo.act(game, 'neem', item=BROOD, count=number(3)))
    check(out.getvalue().strip() == 'Je neemt 3 broden.', out.getvalue())
echo.use_content(fixture(echo={**FIXTURE['echo'], 'neem': ['Je neemt {item_count}.'] * 5}))
out = StringIO()
with redirect_stdout(out):
    check(not echo.act(game, 'neem', item=BROOD, count=number(3)) and out.getvalue() == '')   # no count column: the variant drops
echo.use_content(fixture())

# the sentence starts with a capital (CR1-9): a filled echo line starts with a capital letter
for template, record in (('{Item} ligt hier.', BROOD), ('{Person} neemt {item} aan.', BROOD)):
    text = echo.fill(template, record, FIEN)
    check(text[0].isupper(), text)

# the sample tool shows a count variant for 1, 3 and 12
with patch.dict(echo.ACTIONS, {'neem': echo.Action(5, False, True)}):
    echo.use_content(fixture(echo={**FIXTURE['echo'], 'neem': ['Je neemt {item_count}.'] * 5}))
    sample = '\n'.join(echo_samples.sample_lines('echo.neem'))
    check('Je neemt een folder.' in sample and 'Je neemt 3 porties drinkwater.' in sample and 'x12' in sample, sample)
echo.use_content(fixture())

# --- validator, B1 -------------------------------------------------------------------------------------------------------------------------------------
QUESTS = {'q_one', 'lesson:x'}
NPC = {'a': {'npc': 'Linde', 'npc_pronoun': 'zij'}}
room = lambda **kw: {'id': 'r1', 'npc': 'Linde', 'npc_pronoun': 'zij', **kw}
for good in (['q_one'], ['q_one', 'lesson:x']):
    errors, _ = validate_root(fixture(), rooms=[room(npc_known_after=good)], quest_ids=QUESTS)
    check(not errors, errors)
for broken, text in (([], 'non-empty list'), ('q_one', 'non-empty list'), ([1], 'non-empty list'), ([''], 'non-empty list'),
                     (['q_two'], 'q_two is not a quest')):
    errors, _ = validate_root(fixture(), rooms=[room(npc_known_after=broken)], quest_ids=QUESTS)
    check(has(errors, text), broken, errors)
errors, _ = validate_root(fixture(), npcs={'z': {'npc': 'Bas', 'npc_known_after': ['nope']}}, quest_ids=QUESTS)
check(has(errors, 'nope is not a quest'), errors)                                          # roaming NPC records too
errors, _ = validate_root(fixture(), rooms=[room(npc_known_after=['q_one'])])               # real ids by default
check(has(errors, 'q_one is not a quest'), errors)
errors, _ = validate_root(fixture(), rooms=[room(npc_known_after=[quest_system.CONTRACT_ID])])
check(not errors, errors)
# `.bekend` pools: optional; when present at least 3 and every check of a plain pool
bekend = lambda pool: fixture(reaction={**FIXTURE['reaction'], 'bedankt': {**FIXTURE['reaction']['bedankt'], 'vriendelijk.bekend': pool}})
errors, _ = validate_root(bekend(['{Person} lacht: “Een.”', '{Person} lacht: “Twee.”', '{Person} lacht: “Drie.”']))
check(not errors, errors)
errors, _ = validate_root(bekend(['{Person} lacht: “Een.”', '{Person} lacht: “Twee.”']))
check(has(errors, 'reaction.bedankt.vriendelijk.bekend: 2 variants, at least 3'), errors)
errors, _ = validate_root(bekend(['{Person} lacht: “Een.”', '{Person} lacht: “Twee.”', '{Person} zegt: “Dank je.”']))
check(has(errors, 'bare address form'), errors)
errors, _ = validate_root(bekend(['{Person} lacht: “Een.”', '{Person} lacht: “Twee.”', '{Person} lacht: “{onzin}.”']))
check(has(errors, 'unknown field {onzin}'), errors)
errors, _ = validate_root(bekend(['{Person} lacht: “{p:Een|Twee}.”'] * 3 + ['{Person} lacht: “{p:Drie|Vier}.”']))
check(has(errors, 'no variant without') and has(errors, 'same text as #'), errors)
# {count} and {item_count} only in an action with the count column
bad(lambda d: d['echo']['neem'].append('Je neemt {item_count}.'), 'field {item_count} is not available here')
bad(lambda d: d['echo']['neem'].append('Je neemt {count} stuks {item_bare}.'), 'field {count} is not available here')
bad(lambda d: d['echo']['neem'].append('Je verkoopt {item_count}.'), 'field {item_count} is not available here')
bad(lambda d: d['item'].setdefault('lantaarn', {}).update(neem=['Je neemt {item_count}.']), 'not available here')
bad(lambda d: d['reaction']['bedankt']['formeel'].append('{Person} telt {count}: “Goed.”'), 'not available here')
with patch.dict(echo.ACTIONS, {'neem': echo.Action(5, False, True)}):
    def counted_data(*extra):
        data = fixture()
        data['echo']['neem'] = data['echo']['neem'] + list(extra)
        return data
    errors, _ = validate_root(counted_data('Je neemt {item_count}.', 'Je pakt {count} keer {item_bare}.'))
    check(not [e for e in errors if 'not available' in e], errors)
    errors, _ = validate_root(counted_data('Je neemt {item_count:woord}.'))
    check(not errors, errors)
    for template, text in (('Je neemt {item_count:kort}.', 'cannot print'), ('Je neemt {item_count:x|y}.', 'not an agreement pair'),
                           ('Je neemt {item_count:raar}.', 'unknown form'), ('Er {n:ligt|liggen} {item_count} en {item}.', 'ambiguous agreement'),
                           ('Er {n:ligt|liggen} {item_een} en {item_count}.', 'ambiguous agreement')):
        errors, _ = validate_root(counted_data(template))
        check(has(errors, text), template, errors)
    errors, _ = validate_root(counted_data('Je neemt {count:cijfer} of {count:woord}.'))      # a count may mix forms (spec 03)
    check(not has(errors, 'more than one form'), errors)
    errors, _ = validate_root(counted_data('Je neemt {item_count}.', 'Je neemt {item_count:cijfer}.'))
    check(has(errors, 'same text as #'), errors)                                         # identical after filling (count 3: `3 ...`)
# item `plural`
for plural, text in (('', 'plural must be a non-empty text'), (3, 'plural must be a non-empty text')):
    errors, _ = validate_root(fixture(), items={'folder': dict(FOLDER, id=None, plural=plural)})
    check(has(errors, text), plural, errors)
errors, _ = validate_root(fixture(), items={'folder': dict(FOLDER, id=None, plural='folders')})
check(not errors, errors)
errors, _ = validate_root(fixture(), items={'speld': dict(SPELD, id=None, plural='spelden')})
check(has(errors, 'a proper name has no plural'), errors)

# `echoes`: the module content group, CONTENT.variants
from taalreiziger.content_loader import ModuleContent
module = ModuleContent({'texts': {}, 'feedback': {}, 'answers': {}, 'echoes': {'echo_maat': ['Ada noteert {size}.', {'text': 'Je zegt {size}.', 'tags': ['x']}]}})
check(module.variants('echo_maat') == ('Ada noteert {size}.', {'text': 'Je zegt {size}.', 'tags': ['x']}))
check(echo.variants_of(list(module.variants('echo_maat'))) == ['Ada noteert {size}.', 'Je zegt {size}.'])
try:
    module.variants('echo_ontbreekt')
    check(False)
except KeyError:
    check(True)
check(echo.fill('Ada noteert {size}.', None, None, {'size': 'groot'}) == 'Ada noteert groot.')
check(echo.fill('Ada noteert {size}.', None, None, {}) is None)                          # an undeclared or missing field drops the variant
GOOD = {'module': 'x', 'texts': {}, 'feedback': {}, 'answers': {},
        'echoes': {'echo_maat': ['Ada noteert {size} op de lijst.', 'Je hebt {item} voor {person} gemeten, op {hour}.'],
                   'reaction_klaar': ['{Person} leest het door: “Dat klopt.”', '{Person} knikt: “{p:Goed gedaan|Dank u}.”']},
        'echo_fields': {'echo_maat': ['size', 'hour']}}
errors, _ = validate_root(fixture(), modules={'x.json': GOOD})
check(not errors, errors)


def echoes_bad(change, text):
    record = copy.deepcopy(GOOD)
    change(record)
    errors, _ = validate_root(fixture(), modules={'x.json': record})
    check(has(errors, text), text, errors)


echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert {onzin}.'), 'unknown field {onzin}')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert {hoogte}.'), 'unknown field {hoogte}')          # not declared
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert {size:woord}.'), 'takes no argument')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt {size}: “Goed.”'), 'unknown field {size}')   # declared for echo_maat only
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert het. Daarna sluit ze het boek.'), 'one sentence')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert het'), 'ends with a period')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert het ' + 'woord ' * 30 + 'op.'), 'characters after filling (limit 120)')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt: “' + 'Dat klopt wel ' * 12 + '.”'), 'limit 160')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt: “Dank u wel.”'), 'bare address form')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt: “Dank je wel.”'), 'bare address form')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt: “Jouw werk.”'), 'bare address form')
echoes_bad(lambda r: r['echoes']['echo_maat'].append({'text': 'Ada noteert het.', 'tags': 'x'}), 'tags must be a list of strings')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append({'text': '{Person} knikt: “Goed.”', 'tags': [1]}), 'tags must be a list of strings')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Je betaalt 3 koperstukken.'), 'money in the text')
echoes_bad(lambda r: r['echoes']['reaction_klaar'].append('{Person} zegt: “Dat kost {price}.”'), 'field {price} is not available here')
echoes_bad(lambda r: r['echoes']['echo_maat'].append(3), 'not a usable variant')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Ada noteert {size} op de lijst.'), 'same text as #1')
echoes_bad(lambda r: r['echoes'].update(echo_leeg=[]), 'non-empty list')
echoes_bad(lambda r: r['echoes'].update(echo_vorm='Ada schrijft.'), 'non-empty list')
echoes_bad(lambda r: r['echoes'].update(antwoord=['Ada schrijft.']), 'starts with echo_ or reaction_')
echoes_bad(lambda r: r.update(echoes=['a']), 'echoes must be an object')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('{Item} {n:ligt|liggen} {item_een}.'), 'ambiguous agreement')
echoes_bad(lambda r: r['echoes']['echo_maat'].append('Je gaf {person} {item} voor {count}.'), 'field {count} is not available here')

# the module validator: `echoes` and `echo_fields` are accepted; CONTENT.variants keys must match the content
from tools import validate_content as vc
with TemporaryDirectory() as folder:
    folder = Path(folder)
    code = folder / 'x.py'
    content = folder / 'x.json'
    code.write_text("from taalreiziger.content_loader import load_content\nCONTENT = load_content(__name__)\n"
                    "def run():\n    return CONTENT.variants('echo_maat'), CONTENT.variants('reaction_klaar'), CONTENT.text('titel')\n", encoding='utf-8')
    record = {**GOOD, 'texts': {'titel': 'Een titel'}}
    content.write_text(json.dumps(record), encoding='utf-8')
    vc.validate_module(content, code, set(), {'quests': {}}, set())              # accepted
    for change, text in ((lambda r: r['echoes'].pop('reaction_klaar'), 'missing or unused keys'),
                         (lambda r: r['echoes'].update(echo_extra=['Ada schrijft.']), 'missing or unused keys'),
                         (lambda r: r['echo_fields'].update(echo_nergens=['a']), 'echo_fields'),
                         (lambda r: r['echo_fields'].update(echo_maat=['not valid']), 'echo_fields'),
                         (lambda r: r.update(echoes=[]), 'expected objects')):
        broken = copy.deepcopy(record)
        change(broken)
        content.write_text(json.dumps(broken), encoding='utf-8')
        try:
            vc.validate_module(content, code, set(), {'quests': {}}, set())
            check(False, text)
        except ValueError as error:
            check(text in str(error), text, str(error))
    code.write_text("from taalreiziger.content_loader import load_content\nCONTENT = load_content(__name__)\n"
                    "def run(key):\n    return CONTENT.variants(key)\n", encoding='utf-8')
    content.write_text(json.dumps(record), encoding='utf-8')
    try:
        vc.validate_module(content, code, set(), {'quests': {}}, set())
        check(False)
    except ValueError as error:
        check('literal content key' in str(error), str(error))

PATCH.stop()
TEMP.cleanup()
print(f'test_echo: {CHECKS} checks passed')
