"""Optional magical tools for specific investigations."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.engine import lighting
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.records import objects

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests import adbar_echoes
from taalreiziger.quests.awning_trade import RULE_TEXT
from taalreiziger.quests.linked_quest import remember_alternative
from taalreiziger.engine.world_clock import clean_clock


@dataclass(frozen=True)
class Item:
    title: str
    award: str
    room: str
    hint: str


ITEMS = {
    key: Item(objects.item(key)['nl'], placement['quest'], placement['room'], objects.item(key)['hint'])
    for key, placement in objects.placements('magic_awards.json').items()
}
AWARDS = {item.award: item for item in ITEMS.values()}
RING_CASE = 'vrijspraak'
CHIME = CONTENT.text('chime')
CLOAK_END = CONTENT.text('cloak_end')
WATCH_LIE = CONTENT.text('watch_lie')
HONEST_MISTAKE = CONTENT.text('honest_mistake')


@dataclass(frozen=True)
class SourceScene:
    item: str
    quest: str
    slot: str
    text: str


CLOAK_SCENE = SourceScene(
    'mantel', 'dock_permit:lobby', 'onderzoek de brief van het schippersgilde',
    CONTENT.text('cloak_scene'),
)
LENS_SCENE = SourceScene(
    'lens', 'witness:copies', 'onderzoek het afschrift',
    CONTENT.text('lens_scene'),
)
AMULET_SCENE = SourceScene(
    'amulet', 'adbar_iron_door:witness', 'onderzoek het briefje op tafel',
    CONTENT.text('amulet_scene'),
)
AWNING_LENS_SCENE = SourceScene(
    'lens', 'awning_market:width', 'onderzoek de herziene strook',
    CONTENT.text('awning_lens_scene', RULE_TEXT=RULE_TEXT),
)
LENS_SITES = {'witness_yt_copy': LENS_SCENE, 'fd_bg_awning_stall': AWNING_LENS_SCENE}
PORTER_ROOM = 'fd_ca_r06'
PORTER_HOURS = range(7, 19)

HARBOR_CLOAK = SourceScene(
    'mantel', 'harbor_charge:pressure', 'praat liv over de losbeurt',
    CONTENT.text('harbor_cloak'),
)
CLOAK_SITES = {
    'fd_wd_ext04': (
        CLOAK_SCENE, CONTENT.text('cloak_sites_fd_wd_ext04_2'),
        CLOAK_END,
    ),
    'fd_bg_r09': (
        HARBOR_CLOAK, CONTENT.text('cloak_sites_fd_bg_r09_2'),
        CONTENT.text('cloak_sites_fd_bg_r09_3'),
    ),
}

GUILD_LIE = CONTENT.text('guild_lie')
GUILD_QUESTION = 'praat vertegenwoordiger over de goedkeuring'

GARDEN_SCENE = SourceScene(
    'amulet', 'riverwater:schedule', 'onderzoek de vragen van de buren',
    CONTENT.text('garden_scene'),
)


@dataclass(frozen=True)
class PresenceSite:
    target: str
    command: str
    scene: SourceScene
    hours: range
    direction: str
    title: str
    missing_text: str


ECHO_HELP = SourceScene(
    'amulet', adbar_echoes.TRACK, adbar_echoes.WALL,
    CONTENT.text('echo_help'),
)

PRESENCE_SITES = {
    adbar_echoes.LANDING: PresenceSite(adbar_echoes.BENCH, adbar_echoes.HELPER, ECHO_HELP,
                                     adbar_echoes.GERTE_HOURS, 'west', CONTENT.text('presence_sites'),
                                     CONTENT.text('presence_sites_2')),
    'fd_ca_r10': PresenceSite(PORTER_ROOM, 'praat de bode over het gerucht', AMULET_SCENE,
                              PORTER_HOURS, 'noord', CONTENT.text('presence_sites_fd_ca_r10'),
                              CONTENT.text('presence_sites_fd_ca_r10_2')),
    'fd_nw_ext06': PresenceSite('fd_nw_water_point', 'praat saar over de vragen van de buren',
                               GARDEN_SCENE, range(16, 20), 'zuid', CONTENT.text('presence_sites_fd_nw_ext06'),
                               CONTENT.text('presence_sites_fd_nw_ext06_2')),
}
PRESENCE_TALKS = {(site.target, site.command): site for site in PRESENCE_SITES.values()}



def owned(save, item):
    data = save['foundation']
    if item.award.startswith('case:'):
        return data.get('narrative_cases', {}).get(item.award[5:], {}).get('complete', False)
    key = {'civic:delivery_correction': 'delivery_correction', 'archive:silverymoon': 'silverymoon_archive'}[item.award]
    return data.get(key, {}).get('complete', False)


def list_items(game, lookup):
    from taalreiziger.quests.quest_system import title

    print(CONTENT.text('list_items_print_4'))
    for code, item in ITEMS.items():
        if owned(game.s, item):
            label = capitalize_first(item.title) + lighting.item_tags(objects.item(code))
            print(CONTENT.text('list_items_print_2', label=label, code=code))
        else:
            print(CONTENT.text('list_items_print_3', title=capitalize_first(item.title), value=title(item.award, lookup)))
    if lighting.STAFF in objects.carried_ids(game.s):
        staff = objects.item(lighting.STAFF)
        tags = lighting.item_tags(staff, gives_light=lighting.active(game.s) == lighting.STAFF)
        print(CONTENT.text('list_items_print', value=capitalize_first(staff['nl']), tags=tags))
    if ring_worn(game.s):
        print(CONTENT.text('list_items_print_5'))


def collection(game, action):
    code = action.removeprefix('route ')
    item = ITEMS.get(code)
    if item is None:
        return False
    if not owned(game.s, item):
        print(CONTENT.text('collection_print', value=item.title.lower()))
    else:
        print(CONTENT.text('collection_print_3_message', title=capitalize_first(item.title), hint=item.hint))
        if action.startswith('route '):
            game.plan_route(item.room)
        else:
            print(CONTENT.text('collection_print_2', code=code))
    return True


def ring_worn(save):
    return bool(save['foundation'].get('magic_ring_worn') and owned(save, ITEMS['ring']))


def ring_dialogue(game, command):
    if game.s['room'] == ITEMS['mantel'].room and command == GUILD_QUESTION:
        if accepted(game, CLOAK_SCENE):
            print(GUILD_LIE)
            if ring_worn(game.s):
                print(CHIME)
            print(CONTENT.text('ring_dialogue_print_2'))
        return True
    speaker = {
        ('fd_case_ls_registry', 'praat aaf over de aankomst'): HONEST_MISTAKE,
        ('fd_case_ls_warehouse', 'praat fer over de kade'): WATCH_LIE,
    }.get((game.s['room'], command))
    followup = game.s['room'] == ITEMS['ring'].room and command == 'praat fer over zijn waarneming'
    if speaker is None and not followup:
        return False
    case = game.s['foundation'].get('narrative_cases', {}).get(RING_CASE, {})
    if not case.get('started'):
        print(CONTENT.text('ring_dialogue_print'))
    elif speaker is not None:
        print(speaker)
        if speaker == WATCH_LIE:
            if ring_worn(game.s):
                print(CHIME)
            if not case.get('heard_quay_claim'):
                case['heard_quay_claim'] = True
                game.save()
            print(CONTENT.text('ring_dialogue_print_3'))
    elif not case.get('heard_quay_claim') or len(case.get('evidence', [])) < 2:
        print(CONTENT.text('ring_dialogue_print_4'))
    else:
        print(spoken_line(CONTENT.text('ring_dialogue_print_spoken_line')))
    return True


def record_source(game, scene):
    remember_alternative(game, scene.quest, scene.slot, scene.item, scene.text)


def accepted(game, scene):
    from taalreiziger.quests.quest_system import missing_prerequisite

    if scene.quest not in game.s.get('acceptedQuests', []) or missing_prerequisite(game.s, scene.quest):
        print(CONTENT.text('accepted_print'))
        return False
    return True


def available_now(game, site):
    return clean_clock(game.s['worldClock'])['minute'] // 60 in site.hours


def hours_text(site):
    return CONTENT.text('hours_text_return', title=site.title, start=f'{site.hours.start:02d}', stop=f'{site.hours.stop:02d}')


def presence_dialogue(game, command):
    site = PRESENCE_TALKS.get((game.s['room'], command))
    if site is None:
        return False
    if not accepted(game, site.scene):
        return True
    quest = game.s['foundation'].get(site.scene.quest, {})
    if not (quest.get('presence_located') or quest.get('porter_located')):
        print(site.missing_text)
    elif not available_now(game, site):
        print(CONTENT.text('presence_dialogue_print', title=site.title) + hours_text(site))
    else:
        print(site.scene.text)
        record_source(game, site.scene)
    return True


def item_sites(code):
    return {'mantel': CLOAK_SITES, 'amulet': PRESENCE_SITES, 'lens': LENS_SITES}.get(code, {})


def local_hint(game):
    room = game.s['room']
    if owned(game.s, ITEMS['ring']):
        if room == 'fd_case_ls_registry':
            print(CONTENT.text('local_hint_print_3_message', value=game.interaction_hint('praat aaf over de aankomst')))
        elif room == ITEMS['ring'].room:
            print(CONTENT.text('local_hint_print_4_message', value=game.interaction_hint('praat fer over de kade')))
        elif room == ITEMS['mantel'].room and CLOAK_SCENE.quest in game.s.get('acceptedQuests', []):
            print(CONTENT.text('local_hint_print_5_message', value=game.interaction_hint(GUILD_QUESTION)))
    for code in ('mantel', 'amulet', 'lens'):
        item = ITEMS[code]
        if room in item_sites(code) and owned(game.s, item):
            print(CONTENT.text('local_hint_print', title=capitalize_first(item.title)) + game.interaction_hint(CONTENT.text('local_hint_print_2', code=code)))


def handle(game, command):
    if ring_dialogue(game, command) or presence_dialogue(game, command):
        return True
    verb, _, subject = command.partition(' ')
    if verb not in {'gebruik', 'draag', 'doe'}:
        return False
    code = strip_article(subject) if verb != 'doe' else strip_article(subject.removesuffix(' af'))
    item = ITEMS.get(code)
    if item is None or (verb == 'doe' and command not in {'doe ring af', 'doe de ring af'}):
        return False
    if not owned(game.s, item):
        print(CONTENT.text('handle_print_2'))
        return True
    if code == 'ring':
        if verb == 'gebruik':
            print(item.hint)
        else:
            game.s['foundation']['magic_ring_worn'] = verb == 'draag'
            game.save()
            print(CONTENT.text('handle_print_3') if verb == 'draag' else CONTENT.text('handle_print_4'))
        return True
    if verb == 'draag':
        print(item.hint)
        return True
    site = item_sites(code).get(game.s['room'])
    if site is None:
        print(item.hint)
        return True
    if code == 'amulet':
        if accepted(game, site.scene):
            if available_now(game, site):
                quest = game.s['foundation'].setdefault(site.scene.quest, {})
                if not quest.get('presence_located'):
                    quest['presence_located'] = True
                    game.save()
                direction = {'noord': CONTENT.text('handle_direction_noord'), 'zuid': CONTENT.text('handle_direction_zuid'), 'west': CONTENT.text('handle_direction_west')}[site.direction]
                print(CONTENT.text('handle_print', direction=direction, direction_2=site.direction, command=site.command))
            else:
                print(CONTENT.text('handle_print_5_message', hours_text=hours_text(site)))
        return True
    if code == 'mantel':
        scene, entry, exit_text = site
        if accepted(game, scene):
            print(entry)
            print(scene.text)
            print(exit_text)
            record_source(game, scene)
    elif accepted(game, site):
        print(site.text)
        record_source(game, site)
    return True
