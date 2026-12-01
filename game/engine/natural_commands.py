"""Natural command forms for every room (TODO items 11 and 12, Marcio's decision of 2026-12-01).

Forms: `lees <ding>`; `praat|spreek [met] <persoon> [over <onderwerp>]`; `vraag <persoon> naar|over
<onderwerp>`; `geef <ding> aan <persoon>` and `geef <persoon> <ding>`. Trailing punctuation and capitals are
ignored.

Rules: (1) the person or object must be in the room or carried, whatever the quest stage; (2) a person is
named by name or role, with or without article (every run of consecutive words of the NPC's name counts, see
`discovery.name_forms`); (3) when two people or objects match, ask which one is meant; (4) an absent person
is named in an honest message, and a person without anything to say about a topic says so.

Nothing here knows a quest: a form is rewritten into the commands the existing handlers already accept and
tried through `Game.dispatch(command, probe=True)`, which runs every specific handler but none of the generic
fallbacks. The first handler that accepts one of them decides.

Messages: the Dutch lives in `game/content/engine/natural_commands.json` (writer), read through `CONTENT`.
"""
import sys

from game.content import load_content
from game.data import objects
from game.engine import carried_items, foundation
from game.language.answer_quality import normalize, strip_article
from game.quests.discovery import NAME_PARTICLES, name_forms

CONTENT = load_content(__name__)
TALK_VERBS = ('praat', 'spreek')
PARCEL_NAMES = frozenset({'pakket'})  # the delivery parcel has no inventory entry; this is the word the game uses
CONTRACT_RECEIVERS = foundation.CONTRACT_RECEIVERS
ARTICLES = frozenset({'de', 'het', 'een'})


def join_names(names, choice=False):
    """A list of names as a Dutch enumeration: `A en B` (who is here), or with `choice` `A of B` (which one is meant).
    The same label is listed once; a single name is just that name."""
    names = list(dict.fromkeys(names))
    if len(names) < 2:
        return names[0] if names else ''
    first, last = ', '.join(names[:-1]), names[-1]
    if choice:
        return CONTENT.text('names_or', first=first, last=last)
    return CONTENT.text('names_and', first=first, last=last)


def names_of(people, choice=False):
    return join_names([person['npc'] for person in people], choice)


def sentence_case(text):
    return text[:1].upper() + text[1:]


NPC_NAMES = {}  # per game module: every NPC name, built once


def every_npc(game):
    """The name of every person in the game data: the rooms' residents and the roaming NPCs."""
    module = sys.modules[type(game).__module__]
    if id(module) not in NPC_NAMES:
        names = {room['npc'] for room in module.ROOMS.values() if room.get('npc')}
        names |= {route.person['npc'] for route in module.ROAMING_NPCS.values()}
        NPC_NAMES[id(module)] = sorted(names)
    return NPC_NAMES[id(module)]


def data_spelling(game, typed):
    """The spelling in the game data of the run of name words `typed` names (`thomas de smet` -> `Thomas De Smet`),
    when exactly one spelling exists; else None."""
    wanted = normalize(typed).split()
    if not wanted:
        return None
    found = set()
    for name in every_npc(game):
        original = name.split()
        words = [normalize(word) for word in original]
        for start in range(len(words) - len(wanted) + 1):
            if words[start:start + len(wanted)] == wanted:
                found.add(' '.join(original[start:start + len(wanted)]))
    return found.pop() if len(found) == 1 else None


def display(game, text):
    """A typed name shown back to the player: the data's spelling when the game knows it, else the typed words
    (article kept) with only the first letter capitalised."""
    typed = normalize(text)
    known = data_spelling(game, typed)
    if known:
        return known
    bare = strip_article(typed)
    if bare != typed:  # `de ivo`: an article before a whole name is dropped, before a role it is kept
        whole = next((name for name in every_npc(game) if normalize(name) == bare), None)
        if whole:
            return whole
    return sentence_case(typed)


NOT_NAMES = frozenset({'de', 'het', 'een', 'aan', 'met', 'over', 'naar', 'niemand', 'iemand', 'niets', 'iets', 'wie'})


