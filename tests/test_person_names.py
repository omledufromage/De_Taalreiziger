"""Person titles in running text (TODO 19, step 1; src/taalreiziger/language/person_names.py).

The helper: a known title lower-cased mid-sentence, a single word, npc_short_name first, surname particles and
unknown leading words untouched. Call sites: natural_commands (`vraag`, `geef`, name lists, the receiver) and
narrative_cases (the quest-giver in a hint). The report-only validator scans.
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from taalreiziger import terminal  # noqa: E402
from taalreiziger.engine import echo, natural_commands as natural  # noqa: E402
from taalreiziger.language import person_names as pn  # noqa: E402
from taalreiziger.quests import narrative_cases  # noqa: E402
import validate_content as vc  # noqa: E402

TITLES = frozenset({'mevrouw', 'archivaris', 'bewaker'})

# --- the helper ------------------------------------------------------------------------------------------------
assert pn.mid_sentence('Mevrouw Peeters', TITLES) == 'mevrouw Peeters'
assert pn.mid_sentence('Archivaris Ivo', TITLES) == 'archivaris Ivo'
assert pn.mid_sentence('MEVROUW Peeters', TITLES) == 'mevrouw Peeters'           # any capitalisation of the title
assert pn.mid_sentence('Ivo', TITLES) == 'Ivo'                                   # single word: as is
assert pn.mid_sentence('Bewaker', TITLES) == 'Bewaker'                           # a one-word name is never lowered
assert pn.mid_sentence('Fien Peeters', TITLES, short='Fien') == 'Fien'           # npc_short_name wins
assert pn.mid_sentence('Mevrouw Peeters', TITLES, short='Peeters') == 'Peeters'
assert pn.mid_sentence('Thomas De Smet', TITLES) == 'Thomas De Smet'             # particles keep their capitals
assert pn.mid_sentence('Robin Van Dijk', TITLES) == 'Robin Van Dijk'
assert pn.mid_sentence('Mevrouw Van Dijk', TITLES) == 'mevrouw Van Dijk'
assert pn.mid_sentence('De Smet', TITLES) == 'De Smet' and pn.mid_sentence('Van Dijk', TITLES) == 'Van Dijk'
assert pn.mid_sentence('Lotte Peeters', TITLES) == 'Lotte Peeters'        # unknown leading word: untouched
assert pn.lower_title('Lotte Peeters', TITLES) is None                        # ... and echo hears "unknown"
assert pn.lower_title('', TITLES) is None and pn.mid_sentence('', TITLES) == '' and pn.mid_sentence(None, TITLES) == ''
assert pn.mid_sentence_list(['Bewaker Joren', 'Ivo'], TITLES) == ['bewaker Joren', 'Ivo']
# the shared list is the one in echo.json, and echo uses the same helper
assert 'mevrouw' in pn.person_titles()
assert echo.Person({'npc': 'Mevrouw Peeters'}).person() == 'mevrouw Peeters'
assert echo.Person({'npc': 'Mevrouw Peeters'}).Person() == 'Mevrouw Peeters'
assert echo.Person({'npc': 'Lotte Peeters'}).person() is None
echo.use_content({'person_titles': []})
try:
    assert pn.mid_sentence('Mevrouw Peeters') == 'Mevrouw Peeters'               # follows the (test) override
finally:
    echo.use_content(None)

# --- call site: natural_commands -----------------------------------------------------------------------------
crowd = [{'npc': 'Bewaker Joren', 'dialogue': 'Hoi.'}, {'npc': 'Mevrouw Peeters', 'dialogue': 'Dag.'},
         {'npc': 'Thomas De Smet', 'dialogue': 'Hm.'}]
assert natural.names_of(crowd) == natural.join_names(['bewaker Joren', 'mevrouw Peeters', 'Thomas De Smet'])
# no short name outside echo: title + name; a list after a colon (TAAL1-1) is lower case too
fien = {'npc': 'Bibliothecaris Fien', 'npc_short_name': 'Fien'}
assert natural.names_of([fien, crowd[1]]) == natural.join_names(['bibliothecaris Fien', 'mevrouw Peeters'])
assert natural.names_of([{'npc': 'Bakker Jan'}, {'npc': 'Bakker Piet'}], True) == 'bakker Jan of bakker Piet'
# two-word titles
TWO = TITLES | {'hoge maarschalk'}
assert pn.mid_sentence('Hoge Maarschalk Methrammar Aerasumé', TWO) == 'hoge maarschalk Methrammar Aerasumé'
assert pn.lower_title('HOGE maarschalk Methrammar', TWO) == 'hoge maarschalk Methrammar'
assert pn.mid_sentence('Hoge Maarschalk', TWO) == 'Hoge Maarschalk'              # no name after it: a plain name
assert pn.mid_sentence('Hoge Raad Jan', TWO) == 'Hoge Raad Jan'                  # only the pair is a title
assert pn.mid_sentence('Mevrouw Hoge Peeters', TWO) == 'mevrouw Hoge Peeters'    # one-word title still works
assert pn.mid_sentence('Maarschalk Hoge Jan', TWO | {'maarschalk'}) == 'maarschalk Hoge Jan'
echo.use_content({'person_titles': ['hoge maarschalk']})
try:
    assert pn.mid_sentence('Hoge Maarschalk Methrammar') == 'hoge maarschalk Methrammar'
    assert echo.Person({'npc': 'Hoge Maarschalk Methrammar'}).person() == 'hoge maarschalk Methrammar'
finally:
    echo.use_content(None)

message = natural.CONTENT.text


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(command), command
    return out.getvalue().strip()


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    save = terminal.fresh()
    save['room'] = 'r0_0_0'
    terminal.persist('titles', save)
    game = terminal.Game('titles')
    with patch.object(terminal.Game, 'people', lambda self, room: crowd):
        assert run(game, 'vraag joren') == message('ask_topic', name='bewaker Joren')
        assert run(game, 'geef joren') == message('give_what', name='bewaker Joren')
        assert run(game, 'vraag thomas') == message('ask_topic', name='Thomas De Smet')
        short = [{'npc': 'Bibliothecaris Fien', 'npc_short_name': 'Fien', 'dialogue': '.'}]
        with patch.object(terminal.Game, 'people', lambda self, room: short):
            assert run(game, 'vraag fien') == message('ask_topic', name='bibliothecaris Fien')
            assert run(game, 'geef fien') == message('give_what', name='bibliothecaris Fien')
        # the question that lists candidates stands after a colon: title in lower case too (TAAL1-1)
        twice = [{'npc': 'Bakker Jan', 'dialogue': '.'}, {'npc': 'Bakker Piet', 'dialogue': '.'}]
        with patch.object(terminal.Game, 'people', lambda self, room: twice):
            assert run(game, 'vraag bakker') == message('ask_person', names='bakker Jan of bakker Piet')
        # a sentence-start name stays as written
        assert run(game, 'praat met ivo').startswith('Ivo is hier niet.')
        assert 'bewaker Joren' in run(game, 'praat met ivo')

    # --- call site: room hints show the written form (TAAL1-3); typing either case still works ----------------
    shown = []
    room = dict(terminal.ROOMS['r0_0_0'], npc='Mevrouw Peeters', dialogue='Dag.')
    with patch.object(terminal.Game, 'interaction_hint', lambda self, *c: shown.extend(c) or ''), \
            patch.object(terminal.Game, 'moving_people', lambda self, r: [{'npc': 'Bewaker Joren'}]), \
            patch.object(terminal.Game, 'room', room):
        with redirect_stdout(StringIO()):
            game.look()
    assert 'praat bewaker Joren' in shown and 'praat mevrouw Peeters' in shown, shown
    assert not any(h in shown for h in ('praat bewaker joren', 'praat mevrouw peeters')), shown
    for typed_cmd in ('praat mevrouw Peeters', 'praat mevrouw peeters', 'praat Mevrouw Peeters'):
        with patch.object(terminal.Game, 'people', lambda self, r: crowd):
            reply = run(game, typed_cmd)
        assert reply.startswith('Mevrouw Peeters:') or 'Dag.' in reply, (typed_cmd, reply)

    # --- call site: narrative_cases (the quest-giver in a hint, mid-sentence) -----------------------------------
    cases = deepcopy(narrative_cases.CASES)
    cases['verdwijning']['npc'] = 'Archivaris Ivo'
    with patch.object(narrative_cases, 'CASES', cases):
        out = StringIO()
        with redirect_stdout(out):
            narrative_cases.info(game, 'verdwijning')
        text = out.getvalue()
        assert narrative_cases.CONTENT.text('info_print_12_message', value='archivaris Ivo') in text, text
        assert 'Archivaris Ivo' not in text

# --- the validator scans (report only) ------------------------------------------------------------------------
titles = {'mevrouw', 'archivaris'}
scan = vc.capitalised_titles_mid_sentence
assert scan('Ga naar Mevrouw Peeters en vraag.', titles) == ['Mevrouw Peeters']
assert scan('Zie Mevrouw Peeters', titles) == ['Mevrouw Peeters']
assert scan('Mevrouw Peeters is hier.', titles) == []                            # string start
assert scan('Dag. Mevrouw Peeters is hier.', titles) == []                       # after a full stop
assert scan('Wie? Archivaris Ivo.', titles) == []
assert scan('Let op: Mevrouw Peeters wacht.', titles) == []                      # after a colon
assert scan('Hij zegt: “Mevrouw Peeters wacht.”', titles) == []                  # after an opening quote
assert scan('Zij zegt “Dag.” Mevrouw Peeters lacht.', titles) == []              # after a closed sentence in quotes
assert scan('Praat met mevrouw Peeters.', titles) == []                          # already lower case
assert scan('Praat met Mevrouw peeters.', titles) == []                          # no capitalised name follows
assert scan('Ga naar Hoge Maarschalk Jan.', titles | {'hoge maarschalk'}) == ['Hoge Maarschalk Jan']
assert scan('Ga naar Mevrouw De Smet.', titles) == ['Mevrouw De Smet']          # CR1-4: the whole name is shown
assert scan('Ga naar Mevrouw Van Der Elst en dan.', titles) == ['Mevrouw Van Der Elst']
assert scan('Ga naar Archivaris Ivo Peeters.', titles) == ['Archivaris Ivo Peeters']
assert scan('Ga naar de Hoge Maarschalk.', titles | {'hoge maarschalk'}) == []   # CR3-1: no name after the pair
assert scan('Ga naar de Hoge Maarschalk en Jan.', titles | {'hoge maarschalk'}) == []
leading, typed = vc.title_reports()
assert leading and 'first word is not in person_titles' in leading[0] and typed and 'mid-sentence' in typed[0]
print('test_person_names: ok')

# --- whitespace (CR3-2) ----------------------------------------------------------------------------------------
assert pn.mid_sentence('Hoge  Maarschalk Methrammar', TWO) == 'hoge  maarschalk Methrammar'   # double space: still a title
assert pn.mid_sentence('Mevrouw  Peeters', TITLES) == 'mevrouw  Peeters'
assert pn.mid_sentence(' Mevrouw Peeters', TITLES) == ' mevrouw Peeters'
assert pn.mid_sentence('Hoge   Maarschalk', TWO) == 'Hoge   Maarschalk'
