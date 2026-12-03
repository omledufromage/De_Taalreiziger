"""TAAL1-3: the clothing verbs the echo teaches (doe ... aan/om/af, zet ... op/af, speld ... op, haal ... af) work as
commands, mapped to `draag` and `trek ... uit`; only for known clothing, every other command is left alone."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal
from taalreiziger.engine import appearance

CHECKS = 0


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


TEMP = TemporaryDirectory()
SAVES = Path(TEMP.name)
patch.multiple(terminal, SAVES=SAVES, BACKUPS=SAVES / 'backups').start()


def new_game(slot):
    save = terminal.fresh()
    terminal.persist(slot, save)
    return terminal.Game(slot)


def say(game, command):
    out = StringIO()
    with redirect_stdout(out):
        result = game.run(command)
    return result, out.getvalue()


ON = ['doe {} aan', 'doe {} om', 'zet {} op', 'speld {} op', 'trek {} aan']
OFF = ['doe {} af', 'zet {} af', 'haal {} af', 'doe {} uit', 'trek {} uit']
game = new_game('clothing-verbs')
game.s['foundation']['goods']['sjaal'] = 1
slot = appearance.wardrobe(game.s)['sjaal']['slot']
for article in ('', 'de '):
    for template in ON:
        game.s['wear'].pop(slot, None)
        ok, text = say(game, template.format(article + 'sjaal'))
        check(ok and game.s['wear'].get(slot) == 'sjaal' and 'Onbekend' not in text, template, article, text)
        ok, text = say(game, template.format(article + 'sjaal'))             # already worn: the refusal, still no unknown command
        check(ok and game.s['wear'].get(slot) == 'sjaal', template, text)
        for off in OFF:
            game.s['wear'][slot] = 'sjaal'
            ok, text = say(game, off.format(article + 'sjaal'))
            check(ok and slot not in game.s['wear'], off, article, text)
            ok, text = say(game, off.format(article + 'sjaal'))              # not worn: the old refusal
            check(ok and text == appearance.CONTENT.text('handle_print_8') + '\n', off, text)

# same state as the old forms (the echo line is random, the state change is not); CR1-1
for old, new in (('draag sjaal', 'doe sjaal aan'), ('draag de sjaal', 'gesp sjaal om'), ('draag sjaal', 'zet mijn sjaal op')):
    game.s['wear'].pop(slot, None)
    ok_a, a = say(game, old); after_old = dict(game.s['wear']); game.s['wear'].pop(slot)
    ok_b, b = say(game, new)
    check(ok_a and ok_b and after_old == game.s['wear'] and game.s['wear'][slot] == 'sjaal' and a and b, old, new, a, b)

# TAAL1-6, TAAL1-7: gesp ... om/los, maak/speld ... los, the possessive je/jouw/mijn
for template in ('gesp {} om', 'doe je {} aan', 'zet jouw {} op', 'trek mijn {} aan', 'doe mijn {} om', 'speld je {} op'):
    game.s['wear'].pop(slot, None)
    ok, text = say(game, template.format('sjaal'))
    check(ok and game.s['wear'].get(slot) == 'sjaal' and 'Onbekend' not in text, template, text)
for template in ('gesp {} los', 'maak {} los', 'speld {} los', 'doe je {} af', 'doe mijn {} uit', 'zet de {} af', 'maak de {} los', 'maak je {} los'):
    game.s['wear'][slot] = 'sjaal'
    ok, text = say(game, template.format('sjaal'))
    check(ok and slot not in game.s['wear'] and 'Onbekend' not in text, template, text)
for template in ('gesp {} los', 'maak {} los'):                  # not worn: the old refusal
    ok, text = say(game, template.format('sjaal'))
    check(ok and text == appearance.CONTENT.text('handle_print_8') + '\n', template, text)

# CR1-3: multi-word names, the starter shirt, a garment in the bag that is not in the wardrobe, mountain_boots
for template in ('doe de wollen sjaal om', 'doe wollen sjaal om', 'doe je wollen sjaal om'):
    game.s['wear'].pop(slot, None)
    ok, text = say(game, template)
    check(ok and game.s['wear'].get(slot) == 'sjaal', template, text)
for template in ('doe de wollen sjaal af', 'doe wollen sjaal af', 'maak je wollen sjaal los'):
    game.s['wear'][slot] = 'sjaal'
    ok, text = say(game, template)
    check(ok and slot not in game.s['wear'], template, text)
shirt_slot = appearance.wardrobe(game.s)['hemd']['slot']
ok, text = say(game, 'doe het linnen hemd uit')
check(ok and shirt_slot not in game.s['wear'], text)
ok, text = say(game, 'doe linnen hemd aan')
check(ok and game.s['wear'][shirt_slot] == 'hemd', text)
bag = new_game('clothing-bag')
bag.s['foundation']['bag'].append('reismantel')
before = dict(bag.s['wear'])
ok, text = say(bag, 'doe de reismantel aan')
check(ok and text == appearance.CONTENT.text('handle_print_4', key='reismantel') + '\n' and bag.s['wear'] == before, text)
boots = new_game('clothing-boots')
ok, text = say(boots, 'doe bergschoenen aan')
check('mountain_boots' not in boots.s['wear'].values())
boots.s['foundation'][appearance.reward_perks.MOUNTAIN_BOOTS] = {'complete': True}
boots_name = appearance.strip_article(appearance.objects.item('mountain_boots')['nl'])
ok, text = say(boots, f'doe de {boots_name} aan')
check(ok and boots.s['wear'].get('schoenen') == 'mountain_boots', text)
ok, text = say(boots, f'doe je {boots_name} uit')
check(ok and 'schoenen' not in boots.s['wear'], text)
ok, text = say(boots, 'doe mountain_boots om')
check(ok and boots.s['wear'].get('schoenen') == 'mountain_boots', text)

# a bare head noun: one owned match resolves, several ask (nothing changes), none falls through
many = new_game('clothing-many')
many.s['foundation']['goods'].update({'koeriersinsigne': 1, 'handelaarsinsigne': 1})
many.s['foundation']['goods']['geleerdeninsigne'] = 1
insignes = ['koeriersinsigne', 'handelaarsinsigne', 'geleerdeninsigne']
before = dict(many.s['wear'])
for command in ('speld insigne op', 'doe het insigne aan', 'draag mijn insigne', 'speld insigne los', 'maak je insigne los'):
    ok, text = say(many, command)
    check(ok and many.s['wear'] == before and all(name in text for name in insignes) and 'Onbekend' not in text, command, text)
    check(text.startswith('Wat bedoel je: ') and text.split('?')[0].count(' of ') == 1 and '? ' in text, text)   # the options come as a, b of c
    check(all(f'{art} {name}' in text for art, name in (('het', 'koeriersinsigne'), ('het', 'handelaarsinsigne'), ('het', 'geleerdeninsigne'))), text)   # with the article
ok, text = say(many, 'speld koeriersinsigne op')
check(ok and many.s['wear']['insigne'] == 'koeriersinsigne', text)
# TAAL3-8: taking off matches worn items only
many.s['wear']['insigne'] = 'handelaarsinsigne'
ok, text = say(many, 'speld insigne los')
check(ok and 'insigne' not in many.s['wear'].get('insigne', '') and 'Wat bedoel je' not in text and 'Onbekend' not in text, text)
many.s['wear']['insigne'] = 'handelaarsinsigne'
ok, text = say(many, 'doe het insigne af')
check(ok and 'insigne' not in many.s['wear'].get('insigne', '') and 'Wat bedoel je' not in text, text)
ok, text = say(many, 'speld insigne op')                                      # putting on still asks
check(ok and 'Wat bedoel je' in text, text)
one = new_game('clothing-one')
one.s['foundation']['goods']['handelaarsinsigne'] = 1
ok, text = say(one, 'speld insigne op')
check(ok and one.s['wear']['insigne'] == 'handelaarsinsigne', text)
ok, text = say(one, 'gesp insigne los')
check(ok and 'insigne' not in one.s['wear'], text)
mantle = new_game('clothing-mantle')
mantle.s['foundation']['goods']['reismantel'] = 1
ok, text = say(mantle, 'doe mantel aan')
check(ok and mantle.s['wear']['overkleding'] == 'reismantel', text)
none = new_game('clothing-none')
before = dict(none.s['wear'])
for command in ('speld insigne op', 'doe mantel aan', 'doe jas aan', 'doe koeriersjas aan'):
    with redirect_stdout(StringIO()):
        check(appearance.handle(none, command) is (command == 'doe koeriersjas aan'), command)    # unowned exact name: the refusal
check(none.s['wear'] == before)
ok, text = say(none, 'speld insigne op')                      # no insigne owned: the advancement pin answers, as before
check(ok and text == terminal.advancement.CONTENT.text('collection_print_3') + '\n', text)

# clash rules: a noun that is an owned magic item belongs to it; `speld <klasse> op` belongs to the advancement pin
from taalreiziger.engine import advancement, class_actions, magic_items
clash = new_game('clothing-clash')
clash.s['foundation']['goods']['reismantel'] = 1
cloak = magic_items.ITEMS['mantel']
clash.s['foundation']['delivery_correction'] = {'complete': True}
check(magic_items.owned(clash.s, cloak))
with redirect_stdout(StringIO()):
    check(appearance.handle(clash, 'doe mantel aan') is False and appearance.handle(clash, 'draag mantel') is False)
    check(appearance.handle(clash, 'doe reismantel aan') is True)           # the full name is still clothing
for label in list(class_actions.LABELS) + list(class_actions.ALIASES):
    check(appearance.head_noun_matches(clash, 'speld', label, appearance.wardrobe(clash.s)) == [], label)

# CR1-5: no clothing name, code or head noun collides with a magic item or a class label
reserved = set(magic_items.ITEMS) | set(class_actions.LABELS) | set(class_actions.ALIASES) | {'klasse', 'sleutelring', 'rugzak', 'deur'}
for code, item in list(appearance.clothing().items()) + [('mountain_boots', appearance.objects.item('mountain_boots'))]:
    name = appearance.strip_article(item['nl'])
    check(code not in reserved and name not in reserved, code, name)
# not owned: the old refusal
other = new_game('clothing-verbs-2')
ok, text = say(other, 'doe muts aan')
check(ok and text in (appearance.CONTENT.text('handle_print_5') + '\n', appearance.CONTENT.text('handle_print_4', key='muts') + '\n'), text)
check('muts' not in other.s['wear'].values())

# other commands starting with these verbs fall through appearance.handle untouched
with redirect_stdout(StringIO()):
    for command in ('doe de deur open', 'doe deur dicht', 'zet de koffer neer', 'zet koers naar noord', 'haal brood uit rugzak',
                    'haal water uit de put', 'haal de sleutel van de sleutelring', 'speld', 'speld klasse op', 'doe ring af',
                    'doe de ring af', 'doe niets aan', 'zet iets op', 'haal iets af',
                    'haal sjaal', 'zet sjaal aan', 'haal sjaal op', 'speld sjaal af'):
        check(appearance.handle(game, command) is False, command)
# PT1-4: a particle verb without a garment gets the usage line, not "Onbekend commando"
for command in ('doe aan', 'doe af', 'haal af', 'zet op', 'trek aan', 'trek uit'):
    out = StringIO()
    with redirect_stdout(out):
        check(appearance.handle(game, command) is True and out.getvalue().strip(), command)
# CR1-2: the old handlers still get their commands, end to end through game.run
old = new_game('clothing-old')
old.s['foundation']['goods']['sjaal'] = 1
ring = magic_items.ITEMS['ring']
old.s['foundation'].setdefault('narrative_cases', {}).setdefault(ring.award.removeprefix('case:'), {})['complete'] = True
check(magic_items.owned(old.s, ring))
old.s['foundation']['magic_ring_worn'] = True
for command in ('doe ring af', 'doe de ring af'):
    old.s['foundation']['magic_ring_worn'] = True
    ok, text = say(old, command)
    check(ok and old.s['foundation']['magic_ring_worn'] is False and 'Onbekend' not in text, command, text)
    ok, text = say(old, 'draag ring')
    check(ok and old.s['foundation']['magic_ring_worn'] is True, text)
# keyring: take a key off the ring and hang it on again
from taalreiziger.records import objects
old.s['foundation']['goods']['sleutelring'] = 1
objects.grant_items(old.s, 'community_key:door')
ok, text = say(old, 'hang de sleutel van de zijdeur aan de sleutelring')
check(ok and len(old.s['foundation']['keyring']) == 1, text)
ok, text = say(old, 'haal de sleutel van de zijdeur van de sleutelring')
check(ok and len(old.s['foundation']['keyring']) == 0 and 'Onbekend' not in text, text)
# rugzak: `haal brood uit rugzak` still takes the bread out of the bag
old.s['foundation']['has_bag'] = True
old.s['foundation']['goods']['brood'] = 1
ok, text = say(old, 'leg brood in rugzak')
check(ok and 'brood' in old.s['foundation']['bag'], text)
ok, text = say(old, 'haal brood uit rugzak')
check(ok and 'brood' not in old.s['foundation']['bag'] and 'Onbekend' not in text, text)
# speld <klasse> op: the advancement refusal (no pin yet) still answers
ok, text = say(old, 'speld klasse op')
check(ok and text == advancement.CONTENT.text('collection_print_3') + '\n', text)
# doors: the old `open`/`ontgrendel` and the new phrases, in a room with a door, and the same words elsewhere
from taalreiziger.engine import doors
door_room = 'r0_1_3'
phrases = (('open zijdeur', 'doe de zijdeur open'), ('open zijdeur', 'maak zijdeur open'), ('open zijdeur', 'doe deur open'),
           ('ontgrendel zijdeur', 'doe de zijdeur van het slot'), ('ontgrendel zijdeur', 'doe zijdeur van het slot'))
for old_form, new_form in phrases:
    states = []
    for form in (old_form, new_form):
        door = new_game('clothing-door')
        door.s['room'] = door_room
        objects.grant_items(door.s, 'community_key:door')
        door.s['foundation'].setdefault('unlocked_doors', []).extend(['zijdeur'] if old_form.startswith('open') else [])
        ok, text = say(door, form)
        states.append((ok, door.s['foundation'].get('unlocked_doors'), door.s['foundation'].get('opened_doors')))
        check('Onbekend' not in text and 'maakopdracht' not in text, form, text)
    check(states[0] == states[1] and states[0][0], old_form, new_form, states)
door = new_game('clothing-door2')
door.s['room'] = door_room
door.s['foundation'].setdefault('unlocked_doors', []).append('zijdeur')
say(door, 'doe de zijdeur open')
check('zijdeur' in door.s['foundation']['opened_doors'])
# not a door of this room, or another object: unchanged (no door handler, so the old answers)
elsewhere = new_game('clothing-door3')
for command in ('doe de zijdeur open', 'maak de zijdeur open', 'doe de zijdeur van het slot'):
    check(doors.handle_phrase(elsewhere, command) is False, command)
door = new_game('clothing-door4')
door.s['room'] = door_room
for command in ('doe de kist open', 'maak brood open', 'doe de rugzak open', 'doe het raam van het slot', 'doe deur dicht', 'maak open', 'doe open'):
    check(doors.handle_phrase(door, command) is False, command)
ok, text = say(door, 'maak brood open')                      # not a door: the crafting answer, as before
check(ok and 'maakopdracht' in text, text)
print(f'test_clothing_verbs: {CHECKS} checks passed')