def has_content(text):
    """Whether typed words say anything: not empty, not only articles or small words (`strip_article` leaves a bare `de`)."""
    return any(word not in ARTICLES and word not in FILLER for word in normalize(text).split())


FILLER = frozenset({'aan', 'met', 'over', 'naar'})


def is_name(text):
    """Whether typed words can be a person's name: not empty, not only articles or filler words."""
    words = normalize(text).split()
    return has_content(text) and any(word not in NOT_NAMES for word in words)


# --- people -------------------------------------------------------------------------------------------

def present_people(game):
    people, seen = [], set()
    for person in game.people(game.room):
        if normalize(person['npc']) not in seen:
            seen.add(normalize(person['npc']))
            people.append(person)
    return people


def find_people(game, text):
    """The people in the room that `text` names: an exact name wins over a part of a name."""
    wanted = strip_article(text)
    if not wanted:
        return []
    people = present_people(game)
    exact = [person for person in people
             if wanted in {normalize(person['npc']), *(normalize(a) for a in person.get('npc_aliases', ()))}]
    return exact or [person for person in people if wanted in name_forms(person)]


def forms(person):
    """The names to try on existing handlers, the full name first."""
    return sorted(name_forms(person), key=lambda form: (-len(form.split()), -len(form), form))


def say_absent(game, text):
    people = present_people(game)
    name = display(game, text)
    if people:
        print(CONTENT.text('talk_absent_company', name=name, names=names_of(people)))
    else:
        print(CONTENT.text('talk_absent', name=name))


def say_who(game):
    """Nobody was named: ask who, or say that nobody is here."""
    people = present_people(game)
    if people:
        print(CONTENT.text('talk_who', names=names_of(people)))
        return True
    return False


def topic_variants(topic):
    """The topic as typed, without its article, and with each article: handlers differ in what they expect."""
    bare = strip_article(topic)
    variants = [topic, bare, *(article + ' ' + bare for article in sorted(ARTICLES, reverse=True))]
    return list(dict.fromkeys(variant for variant in variants if variant))


def talk(game, verb, rest, probe):
    """praat|spreek [met] <persoon> [over <onderwerp>]; vraag <persoon> [naar|over <onderwerp>]."""
    typed, rest = rest, normalize(rest)
    had_met = verb in TALK_VERBS and (rest == 'met' or rest.startswith('met '))
    if had_met:
        rest = rest.removeprefix('met').strip()
    person_text, topic, found = rest, '', False
    for link in ('over', 'naar') if verb == 'vraag' else ('over',):
        head, middle, tail = f' {rest} '.partition(f' {link} ')
        if middle:
            person_text, topic, found = head.strip(), tail.strip(), True
            break
    people = present_people(game)
    if verb == 'vraag' and not found:
        if not rest:  # bare `vraag`
            return say_ask_who(game, probe)
        if probe('vraag ' + typed):
            return True
        matches = find_people(game, rest)
        if len(matches) > 1:
            print(CONTENT.text('ask_person', names=names_of(matches, True)))
            return True
        if matches:  # `vraag <persoon>` without a topic
            print(CONTENT.text('ask_topic', name=matches[0]['npc']))
            return True
        return False  # `vraag <iets>` keeps its existing meaning
    if not is_name(person_text):
        if not found and not had_met:
            return False  # a bare `praat` keeps talking to whoever is here
        return say_who(game) or probe('praat', generic=True)
    matches = find_people(game, person_text)
    if not matches:
        # An existing handler may know a person this matching does not: it gets the typed command first.
        command = ('praat' if verb != 'vraag' else verb) + ' ' + person_text + (
            f" {'naar' if verb == 'vraag' else 'over'} {topic}" if topic else '')
        if probe(command) or probe(verb + ' ' + rest):
            return True
        things = room_objects(game, strip_article(person_text)) or room_partial(game, strip_article(person_text))
        if things:
            print(CONTENT.text('talk_object', thing=things[0][1]))
        elif len(person_text.split(' en ')) > 1 and all(part.strip() for part in person_text.split(' en ')):
            print(CONTENT.text('talk_one_at_a_time'))
        else:
            say_absent(game, person_text)
        return True
    if len(matches) > 1:
        print(CONTENT.text('ask_person', names=names_of(matches, True)))
        return True
    person = matches[0]
    # The command as typed (without `met`) first, so that an existing exact command keeps its handler.
    if probe(f"{'praat' if verb == 'vraag' else verb} {person_text}" + (f' over {topic}' if topic else '')):
        return True
    links = [('praat', 'over')] + ([(verb, 'over')] if verb == 'spreek' else [('vraag', 'naar')] if verb == 'vraag' else [])
    for form in forms(person):
        for topic_text in (topic_variants(topic) if topic else ['']):
            for command, link in links:
                if probe(f'{command} {form}' + (f' {link} {topic_text}' if topic_text else '')):
                    return True
    if topic:
        print(CONTENT.text('talk_nothing_about', name=person['npc'], topic=topic))
        return True
    return probe('praat ' + normalize(person['npc']), generic=True)


