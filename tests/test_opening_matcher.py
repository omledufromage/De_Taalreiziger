"""The shared opening matcher (src/taalreiziger/quests/discovery.py) and the opening hint in quest_system."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.quests import quest_system  # noqa: E402
from taalreiziger.quests.discovery import Opening, conversation, person_names  # noqa: E402

# Reading a fixture: onderzoek, bekijk or lees, with or without an article, trailing marks ignored.
board = Opening('', 'onderzoek het bord')
for command in ('onderzoek het bord', 'onderzoek bord', 'bekijk het bord', 'lees bord', 'lees het bord.'):
    assert board.matches(command), command
for command in ('pak bord', 'lees het bordje', 'onderzoek', 'lees'):
    assert not board.matches(command), command

# Talking about a topic: praat/spreek [met] <person> over [article] <topic>, or vraag <person> naar <topic>.
assert conversation('praat met ivo over het groepsbezoek.') == ('ivo', 'groepsbezoek')
assert conversation('vraag Ivo naar de groepen?') == ('ivo', 'groepen')
assert conversation('vraag ivo over de groepen') is None
assert conversation('praat over groepsbezoek') is None and conversation('praat ivo') is None
assert conversation('onderzoek bord') is None
talk = Opening('', 'praat ivo over groepsbezoek')
names = person_names({'npc': 'Archivaris Ivo'})
assert names == {'archivaris ivo', 'ivo'}
for command in ('praat ivo over groepsbezoek', 'spreek met ivo over het groepsbezoek', 'praat ivo over groepsbezoek!',
                'vraag ivo naar groepsbezoek', 'vraag ivo naar het groepsbezoek'):
    assert talk.matches(command), command
for command in ('praat archivaris ivo over groepsbezoek', 'vraag archivaris ivo naar groepsbezoek'):
    assert not talk.matches(command), command  # without the room's names only the exact person counts
    assert talk.matches(command, names), command
for command in ('praat ada over groepsbezoek', 'praat ivo over telling', 'praat ivo', 'praat over groepsbezoek'):
    assert not talk.matches(command, names), command
assert not talk.matches('praat ada over groepsbezoek', person_names({'npc': 'Conservator Ada'}))
# A talk opening without a topic keeps the old exact comparison.
plain = Opening('', 'praat brina')
assert plain.matches('praat brina') and plain.matches('spreek Brina') and not plain.matches('praat met brina')
# Other openings compare exactly; an opening without a command matches nothing.
assert Opening('', 'zeg hallo').matches('zeg hallo') and not Opening('', 'zeg hallo').matches('zeg hallo!')
assert not Opening('situatie').matches('onderzoek bord')

# The opening hint: a quest without an opening source may name a command for the room line.
museum = quest_system.opening('museum:guided_visit')
assert museum.command == '' and museum.hint == 'onderzoek bezoekbord'
other = quest_system.opening('library:reading_advice')
assert other.hint == ''

print('PASS: shared opening matcher (read verbs, talk forms with met/article/vraag naar, room names) and opening hint')
