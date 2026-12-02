"""Presentation and matching for the first conversation or clue of a quest."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.language.answer_quality import normalize, strip_article

# Verbs that read or inspect a fixture, and the word that links a talk verb to its topic.
READ_VERBS = frozenset({'onderzoek', 'bekijk', 'lees'})
TALK_LINKS = {'praat': 'over', 'spreek': 'over', 'vraag': 'naar'}
TALK_COMPANION = 'met '


def person_names(room):
    """The forms a player may use for a room's resident: full name, name without title, aliases."""
    name = room.get('npc', '')
    return {normalize(alias) for alias in (name, name.split(' ', 1)[-1], *room.get('npc_aliases', ()))}


# Name particles that are not a form of address on their own (`de` in `Thomas De Smet`).
NAME_PARTICLES = frozenset({'de', 'den', 'der', 'van', 'ten', 'ter', 'te', 'het', 'la', 'le', 'du'})


def name_forms(person):
    """Every form of address for a person (a room or a roaming NPC): the full name, every run of consecutive
    words in it (name without title, first name, role, `de smet`) and the aliases.

    `person_names` is narrower on purpose: it also feeds `bekijk <persoon>`, where a role such as `wegwijzer`
    must stay the signpost. Use this one for talking to someone."""
    words = normalize(person.get('npc', '')).split()
    forms = {normalize(alias) for alias in (person.get('npc', ''), *person.get('npc_aliases', ()))}
    for start in range(len(words)):
        for end in range(start + 1, len(words) + 1):
            if end - start > 1 or words[start] not in NAME_PARTICLES:
                forms.add(' '.join(words[start:end]))
    return forms - {''}


def conversation(command):
    """Split a talk command into (person, topic), or return None.

    Accepts `praat|spreek [met] <person> over <topic>` and `vraag <person> naar <topic>`;
    case, punctuation and an article before the topic are ignored.
    """
    verb, _, rest = normalize(command).partition(' ')
    link = TALK_LINKS.get(verb)
    if link is None:
        return None
    if link == TALK_LINKS['praat']:
        rest = rest.removeprefix(TALK_COMPANION)
    person, found, topic = rest.partition(' ' + link + ' ')
    if not (found and person and topic):
        return None
    return person, strip_article(topic)


@dataclass(frozen=True)
class Opening:
    situation: str
    command: str = ''
    hint: str = ''

    def matches(self, command, names=()):
        """Whether `command` is this opening's command in one of its accepted forms.

        `names` are the name forms of the person in the room (see person_names); a person
        named in any of these forms counts as the expected person when that person is among them.
        """
        if not self.command:
            return False
        verb, _, subject = command.partition(' ')
        expected, _, target = self.command.partition(' ')
        if expected == 'onderzoek':
            return verb in READ_VERBS and strip_article(subject) == strip_article(target)
        if expected == 'praat':
            wanted, asked = conversation(self.command), conversation(command)
            if wanted is None or asked is None:
                return verb in {'praat', 'spreek'} and normalize(subject) == normalize(target)
            person, topic = asked
            return topic == wanted[1] and (person == wanted[0] or (wanted[0] in names and person in names))
        return command == self.command

    def invitation(self, title):
        return CONTENT.text('invitation_return', title=title)

    def room_text(self):
        if self.command.startswith('onderzoek '):
            target = self.command.removeprefix('onderzoek ')
            return CONTENT.text('room_text_return', value=target.capitalize())
        return self.situation