def say_ask_who(game, probe):
    people = present_people(game)
    if people:
        print(CONTENT.text('ask_who', names=names_of(people)))
        return True
    return probe('praat', generic=True)  # the existing "nobody here to talk to" message


# --- objects ------------------------------------------------------------------------------------------

def carried_matches(game, name):
    name = strip_article(name)
    if name in game.s['inventory']:
        name = objects.inventory_reference(game.s, name)
    return list({entry.reference: entry for entry in carried_entries(game)
                 if entry.matches(name)}.values())


def carried_entries(game):
    return [*carried_items.entries(game.s), *carried_items.stored_entries(game.s)]


def word_run(name, label):
    """Whether the words of `name` are a run of consecutive words of `label` (`bericht` in `het bericht uit triboar`).
    A word may also be the end of a compound word of the label (`omslag` in `verzendomslag`, at least four letters)."""
    words, wanted = strip_article(label).split(), name.split()

    def same(typed, word):
        return typed == word or (len(typed) >= 4 and word.endswith(typed))

    return bool(wanted) and any(all(same(typed, word) for typed, word in zip(wanted, words[at:at + len(wanted)]))
                                for at in range(len(words) - len(wanted) + 1))


def room_things(game):
    """(identity, label) of the room's own objects: room items, fixtures, the room's object."""
    room, found = game.room, []
    for item in room.get('items', ()):
        found.append((item['id'], item['nl']))
    for key in room.get('fixtures', ()):
        found.append((key, objects.fixture(key)['nl']))
    if room.get('item'):
        found.append((room['item'].get('id', room['id']), room['item']['nl']))
    return found


def room_objects(game, name):
    """The room's own objects that `name` names exactly (their id or their name without article)."""
    return [(identity, label) for identity, label in room_things(game)
            if name == identity or name == strip_article(label)]


def room_partial(game, name):
    """The room's own objects with `name` as a run of words in their name."""
    return [(identity, label) for identity, label in room_things(game) if word_run(name, label)]


def resolve_object(game, subject):
    """The objects (room or carried) that `subject` names: an exact name wins over a part of a name.
    Returns a dict label -> identity; the same label counts once."""
    name = strip_article(subject)
    exact = [*room_objects(game, name), *((e.key, e.label) for e in carried_matches(game, name))]
    if not exact:
        exact = [*room_partial(game, name),
                 *((e.key, e.label) for e in carried_entries(game) if word_run(name, e.label))]
    options = {}
    for identity, label in exact:
        options.setdefault(label, identity)
    return options


def read(game, rest, probe, verb='lees'):
    """lees <ding>: the same as onderzoek or bekijk <ding>, for what is here or carried; a part of the name is enough."""
    subject = normalize(rest)
    name = strip_article(subject)
    if not has_content(name):
        print(CONTENT.text('read_what'))
        return True
    options = resolve_object(game, subject)
    if verb != 'lees' and not options:
        return False
    if len(options) > 1:
        print(CONTENT.text('ask_object', names=join_names(list(options), True)))
        return True
    if len(options) == 1 and not find_people(game, name):
        label = next(iter(options))
        exact = strip_article(label) == name or any(name == identity for identity in options.values())
        if not exact:  # a part of the name: say it in full
            subject = normalize(label)
    for command in ('onderzoek', 'bekijk'):
        if probe(command + ' ' + subject):
            return True
    if verb != 'lees':
        return False
    return probe('onderzoek ' + subject, generic=True)


