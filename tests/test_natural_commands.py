"""Natural command forms in every room (TODO items 11 and 12; src/taalreiziger/engine/natural_commands.py).

Covered: `lees <ding>` (fixtures, room object, carried item, crate desk before and after acceptance),
`praat [met] <persoon>`, `praat|vraag <persoon> over|naar <onderwerp>` with name, role, article, capitals and
trailing punctuation; the two-match question; the absent person and the person who has nothing to say; `geef`
with a pending delivery hand-in, with a carried item (polite refusal, nothing moves), without the item, with an
absent person; bare `praat over <onderwerp>` (the IndexError of TODO 11); and that forms that worked before
(`praat ivo over groepsbezoek`, `geef inspectielamp terug`, `praat ilse over het sein`) still work.
Messages are read through natural_commands.CONTENT.text, so the test does not depend on
the Dutch once the writer adds them.
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger import terminal  # noqa: E402
from taalreiziger.engine import carried_items, natural_commands as natural  # noqa: E402
from taalreiziger.quests import crate_inquiry, museum_visit as museum, narrative_cases, quest_system  # noqa: E402

SQUARE, COURT, HALL, GALLERY = 'r0_0_0', 'fd_wd_knowledge_court', 'fd_wd_museum', 'fd_wd_memorial_gallery'
DESK, FIEN = 'crate_wd_desk', 'fd_nw_guild'
message = natural.CONTENT.text
# The generic message of an unknown or absent person, read from the content (first sentence, without {names}).
ABSENT = terminal.CONTENT.text('run_print_44_message', names='').split('. ')[0] + '.'
assert ABSENT.startswith('Die persoon') and '{' not in ABSENT, ABSENT
UNKNOWN = 'Onbekend commando'


def run(game, command):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(command), command
    return out.getvalue()


def game_at(slot, room, **changes):
    save = terminal.fresh()
    save['room'] = room
    save.update(changes)
    terminal.persist(slot, save)
    return terminal.Game(slot)


def at(game, room):
    game.s['room'] = room
    return game


with TemporaryDirectory() as tmp, patch.multiple(terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups'):
    # --- lees: the same as onderzoek, wherever the object is, with article, capitals and punctuation -------
    game = game_at('lees', SQUARE)
    expected = run(game, 'onderzoek wegwijzer')
    assert expected.strip() and UNKNOWN not in expected
    for command in ('lees wegwijzer', 'lees de wegwijzer', 'Lees De Wegwijzer!', 'lees de wegwijzer.', 'lees  wegwijzer?'):
        assert run(game, command) == expected, command
    assert run(game, 'bekijk wegwijzer') == expected
    book = run(game, 'onderzoek notitieboekje')
    assert run(game, 'lees het notitieboekje') == book and UNKNOWN not in book
    # Carried item: read it as `bekijk` would.
    run(game, 'neem notitieboekje')
    assert run(game, 'lees notitieboekje') == run(game, 'bekijk notitieboekje') != ''
    for room, thing in ((COURT, 'wegwijzer'), (HALL, 'museumplattegrond'), (GALLERY, 'tijdlijn')):
        at(game, room)
        text = run(game, 'onderzoek ' + thing)
        assert text.strip() and UNKNOWN not in text, thing
        assert run(game, 'lees ' + thing) == text and run(game, 'lees de ' + thing) == text, (room, thing)
    # An object that is not here: the existing answer, never "Onbekend commando"; no action at a distance.
    at(game, SQUARE)
    far = run(game, 'lees museumplattegrond')
    assert far == run(game, 'onderzoek museumplattegrond') and UNKNOWN not in far
    assert run(game, 'lees').strip() == message('read_what')  # bare `lees` and `lees .` (CR1-2): the hint, never the inventory
    assert run(game, 'lees .').strip() == run(game, 'lees ?').strip() == message('read_what')

    # --- crate desk, before and after acceptance (CR1-2) ---------------------------------------------------
    source = crate_inquiry.SOURCES['klacht']
    game = game_at('crate', DESK)
    before = run(game, 'lees het bericht uit triboar')
    assert source.text in before and UNKNOWN not in before
    game.s['acceptedQuests'] = [crate_inquiry.STAGES[0].KEY]
    game.s['trackedQuest'] = crate_inquiry.STAGES[0].KEY
    game.save()
    for command in ('lees het bericht uit triboar', 'lees bericht uit triboar', 'Lees het bericht uit Triboar.',
                    'onderzoek het bericht uit triboar'):
        after = run(game, command)
        assert source.text in after and UNKNOWN not in after, command
    game = terminal.Game('crate')  # reload: the forms do not depend on anything unsaved
    assert source.text in run(game, 'lees het bericht uit triboar')

    # --- praat met <persoon>: name, role, article; every room -----------------------------------------------
    game = game_at('talk', SQUARE)
    plain = run(game, 'praat mevrouw peeters')
    assert 'Goedemorgen' in plain and ABSENT not in plain
    for command in ('praat met mevrouw peeters', 'praat met peeters', 'Praat Met Peeters!', 'spreek met mevrouw peeters.',
                    'praat met de peeters'):
        assert run(game, command) == plain, command
    for room, command, said in ((COURT, 'praat met nora', 'Nora'), (COURT, 'praat met de wegwijzer nora', ''),
                                (HALL, 'praat met ada', 'Ada'), (HALL, 'praat met de conservator', 'Ada'),
                                (HALL, 'praat met conservator ada', 'Ada'),
                                (GALLERY, 'praat met ivo', 'Ivo'), (GALLERY, 'praat met archivaris ivo', 'Ivo'),
                                (GALLERY, 'praat met de archivaris', 'Ivo'), (FIEN, 'praat met fien', 'Fien'),
                                (FIEN, 'praat met de bibliothecaris', 'Fien')):
        at(game, room)
        text = run(game, command)
        if said:
            assert said in text and ABSENT not in text and UNKNOWN not in text and '[TEXT NEEDED' not in text, (room, command, text)
        else:
            assert not text.startswith('[TEXT NEEDED'), (command, text)  # the role-word form may be absent; see below
        assert text == run(game, command.replace('praat met', 'praat')), command

    # --- praat/vraag <persoon> over|naar <onderwerp> ---------------------------------------------------------
    game = game_at('topic', GALLERY, acceptedQuests=[museum.KEY], trackedQuest=museum.KEY)
    request = museum.REQUESTS  # filled in once the scenario is drawn
    state = game.s['foundation'].setdefault('museum_visit', {})
    state['scenario'] = 's1'
    game.save()
    for command in ('praat ivo over groepsbezoek', 'praat met ivo over groepsbezoek', 'praat met archivaris ivo over het groepsbezoek.',
                    'vraag ivo naar de groepsbezoeken', 'vraag ivo over groepsbezoek', 'Vraag Archivaris Ivo Naar Het Groepsbezoek?',
                    'praat met de archivaris over groepsbezoek', 'spreek ivo over het groepsbezoek'):
        museum.state(game.s).pop('request', None)
        assert run(game, command).strip() == request['s1'], command
        assert museum.state(game.s)['request'] is True
    # Unknown topic: the person is here and says so (rule 4); not the false "staat hier niet".
    nothing = message('talk_nothing_about', name='Archivaris Ivo', topic='het weer')
    for command in ('praat ivo over het weer', 'praat met archivaris ivo over het weer.', 'vraag ivo naar het weer',
                    'vraag ivo over het weer'):
        text = run(game, command)
        assert text.strip() == nothing and ABSENT not in text, (command, text)
    # The museum's own topic is kept for the person it belongs to and refused for others.
    assert request['s1'] not in run(game, 'praat ada over groepsbezoek')
    assert request['s1'] not in run(game, 'vraag naar groepsbezoek')
    # Another quest's topic in another room: the telling source in the hall (museum_counts).
    for room in (SQUARE, COURT, HALL, FIEN):
        at(game, room)
        names = [p['npc'] for p in natural.present_people(game)]
        speaker = names[0]
        text = run(game, 'praat met ' + speaker.lower() + ' over iets onbekends')
        assert text.strip() == message('talk_nothing_about', name=speaker, topic='iets onbekends'), (room, text)
        assert ABSENT not in text and UNKNOWN not in text

    # --- absent person: names them, honestly -----------------------------------------------------------------
    at(game, SQUARE)
    for command in ('praat met ivo', 'praat ivo', 'praat met archivaris ivo over de telling.', 'vraag ivo naar de groepen',
                    'praat met Ivo over de telling'):
        text = run(game, command)
        assert text.strip() == message('talk_absent_company', name='Ivo' if 'archivaris' not in command else 'Archivaris Ivo',
                                       names='mevrouw Peeters'), (command, text)
        assert ABSENT not in text and UNKNOWN not in text
    # Nobody is here at all.
    empty = next(key for key, room in terminal.ROOMS.items() if not room['npc'] and key.startswith('fd_wd_'))
    at(game, empty)
    assert run(game, 'praat met ivo').strip() == message('talk_absent', name='Ivo')

    # --- two matches: ask which one is meant ----------------------------------------------------------------
    at(game, SQUARE)
    twins = [{'npc': 'Bakker Jan'}, {'npc': 'Bakker Piet', 'dialogue': 'Brood!'}]
    with patch.object(terminal.Game, 'people', lambda self, room: twins):
        ask = message('ask_person', names=message('names_or', first='bakker Jan', last='bakker Piet'))
        for command in ('praat met bakker', 'praat met de bakker over brood', 'vraag bakker naar brood', 'geef brood aan bakker'):
            assert run(game, command).strip() == ask, command
        # A full name is not ambiguous.
        assert natural.find_people(game, 'bakker jan') == [twins[0]]
    # Two objects: a room fixture and a carried item with the same name.
    # The same label twice is one thing, not a question that cannot be answered (TAAL1-10).
    fake = carried_items.Entry('x_wegwijzer', 'x_wegwijzer', 'de wegwijzer')
    with patch.object(natural, 'carried_matches', lambda g, name: [fake] if name == 'wegwijzer' else []):
        assert 'Welk voorwerp' not in run(game, 'lees wegwijzer') and UNKNOWN not in run(game, 'lees wegwijzer')

    # --- TODO 11: `praat over <onderwerp>` without a person ------------------------------------------------
    case_room = next(iter(narrative_cases.CASES.values()))['clues'][0]['id']
    for room in (SQUARE, case_room):
        at(game, room)
        for command in ('praat over de telling', 'spreek over iets', 'praat over', 'vraag naar de telling'):
            text = run(game, command)
            assert 'Traceback' not in text and text.strip(), (room, command)
        names = natural.names_of(natural.present_people(game))
        if names:
            assert run(game, 'praat over de telling').strip() == message('talk_who', names=names)
    at(game, empty)
    run(game, 'praat over de telling')
    # A case room: the interview still answers its own person and topic, now also by role and with `met`.
    case = next(iter(narrative_cases.CASES.values()))
    clue = case['clues'][0]
    at(game, clue['id'])
    game.s['foundation'].setdefault(narrative_cases.STATE_KEY if hasattr(narrative_cases, 'STATE_KEY') else 'cases', {})
    first = run(game, f"praat {clue['npc'].lower()} over {clue['topic']}")
    assert run(game, f"praat met {clue['npc'].lower()} over {clue['topic']}") == first
    assert run(game, f"praat met {clue['npc'].split()[0].lower()} over {clue['topic']}") == first

    # --- geef -------------------------------------------------------------------------------------------------
    game = game_at('give', SQUARE)
    run(game, 'neem notitieboekje')
    before = deepcopy(game.s)
    refusal = message('give_refused', name='Mevrouw Peeters', item='het notitieboekje')
    for command in ('geef notitieboekje aan mevrouw peeters', 'geef het notitieboekje aan peeters', 'Geef notitieboekje aan Peeters.',
                    'geef peeters het notitieboekje', 'geef mevrouw peeters notitieboekje', 'geef de peeters notitieboekje'):
        assert run(game, command).strip() == refusal, command
        assert game.s == before and natural.carried_matches(game, 'notitieboekje'), command
    assert run(game, 'geef brood aan peeters').strip() == message('give_no_item', item='brood')
    assert run(game, 'geef peeters brood').strip() == message('give_no_item', item='brood')
    assert run(game, 'geef notitieboekje aan ivo').strip() == message(
        'talk_absent_company', name='Ivo', names='mevrouw Peeters')
    hint = run(game, 'geef')
    assert hint.strip() and 'TEXT NEEDED' not in hint
    assert run(game, 'geef notitieboekje').strip() == message('give_who', item='notitieboekje')  # a thing, no person
    assert game.s == before
    # The reloaded save is identical (nothing was written).
    assert terminal.Game('give').s['inventory'] == before['inventory']

    # Pending delivery hand-in: runs `opdracht afleveren fien` when item and person match and the person is here.
    def delivery(slot, room):
        save = terminal.fresh()
        save['room'] = room
        found = save['foundation']
        found['quest_state'] = 'delivery'
        found['journeys'] = [{'from': 'fd_wd_stop', 'to': 'fd_nw_stop', 'kind': 'gewone', 'contract_delivery': True}]
        terminal.persist(slot, save)
        return terminal.Game(slot)

    for number, command in enumerate(('geef pakket aan fien', 'geef het pakket aan bibliothecaris fien',
                                      'Geef Fien het pakket.', 'geef de bibliothecaris pakket')):
        game = delivery(f'hand{number}', FIEN)
        coins = purse.purse_value(game.s['foundation'])
        text = run(game, command)
        assert game.s['foundation']['quest_state'] == 'complete' and purse.purse_value(game.s['foundation']) > coins, (command, text)
        assert terminal.Game(f'hand{number}').s['foundation']['quest_state'] == 'complete'
    other = delivery('hand_other', FIEN)
    assert run(other, 'opdracht afleveren fien') == run(delivery('hand_same', FIEN), 'geef pakket aan fien')
    # Not at the receiver: no action at a distance; the person is named.
    far = delivery('hand_far', SQUARE)
    assert run(far, 'geef pakket aan fien').strip() == message('talk_absent_company', name='Fien', names='mevrouw Peeters')
    assert far.s['foundation']['quest_state'] == 'delivery'
    # Without a pending delivery the parcel is just something the player does not carry.
    idle = game_at('hand_idle', FIEN)
    assert run(idle, 'geef pakket aan fien').strip() == message('give_no_item', item='pakket')
    assert idle.s['foundation']['quest_state'] == 'not_started'
    # Existing `geef` form of another feature is untouched (the tool loan is tested in test_adbar_tool_loan).


    # --- round 1 fixes ----------------------------------------------------------------------------------------
    # TAAL1-1: a choice is joined with `of`, an enumeration with `en`; the same label once.
    assert natural.join_names(['A'], True) == 'A'
    assert natural.join_names(['A', 'B'], True) == message('names_or', first='A', last='B')
    assert natural.join_names(['A', 'B', 'C']) == message('names_and', first='A, B', last='C')
    assert natural.join_names(['A', 'B', 'A'], True) == natural.join_names(['A', 'B'], True)
    crowd = [{'npc': 'Bewaker Joren', 'dialogue': 'Hoi.'}, {'npc': 'Mandendrager Marrit', 'dialogue': 'Dag.'},
             {'npc': 'Bakker Jan', 'dialogue': 'Brood.'}]
    game = game_at('r1', SQUARE)
    with patch.object(terminal.Game, 'people', lambda self, room: crowd):
        two = message('names_and', first='bewaker Joren, mandendrager Marrit', last='bakker Jan')
        assert run(game, 'praat met ivo').strip() == message('talk_absent_company', name='Ivo', names=two)
        assert run(game, 'praat over de telling').strip() == message('talk_who', names=two)
        assert run(game, 'praat met').strip() == message('talk_who', names=two)           # CR1-3, PT1-2
        assert run(game, 'vraag').strip() == message('ask_who', names=two)
        assert run(game, 'vraag joren').strip() == message('ask_topic', name='bewaker Joren')
        assert run(game, 'vraag de bakker').strip() == message('ask_topic', name='bakker Jan')
        assert run(game, 'Vraag marrit?').strip() == message('ask_topic', name='mandendrager Marrit')
        for command in ('praat met de', 'praat met niemand', 'praat met een', 'praat met aan', 'spreek met het'):
            assert run(game, command).strip() == message('talk_who', names=two), command
        assert run(game, 'praat met joren en marrit').strip() == message('talk_one_at_a_time')
        assert run(game, 'praat met ivo en ada').strip() == message('talk_one_at_a_time')
        # PT1-4/TAAL1-2: an article, a preposition or nothing is never a person or an item.
        for command in ('geef de pen', 'geef pen'):
            assert run(game, command).strip() == message('give_who', item=command.removeprefix('geef ')), command
        assert run(game, 'geef notitieboekje aan').strip() == message('give_who', item='notitieboekje')
        assert run(game, 'geef notitieboekje aan de').strip() == message('give_who', item='notitieboekje')
        assert run(game, 'geef aan joren').strip() == message('give_what', name='bewaker Joren')
        assert run(game, 'geef joren').strip() == message('give_what', name='bewaker Joren')
        assert run(game, 'geef joren de').strip() == message('give_what', name='bewaker Joren')
        assert run(game, 'geef aan ivo').strip() == message('talk_absent_company', name='Ivo', names=two)
        assert run(game, 'geef ivo pen').strip() == message('talk_absent_company', name='Ivo', names=two)
        assert run(game, 'geef aan') == run(game, 'geef')  # nothing at all: the same question as bare geef
        for command in ('geef de pen', 'geef aan joren', 'geef joren'):
            assert 'Aan is' not in run(game, command) and 'De is' not in run(game, command)
    # CR1-4/PT1-1: the parcel, while a delivery is active, is never "not carried".
    other = {'npc': 'Handelaarster Ilse', 'dialogue': 'Hallo.'}
    game = delivery('r1_parcel', FIEN)
    fien = next(p for p in natural.present_people(game) if 'Fien' in p['npc'])
    receiver = natural.person_names.mid_sentence(fien['npc'])
    with patch.object(terminal.Game, 'people', lambda self, room: [fien, other]):
        for command in ('geef pakket aan ilse', 'geef het pakket aan handelaarster ilse', 'geef ilse het pakket'):
            assert run(game, command).strip() == message('give_not_receiver', name='Handelaarster Ilse', receiver=receiver), command
            assert game.s['foundation']['quest_state'] == 'delivery'
    with patch.object(terminal.Game, 'people', lambda self, room: [other]):  # the receiver is not here
        assert run(game, 'geef pakket aan fien').strip() == message('talk_absent_company', name=receiver if False else 'Fien', names='handelaarster Ilse')
    # TAAL1-3/PT1-5: how a person who is not here is written back.
    game = game_at('r1_names', SQUARE)
    def absent(command):
        return run(game, command).strip()
    def shows(name):
        return message('talk_absent_company', name=name, names='mevrouw Peeters')
    assert absent('praat met de bakker') == shows('De bakker')
    assert absent('praat met thomas de smet') == shows('Thomas De Smet')
    assert absent('praat met Thomas De Smet.') == shows('Thomas De Smet')
    assert absent('praat met de smet') == shows('De Smet')
    assert absent('praat met van dijk') == shows('Van Dijk')                       # Professor Van Dijk is in the data
    assert absent('praat met van berg') == shows('Van berg')                        # not in the data: as typed
    assert absent('praat met ivo') == shows('Ivo')
    assert absent('praat met coördinator evi') == shows('Coördinator Evi')
    assert absent('praat met evi') == shows('Evi')
    assert absent('praat met zoë') == shows('Zoë')                                  # not in the data: as typed
    assert absent('praat met aïda') == shows('Aïda')                                # in the data
    assert absent('geef pen aan thomas de smet') == shows('Thomas De Smet')
    # TAAL1-6: a thing that is here is not a person.
    assert absent('praat met notitieboekje') == message('talk_object', thing='het notitieboekje')
    assert absent('praat met het notitieboekje') == message('talk_object', thing='het notitieboekje')
    assert absent('praat met notitieboek') == shows('Notitieboek')                 # not a word of the object's name
    assert 'Fontein' not in absent('praat met notitieboekje')
    # Diacritics in names of people who are here.
    evi = next(r for r in terminal.ROOMS.values() if r['npc'] == 'Coördinator Evi')['id']
    at(game, evi)
    spoken = run(game, 'praat coördinator evi')
    for command in ('praat met coordinator evi'.replace('coordinator', 'coördinator'), 'praat met Evi', 'praat met de coördinator'):
        assert run(game, command) == spoken, command
    assert ABSENT not in spoken and UNKNOWN not in spoken and spoken.strip()
    aida = next(r for r in terminal.ROOMS.values() if r['npc'] == 'Werkplaatsbeheerster Aïda')['id']
    at(game, aida)
    assert ABSENT not in run(game, 'praat met aïda') and run(game, 'praat met aïda') == run(game, 'praat aïda')
    assert run(game, 'vraag aïda').strip() == message('ask_topic', name='werkplaatsbeheerster Aïda')
    # CR1-1: a quest is under way: the refusal is followed by the old hint about handing in.
    game = game_at('r1_quest', SQUARE, acceptedQuests=[museum.KEY], trackedQuest=museum.KEY)
    run(game, 'neem notitieboekje')
    text = run(game, 'geef notitieboekje aan peeters')
    assert text.startswith(message('give_refused', name='Mevrouw Peeters', item='het notitieboekje')), text
    assert terminal.CONTENT.text('run_print_25') in text
    plain = game_at('r1_noquest', SQUARE)
    run(plain, 'neem notitieboekje')
    assert terminal.CONTENT.text('run_print_25') not in run(plain, 'geef notitieboekje aan peeters')
    # CR2-2: a finished quest no longer brings the hint back (acceptedQuests never shrinks).
    with patch.object(quest_system, 'done', lambda save, qid: True):
        assert terminal.CONTENT.text('run_print_25') not in run(game, 'geef notitieboekje aan peeters')
    assert natural.unfinished_quest(game) and not natural.unfinished_quest(plain)
    # TAAL2-1: bare `geef` asks what and to whom (CR1-5: no fallback any more).
    written = natural.CONTENT.text('give_usage')
    assert run(plain, 'geef').strip() == run(plain, 'geef .').strip() == written
    usage = 'test usage line'
    with patch.dict(natural.CONTENT.record['texts'], {'give_usage': usage}):
        assert run(plain, 'geef').strip() == run(plain, 'geef .').strip() == run(plain, 'geef ?').strip() == usage
        assert terminal.CONTENT.text('run_print_25') not in run(game, 'geef')
        assert run(plain, 'geef notitieboekje aan peeters').strip() != usage  # other forms unchanged
    # CR2-3: `onderzoek .` has no object: the same hint as `lees .`, not the character sheet.
    for command in ('onderzoek .', 'bekijk !', 'onderzoek ?'):
        assert run(plain, command).strip() == message('read_what'), command
    # CR2-1: a compound ending needs 5 letters and a head of 4: no false friends, real compounds stay.
    for typed, word, expected in (('raam', 'kraam', False), ('tekening', 'aantekening', False), ('lage', 'etalage', False),
                                  ('vraag', 'aanvraag', False), ('omslag', 'verzendomslag', True),
                                  ('plattegrond', 'museumplattegrond', True), ('bord', 'bezoekbord', False),
                                  ('bericht', 'doorgangsbericht', True), ('raam', 'raam', True)):
        assert natural.word_run(typed, 'de ' + word) is expected, (typed, word)
    card = {'id': 'x_card', 'nl': 'de afspraakkaart voor de kraam', 'slot': 'voorwerp', 'collectible': False}
    with patch.dict(terminal.ROOMS, {SQUARE: dict(terminal.ROOMS[SQUARE], items=[card])}):
        game2 = game_at('r2_raam', SQUARE)
        for command in ('onderzoek raam', 'lees raam'):
            # `raam` is not a compound ending (kraam), but the one object that ends in it gets a question, no action
            assert run(game2, command).strip() == natural.CONTENT.text(
                'did_you_mean', object=card['nl']), command
        assert run(game2, 'lees afspraakkaart').strip() and UNKNOWN not in run(game2, 'lees afspraakkaart')
    # CR1-2: bare `onderzoek` gives the read hint; bare `bekijk` stays the inventory shortcut
    assert run(plain, 'onderzoek').strip() == message('read_what')
    # PT1-6: asking the room's person about the thing the room offers runs that action.
    market, guild = 'fd_wd_market', 'fd_wd_guild'
    shop = game_at('r2_shop', market)
    prices = run(shop, 'prijzen')
    assert prices.strip()
    for command in ('vraag linde naar prijzen', 'praat linde over prijzen', 'vraag koopvrouw linde over de prijzen'):
        assert run(shop, command) == prices, command
    assert message('talk_nothing_about', name='Koopvrouw Linde', topic='werk') in run(shop, 'vraag linde naar werk')  # not offered here
    work = game_at('r2_work', guild)
    asked = run(work, 'vraag bas naar werk')   # the first `werk` starts the training, the second reads it again
    assert 'WERK' in asked and 'niets vertellen' not in asked and 'WERK' in run(work, 'werk')
    assert message('talk_nothing_about', name='Koerier Bas', topic='prijzen') in run(work, 'vraag bas naar prijzen')
    # PT1-3: a part of an object's name is enough; two candidates are asked; people stay people.
    game = game_at('r1_parts', DESK)
    full = run(game, 'lees het bericht uit triboar')
    for command in ('lees bericht', 'lees uit triboar', 'Lees het bericht!', 'onderzoek bericht', 'bekijk bericht'):
        assert run(game, command) == full, command
    at(game, 'crate_wd_archive')
    assert run(game, 'lees omslag') == run(game, 'lees de verzendomslag') and UNKNOWN not in run(game, 'lees omslag')
    at(game, HALL)
    assert run(game, 'lees plattegrond') == run(game, 'lees museumplattegrond')
    wild = next(r['id'] for r in terminal.ROOMS.values() if (r.get('item') or {}).get('nl', '').endswith('tak'))
    at(game, wild)
    assert run(game, 'lees tak') == run(game, 'onderzoek ' + terminal.ROOMS[wild]['item']['nl'])
    at(game, COURT)
    assert 'Nora' in run(game, 'praat wegwijzer') and run(game, 'lees wegwijzer') == run(game, 'onderzoek wegwijzer')
    assert 'Nora' not in run(game, 'lees wegwijzer')
    # Something that is not here stays "not here"; a bare `onderzoek` is untouched.
    at(game, SQUARE)
    assert run(game, 'lees zwaard').strip() == run(game, 'onderzoek zwaard').strip()
    # TAAL1-10 / CR1-7: two real objects with a part of the name in common: a question with `of`, no duplicates.
    blue = {'id': 'x_blue', 'nl': 'het blauwe boek', 'slot': 'voorwerp', 'collectible': False}
    red = {'id': 'x_red', 'nl': 'het rode boek', 'slot': 'voorwerp', 'collectible': False}
    room = dict(terminal.ROOMS[SQUARE], items=[blue, red])
    with patch.dict(terminal.ROOMS, {SQUARE: room}):
        game = game_at('r1_two', SQUARE)
        ask = message('ask_object', names=message('names_or', first='het blauwe boek', last='het rode boek'))
        assert run(game, 'lees boek').strip() == run(game, 'lees het boek').strip() == run(game, 'onderzoek boek').strip() == ask
        assert 'blauwe' in ask and run(game, 'lees blauwe boek').strip() != ask
        run(game, 'neem notitieboekje')
        assert run(game, 'lees notitieboekje').strip() != ask

    # --- speed: a form that no handler knows must not make the game slow -----------------------------------
    game = game_at('speed', GALLERY)
    started = perf_counter()
    for _ in range(5):
        run(game, 'praat met archivaris ivo over een onbekend onderwerp')
    assert perf_counter() - started < 5, 'five unknown topics took too long'

# Every key the writer's file holds is filled by the fields the code passes.
fields = {name: 'x' for name in ('name', 'names', 'topic', 'item', 'first', 'last', 'receiver', 'thing')}
for key in ('talk_absent', 'talk_absent_company', 'talk_who', 'talk_nothing_about', 'ask_person', 'ask_object',
            'give_refused', 'give_no_item', 'names_or', 'names_and', 'give_who', 'give_what', 'give_not_receiver',
            'ask_topic', 'ask_who', 'read_what', 'talk_one_at_a_time', 'talk_object'):
    assert natural.CONTENT.text(key, **fields)

print('PASS: natural command forms (lees, praat met, praat/vraag over|naar, geef, two matches, absent, unknown topic, '
      'TODO 11) in the square, court, museum hall, gallery, crate desk before and after acceptance and the library desk')