# --- geef ---------------------------------------------------------------------------------------------

def split_give(game, words):
    """(person words, item words, people matched) for `geef <ding> aan <persoon>` or `geef <persoon> <ding>`.
    A part that is empty or only an article or filler word comes back as an empty list."""
    if 'aan' in words:
        at = len(words) - 1 - words[::-1].index('aan')
        person, item = words[at + 1:], words[:at]
        person = person if is_name(' '.join(person)) else []
        item = item if has_content(' '.join(item)) else []
        return person, item, find_people(game, ' '.join(person))
    for at in range(len(words) - 1, 0, -1):  # the longest name first: `mevrouw peeters` before `mevrouw`
        matches = find_people(game, ' '.join(words[:at]))
        if matches:
            item = words[at:]
            return words[:at], item if has_content(' '.join(item)) else [], matches
    matches = find_people(game, ' '.join(words))
    if matches:  # `geef peeters`
        return words, [], matches
    return [], words, []  # `geef <ding>` without a person


def give(game, rest, probe):
    words = normalize(rest).split()
    if not words:
        return False  # `geef .`: today's hint
    person_words, item_words, matches = split_give(game, words)
    item_text = ' '.join(item_words)
    if not matches:
        if person_words:  # a person the room does not have
            say_absent(game, ' '.join(person_words))
            return True
        known = next((' '.join(words[:at]) for at in range(len(words) - 1, 0, -1)
                      if data_spelling(game, ' '.join(words[:at])) and is_name(' '.join(words[:at]))), None)
        if known and 'aan' not in words:  # `geef ivo pen`, Ivo is somewhere else
            say_absent(game, known)
        elif item_text:
            print(CONTENT.text('give_who', item=item_text))
        else:
            return False
        return True
    if len(matches) > 1:
        print(CONTENT.text('ask_person', names=names_of(matches, True)))
        return True
    person = matches[0]
    if not item_text:
        print(CONTENT.text('give_what', name=person['npc']))
        return True
    if strip_article(item_text) in PARCEL_NAMES and game.s['foundation']['quest_state'] == 'delivery':
        if CONTRACT_RECEIVERS & name_forms(person):
            return probe('opdracht afleveren fien', generic=True)
        receiver = display(game, max(CONTRACT_RECEIVERS, key=len))
        print(CONTENT.text('give_not_receiver', name=person['npc'], receiver=receiver))
        return True
    held = carried_matches(game, item_text)
    if not held:
        print(CONTENT.text('give_no_item', item=item_text))
        return True
    if len({entry.label for entry in held}) > 1:
        print(CONTENT.text('ask_object', names=join_names([entry.label for entry in held], True)))
        return True
    print(CONTENT.text('give_refused', name=person['npc'], item=held[0].label))
    if game.s.get('acceptedQuests'):  # the way to hand in a quest item stays visible
        probe('geef', generic=True)
    return True


# --- entry point --------------------------------------------------------------------------------------

def route(game, command, dispatch):
    """Handle `command` when it is one of the natural forms; return whether it was handled.

    `dispatch(command, probe=True)` returns whether a specific handler accepted the command;
    `dispatch(command)` runs it completely."""
    verb, _, rest = command.partition(' ')
    if verb not in ('lees', 'praat', 'spreek', 'vraag', 'geef', 'onderzoek', 'bekijk'):
        return False

    def probe(text, generic=False):
        return bool(dispatch(text) if generic else dispatch(text, probe=True))

    if not rest:
        if verb == 'lees':
            print(CONTENT.text('read_what'))
            return True
        if verb == 'vraag':
            return say_ask_who(game, probe)
        return False
    if verb == 'lees':
        return probe(command) or read(game, rest, probe)
    if verb in ('onderzoek', 'bekijk'):
        return probe(command) or (has_content(rest) and read(game, rest, probe, verb))
    if verb == 'geef':
        return probe(command) or give(game, rest, probe)
    return talk(game, verb, rest, probe)
