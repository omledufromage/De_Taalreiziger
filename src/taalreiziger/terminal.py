#!/usr/bin/env python3
"""Offline terminal client for De Taalreiziger. Browser client is retired/inactive."""
from __future__ import annotations
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

import argparse
from copy import deepcopy
import sys
import json
import os
import random
import re
import shutil
import uuid
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format
from datetime import datetime, timezone
from pathlib import Path
from taalreiziger.paths import DATA_DIR
from taalreiziger.records import objects
from taalreiziger.paths import PROJECT_ROOT, REPORTS_DIR, SAVES_DIR, SIDE_DIR
from taalreiziger import help_loader as game_help
from taalreiziger.engine import appearance, capacity, carried_items, doors, echo, guilds, lighting, local_maps, newbie, roaming_npcs, world_maps
from taalreiziger.terminal_colors import bold, dialogue, italic, named_entrance, styled
from taalreiziger.engine.harptos import date_on
from taalreiziger.engine.world_clock import advance_clock, clean_clock, daylight_text, is_night, weather_info
from taalreiziger.language.answer_quality import grade, normalize, strip_article
from taalreiziger.quests.discovery import person_names
from taalreiziger.language import person_names as person_names_text
from taalreiziger.engine import advancement
from taalreiziger.engine import needs
from taalreiziger.engine import reward_perks
from taalreiziger.engine import campaign_rewards
from taalreiziger.story import campaign_journal
from taalreiziger.language import handbook
from taalreiziger.story import marches_ride
from taalreiziger.engine import magic_items
from taalreiziger.story import marches_world_state
from taalreiziger.quests import guild_work
from taalreiziger.quests import guild_techniques
from taalreiziger.quests import river_ferry
from taalreiziger.quests import riverward_water
from taalreiziger.quests import adbar_tool_loan
from taalreiziger.engine import journey_progress
from taalreiziger.engine import class_actions
from taalreiziger.engine import foundation
from taalreiziger.language import followup_practice
from taalreiziger.language import language_practice
from taalreiziger.engine import geography
from taalreiziger.quests import institution_tasks
from taalreiziger.engine import journey_planner
from taalreiziger.engine import transit
from taalreiziger.engine import natural_commands
from taalreiziger.quests import regional_tasks
from taalreiziger.quests import narrative_cases
from taalreiziger.quests import quest_system
from taalreiziger.engine import player_reports
from taalreiziger.engine import numbers_help
from taalreiziger.engine import side_column
from taalreiziger.engine import bank
from taalreiziger.engine.professions import RACES, SPECIALISATIONS

ROOT = PROJECT_ROOT
RELEASE = json.loads((DATA_DIR / 'world_manifest.json').read_text(encoding='utf8'))['game_release']
SAVES = SAVES_DIR
MELDINGEN = REPORTS_DIR
BACKUPS = SAVES / 'backups'
WORLD = json.loads((DATA_DIR / 'world_export.json').read_text(encoding='utf8'))
NOUNS = json.loads((DATA_DIR / 'noun_lexicon.json').read_text(encoding='utf8'))
SENTENCE_MODELS = json.loads((DATA_DIR / 'sentence_models.json').read_text(encoding='utf8'))
SCHOOL = json.loads((DATA_DIR / 'school_export.json').read_text(encoding='utf8'))
ROOM_SETTINGS = json.loads((DATA_DIR / 'room_settings.json').read_text(encoding='utf8'))['rooms']
GEOGRAPHY_REGISTRY = json.loads((DATA_DIR / 'geography_registry.json').read_text(encoding='utf8'))['settlements']
LEGACY_REGISTRY = json.loads((DATA_DIR / 'legacy_region_registry.json').read_text(encoding='utf8'))
LEARNING_CONTEXTS = {
    'modern_practice': CONTENT.text('learning_contexts_modern_practice'),
    'historical_exhibit': CONTENT.text('learning_contexts_historical_exhibit'),
    'fictional_book': CONTENT.text('learning_contexts_fictional_book'),
    'literary_study': CONTENT.text('learning_contexts_literary_study'),
    'research_simulation': CONTENT.text('learning_contexts_research_simulation'),
    'original_practice_world': CONTENT.text('learning_contexts_original_practice_world'),
}
LEGACY_AREAS = {
    entry['legacy_area_id']: entry['access_mode']
    for entry in [*LEGACY_REGISTRY['entries'], LEGACY_REGISTRY['wilderness']]
}
SETTING_COLORS = {'urban': '15', 'forest': '28', 'woodland': '120', 'mountain': '94', 'countryside': '180', 'water': '33'}
SETTING_LABELS = {'urban': CONTENT.text('setting_labels_urban'), 'forest': 'bos', 'woodland': CONTENT.text('setting_labels_woodland'), 'mountain': 'bergen', 'countryside': 'platteland', 'water': CONTENT.text('setting_labels_water')}
def colorize_room_name(room):
    name=room['name']
    typ=ROOM_SETTINGS.get(room['id'], 'urban')
    return styled(name, CONTENT.text('colorize_room_name_return', value=SETTING_COLORS[typ]))
def colorize_level(level):
    return styled(CONTENT.text('colorize_level_return', level=level), '1;31')
ROOMS = {r['id']: r for r in WORLD['rooms']}
ROAMING_NPCS = roaming_npcs.load_routes(
    DATA_DIR / 'npcs', ROOMS,
    doors.BY_EDGE.keys() | {frozenset(edge) for edge in quest_system.ENTRY_REQUIREMENTS},
)
AREAS = {a['id']: a for a in WORLD['areas']}
DISTRICTS = {d['id']: d for d in WORLD['districts']}
DISTRICTS = {d['id']: d for d in WORLD['districts']}
DIRS = {'n': 'noord', 'z': 'zuid', 'o': 'oost', 'w': 'west'}
QUIT_COMMANDS = {'stop', 'quit', 'exit', 'afsluiten'}
ANIMALS = [CONTENT.text('animals_1'), CONTENT.text('animals_2'), CONTENT.text('animals_3'), CONTENT.text('animals_4'), CONTENT.text('animals_5')]

# Specify distinct meanings when the shared English label would accept an
# answer from another context. Unqualified entries retain existing synonyms.
QUIZ_SENSES = {
    ('shower', 'de bui'): CONTENT.text('quiz_senses'),
    ('shower', 'de douche'): CONTENT.text('quiz_senses_2'),
    ('cold', 'de koude'): CONTENT.text('quiz_senses_3'),
    ('cold', 'de verkoudheid'): CONTENT.text('quiz_senses_4'),
    ('conductor', 'de dirigent'): CONTENT.text('quiz_senses_5'),
    ('conductor', 'de conducteur'): CONTENT.text('quiz_senses_6'),
    ('policy', 'de polis'): CONTENT.text('quiz_senses_7'),
    ('policy', 'het beleid'): CONTENT.text('quiz_senses_8'),
    ('notice', 'de opzeg'): CONTENT.text('quiz_senses_9'),
    ('notice', 'het bericht'): CONTENT.text('quiz_senses_10'),
    ('cousin', 'de neef'): CONTENT.text('quiz_senses_11'),
    ('cousin', 'de nicht'): CONTENT.text('quiz_senses_12'),
}

ROOM_EN_START = {
    CONTENT.text('room_intro_1'): CONTENT.text('room_en_start_je_komt_aan_en_zoekt_de_juiste_ingang'),
    CONTENT.text('room_intro_2'): CONTENT.text('room_en_start_een_medewerker_geeft_uitleg_over_de_plek'),
    CONTENT.text('room_intro_3'): CONTENT.text('room_en_start_je_wacht_op_je_beurt_en_luistert_naar_een_gesprek'),
    CONTENT.text('room_intro_4'): CONTENT.text('room_en_start_een_bord_wijst_de_weg_naar_een_volgende_ruimte'),
    CONTENT.text('room_intro_5'): CONTENT.text('room_en_start_je_ontdekt_een_opdracht_om_een_woord_te_gebruiken'),
    CONTENT.text('room_intro_6'): CONTENT.text('room_en_start_op_een_werktafel_liggen_enkele_voorwerpen'),
    CONTENT.text('room_intro_7'): CONTENT.text('room_en_start_je_stelt_een_vraag_en_krijgt_een_duidelijk_antwoord'),
    CONTENT.text('room_intro_8'): CONTENT.text('room_en_start_hier_ontmoet_je_iemand_uit_de_buurt'),
    CONTENT.text('room_intro_9'): CONTENT.text('room_en_start_je_leest_een_korte_aanwijzing_in_het_nederlands'),
    CONTENT.text('room_intro_10'): CONTENT.text('room_en_start_er_staan_rekken_met_spullen_die_je_kunt_benoemen'),
    CONTENT.text('room_intro_11'): CONTENT.text('room_en_start_twee_bezoekers_bespreken_een_praktisch_probleem'),
    CONTENT.text('room_intro_12'): CONTENT.text('room_en_start_een_gang_leidt_je_verder_door_de_wijk'),
    CONTENT.text('room_intro_13'): CONTENT.text('room_en_start_hier_staat_een_bord_met_lokale_regels'),
    CONTENT.text('room_intro_14'): CONTENT.text('room_en_start_je_oefent_nieuwe_werkwoordsvormen'),
    CONTENT.text('room_intro_15'): CONTENT.text('room_en_start_je_krijgt_een_tip_voor_een_volgende_opdracht'),
    CONTENT.text('room_intro_16'): CONTENT.text('room_en_start_je_bekijkt_de_wijk_voordat_je_verder_reist'),
}
COMMON_PHRASES = {'kijk eens goed rond': CONTENT.text('common_phrases_kijk_eens_goed_rond'), 'wat heb je nodig': CONTENT.text('common_phrases_wat_heb_je_nodig'), 'in de buurt': 'nearby', 'je ziet': CONTENT.text('common_phrases_je_ziet'), 'je bent': CONTENT.text('common_phrases_je_bent'), 'ik heb dorst': CONTENT.text('common_phrases_ik_heb_dorst'), 'ik heb honger': CONTENT.text('common_phrases_ik_heb_honger')}

def fresh():
    return dict(room='r0_0_0', visited=['r0_0_0'], inventory=[], wear=appearance.starter_wear(), clothingInitialized=True, done=[],score={},
                attempted=0, correct=0, quizIndex=0, notes=[],storyStages={},storyChoices={},
                storyRewards=[],chapterRewards=[],encounterStages={},encounterChoices={},
                ending=None, schoolProgress={},sentenceProgress={},savedWords=[],
                magicSettings={'highlight':'off','help':'independent','nouns':True},
                profile={'name':CONTENT.text('fresh_return_profile_name'),'gender':'unspecified','race':'mens','specialisation':'ontdekkingsreiziger'},
                wilderness={'tips':True,'thirst':0,'hunger':0,'turns':0,'apples':0,'water':0,**needs.DEFAULTS},
                lighting=lighting.fresh(), worldClock={'day':0,'minute':480},promptMode='standaard',acceptedQuests=[],trackedQuest=None,
                foundation=foundation.fresh())


def quest_lookup(qid):
    for room in ROOMS.values():
        for q in room.get('quests',[]):
            if q['id']==qid:return room,q
    return None

def room_directions(r):
    return ''.join({'noord':CONTENT.text('room_directions_return_noord'),'zuid':CONTENT.text('room_directions_return_zuid'),'oost':CONTENT.text('room_directions_return_oost'),'west':CONTENT.text('room_directions_return_west')}[d] for d in ['noord','zuid','oost','west'] if d in r['exits']) or '—'

def prompt_text(s,r):
    mode=s.get('promptMode','standaard')
    if mode=='uit':return '>> '
    c = clean_clock(s.get('worldClock'))
    current = date_on(c['day'])
    weather = weather_info(s,r['area'])[0].split(' · ')[-1]
    t=f"{c['minute']//60:02d}:{c['minute']%60:02d}"
    directions=' '.join({'noord':CONTENT.text('prompt_text_directions_noord'),'zuid':CONTENT.text('prompt_text_directions_zuid'),'oost':CONTENT.text('prompt_text_directions_oost'),'west':CONTENT.text('prompt_text_directions_west')}[d] for d in ['noord','zuid','oost','west'] if d in r['exits']) or '—'
    if mode=='minimaal':return CONTENT.text('prompt_text_return', t=t, weather=weather, directions=directions)
    first=CONTENT.text('prompt_text_first', label=current.label, t=t, season=current.season, weather=weather, directions=directions)
    tracked=s.get('trackedQuest')
    label=quest_system.label(tracked,quest_lookup) if tracked else None
    if not label and foundation.parcel_held(s):label=foundation.status_label()      # the starting delivery is not a tracked quest
    elif not label:label=CONTENT.text('prompt_text_label')
    elif quest_system.done(s,tracked):label='✓ '+label
    else:label+=' '+quest_system.progress(s,tracked)
    need_words=needs.prompt_words(s)
    second=CONTENT.text('prompt_text_second', needs=need_words, label=label) if need_words else CONTENT.text('prompt_text_second_no_needs', label=label)
    if mode=='uitgebreid':second+=CONTENT.text('prompt_text', value=len(s['visited']), value_2=len(ROOMS), value_3=s['correct'], value_4=s['attempted'], value_5=len(s['acceptedQuests']))
    return first+'\n'+second+'\n>> '

def quest_action(g,raw):
    return quest_system.handle(g,raw,quest_lookup)

class SaveLoadError(ValueError):
    """A character file cannot be opened safely."""


def read_save(path):
    try:
        env = json.loads(path.read_text(encoding='utf8'))
    except OSError as error:
        raise SaveLoadError(CONTENT.text('read_save_2')) from error
    except (ValueError, RecursionError) as error:
        raise SaveLoadError(CONTENT.text('read_save_3')) from error
    if (not isinstance(env, dict) or env.get('format') != 'de-taalreiziger-save'
            or env.get('version') != 6 or not isinstance(env.get('state'), dict)):
        raise SaveLoadError(CONTENT.text('read_save'))
    return env['state']


def load(slot):
    saved = read_save(SAVES / (slot + CONTENT.text('load_saved')))
    room = saved.get('room')
    if not isinstance(room, str) or room not in ROOMS:
        raise SaveLoadError(CONTENT.text('load_2'))
    out = fresh()
    repairable = {'wilderness', 'worldClock', 'promptMode', 'acceptedQuests'}
    for key, default in out.items():
        if key in saved and key not in repairable and default is not None:
            if type(saved[key]) is not type(default):
                raise SaveLoadError(CONTENT.text('load', key=key))
    out.update(saved)
    if not saved.get('clothingInitialized'):
        out['wear'] = appearance.starter_wear() | out['wear']
    if not isinstance(out.get('wilderness'),dict):out['wilderness']={}
    needs.repair(out['wilderness'])
    for key,val in fresh()['wilderness'].items():out['wilderness'].setdefault(key,val)
    for key in ('thirst', 'hunger', 'turns', 'apples', 'water'):
        if type(out['wilderness'][key]) is not int:
            raise SaveLoadError(CONTENT.text('load_3'))
    try:
        out['worldClock'] = clean_clock(out.get('worldClock'))
    except OverflowError as error:
        raise SaveLoadError(CONTENT.text('load_4')) from error
    if out.get('promptMode') not in ('minimaal','standaard','uitgebreid','uit'):out['promptMode']='standaard'
    if not isinstance(out.get('acceptedQuests'), list):
        out['acceptedQuests'] = []
    known_quests = quest_system.all_ids(ROOMS)
    out['acceptedQuests'] = list(dict.fromkeys(
        qid for qid in out['acceptedQuests'] if isinstance(qid, str) and qid in known_quests
    ))
    if out.get('trackedQuest') not in out['acceptedQuests']:
        out['trackedQuest'] = None
    out.setdefault('magicSettings',{}).setdefault('nouns',True)
    if out['magicSettings'].setdefault('echo', echo.DEFAULT_MODE) not in echo.MODES:
        out['magicSettings']['echo'] = echo.DEFAULT_MODE
    if out['magicSettings'].setdefault('sidePages', side_column.DEFAULT_MODE) not in side_column.MODES:
        out['magicSettings']['sidePages'] = side_column.DEFAULT_MODE
    try:
        foundation.clean(out)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
        raise SaveLoadError(CONTENT.text('load_5')) from error
    return out


def persist(slot,s):
    SAVES.mkdir(exist_ok=True); BACKUPS.mkdir(exist_ok=True)
    dest=SAVES/(slot+CONTENT.text('persist_dest'))
    if dest.exists():
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        shutil.copy2(dest,BACKUPS/(slot+'_'+stamp+CONTENT.text('persist')))
    env={'format':'de-taalreiziger-save','version':6,'game':CONTENT.text('persist_env_game'),
         'slot':slot,'savedAt':datetime.now(timezone.utc).isoformat(),'state':s}
    tmp=SAVES/('.'+slot+'.'+str(os.getpid())+CONTENT.text('persist_tmp'))
    try:
        with tmp.open('w',encoding='utf8') as fh:
            json.dump(env,fh,indent=2,ensure_ascii=False);fh.flush();os.fsync(fh.fileno())
        os.replace(tmp,dest)
    finally:tmp.unlink(missing_ok=True)
    old=sorted(BACKUPS.glob(slot+CONTENT.text('persist_old')))
    for path in old[:-10]:path.unlink()


# Conservative POS hints: do not assume every lexicon homograph is a noun.
NOUN_DETERMINERS = {'de','het','een','die','deze','dit','dat','mijn','jouw','je','zijn','haar','onze','ons','uw','hun','geen','elk','elke','ieder','iedere','sommige','veel','weinig','alle','beide','zulke','zo’n'}
NOUN_ADJECTIVES = {'grote','kleine','oude','nieuwe','mooie','rode','groene','blauwe','witte','zwarte','hoge','lage','lange','korte','jonge','belangrijke','drukke','rustige','brede','smalle','houten','stenen','warme','koude','eerste','tweede','derde','lokale','verschillende','bijzondere','bekende','onbekende','andere','enkele','vele','goede','slechte','sterke','zwakke','snelle','langzame','gezellige','donkere','lichte','rijpe','gewone'}
NOUN_HOMOGRAPHS = {'bij','meer','weg','weer','werk','vraag','vragen','eten','licht','pad','was','zijn','haar','ons','morgen','vroeg','laat','recht','links','rechts','open','dicht','goed','fout','voor','onder','tussen','over','rond','langs','binnen','buiten'}
NOUN_HOMOGRAPHS.update({'bergen', 'bewijs', 'boek', 'druk', 'overleg', 'plaats', 'plan', 'reis', 'vertrek'})
NOUN_VERB_INFINITIVES = {'bergen', 'drinken', 'eten', 'vragen'}
NOUN_MODAL_VERBS = {
    'kan', 'kun', 'kunnen', 'kon', 'konden', 'mag', 'mogen', 'mocht', 'mochten',
    'moet', 'moeten', 'moest', 'moesten', 'wil', 'willen', 'wilde', 'wilden',
    'zou', 'zouden', 'zal', 'zullen',
}
NOUN_SUBJECT_PRONOUNS = {'ik', 'jij', 'hij', 'zij', 'ze', 'wij', 'we', 'jullie', 'u'}
NOUN_BLOCKERS = {'ik','jij','je','hij','zij','ze','wij','we','jullie','u','men','er','hier','daar','niet','nooit','al','nog','heel','erg','ook','net','wel','zou','zouden','kan','kunnen','kon','konden','moet','moeten','mag','mogen','wil','willen','zal','zullen','heb','hebt','heeft','hebben','had','hadden','ben','bent','is','zijn','was','waren','word','wordt','worden','werd','werden','te'}

def noun_decision(words, i, lexicon=NOUNS):
    key=words[i].lower(); entry=lexicon.get(key)
    if not entry:return None
    prev=words[i-1].lower() if i else ''
    nex=words[i+1].lower() if i+1<len(words) else ''
    j = i - 1
    while j >= max(0, i - 2) and words[j].lower() in NOUN_ADJECTIVES:
        j -= 1
    determiner = words[j].lower() if j >= 0 else ''
    det = determiner in NOUN_DETERMINERS
    needs_context = entry.get('contextRequired') or key in NOUN_HOMOGRAPHS
    if not det and (needs_context or prev in NOUN_BLOCKERS or key in NOUN_BLOCKERS):return None
    if not det and nex=='te':return None
    alternative = entry.get('alternativeArticle')
    if needs_context and determiner in {'de', 'het'} and determiner not in {entry['article'], alternative}:
        return None
    if key in NOUN_VERB_INFINITIVES and determiner in {'het', 'je'} and j == i - 1 and j > 0:
        preceding = words[j - 1].lower()
        if preceding in NOUN_SUBJECT_PRONOUNS and j > 1:
            preceding = words[j - 2].lower()
        if preceding in NOUN_MODAL_VERBS:
            return None
    if alternative and determiner not in {entry['article'], alternative}:
        return None
    article = alternative if determiner == alternative else entry['article']
    return article,entry

def mark_nouns(text, enabled=True):
    """Conservative noun annotation. Unknown/ambiguous POS is deliberately not marked."""
    if not enabled or not os.isatty(1) or os.getenv('NO_COLOR') is not None:return text
    ansi={'de':'\033[4;32m','het':'\033[4;36m'}
    matches=list(re.finditer(CONTENT.text('mark_nouns_matches'),text))
    words = []
    indexes = []
    last = 0
    for match in matches:
        if text[last:match.start()].strip():
            words.append('')
        indexes.append(len(words))
        words.append(match.group())
        last = match.end()
    output = []
    last = 0
    for index, match in zip(indexes, matches):
        output.append(text[last:match.start()])
        result = noun_decision(words, index)
        output.append(ansi[result[0]] + match.group() + '\033[0m' if result else match.group())
        last = match.end()
    output.append(text[last:]);return ''.join(output)

def article_for_feature(feature):
    return objects.fixture(feature)['nl'].split(' ', 1)[0]

def npc_names(room):
    return person_names(room)


class Game:
    def __init__(self, slot, *, autosave=True):
        self.slot = slot
        self.s = load(slot)
        newbie.retire(self.s)
        self.autosave = autosave
        self.previous_room = self.s['room']
        self.previous_clock = self.s['worldClock'].copy()
    @property
    def room(self):return ROOMS[self.s['room']]
    @property
    def wild(self):return self.s['wilderness']
    def save(self, *, commit=False):
        now = self.s['worldClock']
        if now != self.previous_clock and lighting.room_mode(self.room) == 'outdoor':
            if is_night(now) != is_night(self.previous_clock):
                print(CONTENT.text('save_print_2') if is_night(now) else CONTENT.text('save_print_3'))
        if (now != self.previous_clock and self.previous_room == self.room['id']
                and lighting.visibility(self.s, self.room)):
            for notice in roaming_npcs.notices(ROAMING_NPCS, self.room['id'], self.previous_clock, now):
                print(notice)
        self.previous_clock = now.copy()
        self.previous_room = self.room['id']
        appearance.notify(self.s)
        if notice := lighting.expire(self.s):
            print(notice)
        outcomes = class_actions.finish(self.s)
        if newbie.retire(self.s):
            print(CONTENT.text('save_print'))
        if self.autosave or commit:
            persist(self.slot, self.s)
        for outcome in outcomes:
            print(outcome)

    def room_name(self, room_id):
        return ROOMS[room_id]['name']

    def room_region(self, room_id):
        return AREAS[ROOMS[room_id]['area']]['name']

    def show_class_actions(self):
        if class_actions.available(self.s, advancement.active_classes(self.s)):
            print(CONTENT.text('show_class_actions_print_message', value=self.interaction_hint(CONTENT.text('show_class_actions_print_2'))))
    def animal(self):
        r=self.room
        if r['area']!=33:return ''
        n=self.wild['turns']
        return ANIMALS[(r['wx']+2*r['wy']+n//3)%len(ANIMALS)] if (r['wx']+r['wy']+n)%4==0 else ''
    def moving_people(self, room):
        return roaming_npcs.present(ROAMING_NPCS, room['id'], self.s['worldClock'])

    def people(self, room):
        resident = [room] if room['npc'] else []
        return resident + self.moving_people(room)

    def interaction_hint(self, *commands):
        if not newbie.enabled(self.s):
            return ''
        return CONTENT.text('interaction_hint',
                            commands=' · '.join(italic(command) for command in commands))

    def show_room_exits(self):
        r = self.room
        exits = [direction for direction in DIRS.values() if direction in r['exits']]
        if any(direction not in DIRS.values() for direction in r['exits']):
            exits.append(named_entrance(CONTENT.text('show_room_exits')) + self.interaction_hint('kaart'))
        if exits:
            print(CONTENT.text('show_room_exits_print_3_message', bold=bold(CONTENT.text('show_room_exits_print_5')), value=CONTENT.text('show_room_exits_print_4').join(exits)))

    def look(self, *, arriving=False):
        r=self.room
        heading=colorize_room_name(r)+' ['+AREAS[r['area']]['name']+']'
        print(CONTENT.text('look_print_20_message', heading=heading, colorize_level=colorize_level(r['level'])))
        if not lighting.visibility(self.s, r):
            self.show_darkness()
            self.show_room_exits()
            return
        context = r.get('learning_context') or LEGACY_AREAS.get(r['area'])
        if context:
            print(CONTENT.text('look_print_9_message', value=LEARNING_CONTEXTS[context]))
        nouns_enabled = self.s.get('magicSettings', {}).get('nouns', True)
        print(mark_nouns(r['intro'], nouns_enabled))
        fixtures = [objects.fixture(key) for key in r.get('fixtures', ())]
        for fixture in fixtures:
            if fixture.get('action') == 'local_map':
                name = strip_article(fixture['nl'])
                print(mark_nouns(CONTENT.text('look_print_6', name=name), nouns_enabled)
                      + self.interaction_hint(CONTENT.text('look_print_7', name=name)))

        self.show_room_exits()

        feature = r.get('feature')
        feature_name = objects.fixture(feature)['nl'] if feature else None
        for item in (r['item'], *r.get('items', ())):
            if not item['collectible'] and item['nl'] == feature_name:
                continue
            if item['collectible'] and item['id'] in objects.carried_ids(self.s):
                continue
            name = strip_article(item['nl'])
            verb = 'neem' if item['collectible'] else 'onderzoek'
            label = item['nl'] + lighting.item_tags(item)
            print(item.get('presence', CONTENT.text('item_visible', label=label)) + self.interaction_hint(f'{verb} {name}'))
        for fixture in fixtures:
            if fixture.get('action') != 'local_map':
                print(CONTENT.text('look_print_4', value=fixture['nl'])
                      + self.interaction_hint('onderzoek ' + strip_article(fixture['nl'])))
        if feature_name:
            commands = [CONTENT.text('look_commands_1', feature=feature)]
            if feature == 'appelboom':
                commands.append(CONTENT.text('look'))
            elif feature in ('bron', 'waterput'):
                commands.append('vul fles')
            print(CONTENT.text('look_print_2', feature_name=feature_name) + self.interaction_hint(*commands))
        for target in dict.fromkeys(r['exits'].values()):
            status = doors.status(self.s, r['id'], target)
            if status in ('dicht', 'op slot'):
                door = doors.BY_EDGE[frozenset((r['id'], target))]
                verb = 'open' if status == 'dicht' else 'ontgrendel'
                hint = self.interaction_hint(f'{verb} {door.name}')
                print(CONTENT.text('look_print_5', value=named_entrance(door.name), status=status) + hint)
        if animal := self.animal():
            print(CONTENT.text('look_print_15_message', animal=animal))
        for person in self.moving_people(r):
            name = person['npc']
            print(CONTENT.text('look_print_3', name=name) + self.interaction_hint('praat ' + person_names_text.mid_sentence(name)))
        if r.get('npc'):
            commands = ['praat ' + person_names_text.mid_sentence(r['npc'])]
            words = r['dialogue']
            if r['id'] in foundation.SHOP_ROOMS or r['id'] in foundation.RIDE_STABLES:
                commands.insert(0, 'prijzen')
                if arriving and not words.startswith(('Welkom', 'Goedendag')):
                    words = CONTENT.text('look_words') + words
            separator = self.interaction_hint(*commands) + '\n'
            print(CONTENT.text('look_print_11_message', dialogue=dialogue(r['npc'].upper(), mark_nouns(words, nouns_enabled), separator=separator)))
            if arriving:
                guilds.greet(self)
        if scene := quest_system.local_scene(self):
            print(scene)
        quest_system.show_openings(self, quest_lookup)
        magic_items.local_hint(self)
        if r['id'] in foundation.GUILDS:
            print(CONTENT.text('look_print_12_message', value=self.interaction_hint(CONTENT.text('look_print_16'), 'werk', CONTENT.text('look_print_17'))))
        elif r['id'] in foundation.RECOVERY_SITES and purse.purse_value(self.s['foundation']) < economy_amount('other', 'recovery.notice_threshold', 'amount'):
            print(CONTENT.text('look_print_18_message', value=self.interaction_hint('werk nood')))
        if r['id'] == 'fd_wd_gate' and not quest_system.done(self.s, quest_system.STARTER_ID):
            print(CONTENT.text('look_print_13_message', value=self.interaction_hint(CONTENT.text('look_print_19'))))
        if self.s['foundation'].get('transit'):
            destination = self.s['foundation']['transit']['journey']['to']
            print(CONTENT.text('look_print', value=foundation.destination_name(destination)))
        self.show_class_actions()

    def move(self,direction, *, quiet=False):
        r=self.room;target=r['exits'].get(direction)
        if not target:print(CONTENT.text('move_print_2'));return
        if target not in ROOMS:print(CONTENT.text('move_print_3'));return
        if doors.blocked(self.s, r['id'], target):
            print(doors.move_hint(self.s, r['id'], target))
            return
        required = quest_system.blocked_entry(self.s, r['id'], target)
        if required:
            print(CONTENT.text('move_print_5_message', value=quest_system.label(required, quest_lookup)))
            return
        if (not self.s['foundation'].get('transit')
                and not geography.local_learning_transition(r, ROOMS[target])):
            minutes = geography.walking_minutes(r, direction, save=self.s)
            advance_clock(self.s, minutes)
            if not quiet and direction in r.get('walk_minutes', {}):
                print(CONTENT.text('move_print', value=minutes // 60, value_2=minutes % 60))
        self.s['room']=target
        if target not in self.s['visited']:self.s['visited'].append(target)
        if ROOMS[target]['area']==33:
            self.wild['turns']+=1
            if self.wild['turns']%3==0:self.wild['thirst']=min(100,self.wild['thirst']+3)
            if self.wild['turns']%5==0:self.wild['hunger']=min(100,self.wild['hunger']+2)
        self.save()
        if not quiet:
            self.look(arriving=True)
        return True

    def walk_known(self, name):
        if self.s['foundation'].get('transit'):
            print(CONTENT.text('walk_known_print_2'))
            return
        if not name:
            print(CONTENT.text('walk_known_print_3'))
            return
        avoid_stairs = name.endswith(' vermijd trappen')
        if avoid_stairs:
            name = name.removesuffix(' vermijd trappen')
        target = next((room for room, city in foundation.STOP_NAMES.items()
                       if normalize(city) == normalize(name)), None)
        if not target or target not in self.s['visited']:
            print(CONTENT.text('walk_known_print_4'))
            return
        origin = self.s['room']
        if origin == target:
            print(CONTENT.text('walk_known_print_5'))
            return
        if ROOMS[origin]['area'] in LEGACY_AREAS or ROOMS[origin].get('learning_context'):
            print(CONTENT.text('walk_known_print_6'))
            return
        route = journey_planner.find_route(
            origin, target, ROOMS, LEGACY_AREAS,
            lambda start, dest: quest_system.blocked_entry(self.s, start, dest),
            avoid_stairs=avoid_stairs, save=self.s, known_only=True,
        )
        if route is None:
            print(CONTENT.text('walk_known_print_7'))
            return

        for step in route:
            if not self.move(step.command.removeprefix('ga '), quiet=True):
                print(CONTENT.text('walk_known_print_8'))
                self.look()
                return
        hours, minutes = divmod(sum(step.minutes for step in route), 60)
        print(CONTENT.text('walk_known_print', value=foundation.destination_name(target), hours=hours, minutes=minutes))
        self.look(arriving=True)

    def map(self, subject=''):
        if subject in ('naar', 'zoek') or subject.startswith(('naar ', 'zoek ')):
            action, _, name = subject.partition(' ')
            self.map_destination(name, show_matches=action == 'zoek')
            return
        if subject == 'wijk' or subject.startswith('wijk '):
            code = subject.removeprefix('wijk').strip()
            district = DISTRICTS.get(code) if code else DISTRICTS[self.room['district']]
            if not district:
                print(CONTENT.text('map_print'))
                return
            anchor = self.s['room'] if not code else district['hub']
            if anchor not in district['rooms']:
                anchor = district['rooms'][0]
            self.map_area(district['area'], anchor, scope='wijk')
            return
        if subject:
            if subject == 'stad':
                area = self.room['area']
                anchor = next((stop for stop in foundation.STOP_NAMES if ROOMS[stop]['area'] == area), self.s['room'])
            else:
                anchor = next((stop for stop, city in foundation.STOP_NAMES.items()
                               if normalize(city) == normalize(subject)), None)
                if not anchor:
                    print(CONTENT.text('map_print_2'))
                    return
                area = ROOMS[anchor]['area']
            self.map_area(area, anchor)
            return

        for key in self.room.get('fixtures', ()):
            fixture = objects.fixture(key)
            if fixture.get('action') == 'local_map':
                print(local_maps.draw(fixture, ROOMS, self.room['id']))
                return
        self.map_area(self.room['area'], self.room['id'], scope='lokaal')
        print()
        self.show_exits()

    def map_area(self, area, anchor, *, scope='stad'):
        district = DISTRICTS[ROOMS[anchor]['district']]
        title = AREAS[area]['name']
        if scope != 'stad':
            title += ' · ' + district['name']
        print(bold(CONTENT.text('map_area_print_4') + title))
        if context := LEGACY_AREAS.get(area):
            print(LEARNING_CONTEXTS[context])
        if scope == 'stad' and (layout := world_maps.SETTLEMENT_LAYOUTS.get(area)):
            print(local_maps.draw(layout, ROOMS, self.s['room'], gap=4))
        else:
            covered = AREAS[area]['rooms'] if scope == 'stad' else district['rooms']
            panel = world_maps.compass_panel(ROOMS, LEGACY_AREAS, anchor, covered)
            world_maps.neighborhood(ROOMS, LEGACY_AREAS, panel, self.s, show_current_exits=scope != 'lokaal')
        if scope == 'stad':
            print()
            print(CONTENT.text('map_area_print_3'))
            for key in AREAS[area]['districts']:
                part = DISTRICTS[key]
                print(CONTENT.text('map_area_print_2', value=part['name'], key=key))
            if len(AREAS[area]['districts']) > 1:
                print(CONTENT.text('map_area_print_5'))
                world_maps.district_connections(ROOMS, AREAS[area], DISTRICTS, LEGACY_AREAS, self.s)
            print(CONTENT.text('map_area_print', value=ROOMS[anchor]['name'], anchor=anchor))
        elif scope == 'lokaal':
            print(CONTENT.text('map_area_print_6'))

    def map_destination(self, name, *, show_matches=False):
        if not name:
            print(CONTENT.text('map_destination_print_4'))
            return
        needle = normalize(name)
        stop = next((key for key, city in foundation.STOP_NAMES.items() if normalize(city) == needle), None)
        if name in ROOMS and not show_matches:
            matches = [name]
        elif stop and not show_matches:
            matches = [stop]
        else:
            exact = [key for key, room in ROOMS.items() if normalize(room['name']) == needle]
            matches = exact if exact and not show_matches else [
                key for key, room in ROOMS.items()
                if needle in normalize(room['name']) or needle in key
            ]
        if not matches:
            print(CONTENT.text('map_destination_print_5'))
            return
        if show_matches or len(matches) > 1:
            for key in matches[:25]:
                room = ROOMS[key]
                print(CONTENT.text('map_destination_print_2', value=room['name'], value_2=AREAS[room['area']]['name'], key=key))
            if len(matches) > 25:
                print(CONTENT.text('map_destination_print_3', value=len(matches)))
            return
        target, = matches
        print(bold(CONTENT.text('map_destination_print', value=self.room['name'], value_2=ROOMS[target]['name'])))
        snapshot = deepcopy(self.s)
        journey_planner.show(self.s['room'], target, ROOMS, LEGACY_AREAS,
                             lambda a, b: quest_system.blocked_entry(snapshot, a, b),
                             save=snapshot, map_view=True)

    def show_exits(self):
        r = self.room
        print(CONTENT.text('show_exits_print_4_message', value=r['name']))
        if r.get('learning_context'):
            print(LEARNING_CONTEXTS[r['learning_context']])
        print(bold(CONTENT.text('show_exits_print_5')))
        for direction, target in r['exits'].items():
            markers = []
            if geography.exit_medium(r['id'], direction, target, LEGACY_AREAS, ROOMS) == 'curated':
                markers.append('leerdoorgang')
            door_status = doors.status(self.s, r['id'], target)
            if door_status:
                door = doors.BY_EDGE[frozenset((r['id'], target))]
                markers.extend((named_entrance(door.name), door_status))
            if quest_system.blocked_entry(self.s, r['id'], target):
                markers.append(CONTENT.text('show_exits_2'))
            if direction in r.get('walk_minutes', {}):
                hours, minutes = divmod(geography.walking_minutes(r, direction, save=self.s), 60)
                markers.append(CONTENT.text('show_exits', hours=hours, minutes=minutes))
            if direction in r.get('stairs_exits', ()):
                markers.append('trap')
            command = direction if direction in DIRS.values() else named_entrance(f'ga {direction}')
            print(CONTENT.text('show_exits_print_2', command=command, value=ROOMS[target]['name']) + CONTENT.text('show_exits_print_6').join(CONTENT.text('show_exits_print_3', label=label) for label in markers))
        trip = self.s['foundation'].get('transit')
        if trip:
            destination = foundation.destination_name(trip['journey']['to'])
            print(CONTENT.text('show_exits_print', destination=destination))
    def take_item(self, subject):
        primary = self.room['item']
        placements = (primary, *self.room.get('items', ()))
        portable = [item for item in placements if item['collectible']]
        if not subject:
            available = [item for item in portable if item['id'] not in objects.carried_ids(self.s)]
            matches = available or portable or [primary]
        else:
            matches = [item for item in placements
                       if subject in (item['id'], normalize(item['nl']), strip_article(item['nl']))]
        if not matches:
            print(CONTENT.text('take_item_print_4'))
            return
        if len(matches) > 1:
            print(CONTENT.text('take_item_print_6_message', value=CONTENT.text('take_item_print_7').join((CONTENT.text('take_item_print_2', value=item['nl'], value_2=item['id']) for item in matches))))
            return
        item, = matches
        if not item['collectible']:
            print(CONTENT.text('take_item_print', value=item['nl'], value_2=item['nl']))
            return
        item_id = item['id']
        if item_id in objects.carried_ids(self.s):
            print(CONTENT.text('take_item_print_5'))
            return
        if not capacity.room_for(self.s):
            return
        self.s['inventory'].append(item_id)
        if reference := item.get('ref'):
            self.s.setdefault('inventory_refs', {})[item_id] = reference
        if item is primary:
            quest = 'find_' + self.room['id']
            if quest not in self.s['done']:
                self.s['done'].append(quest)
        self.save()
        tags = lighting.item_tags(item)
        if tags or not echo.act(self, 'neem', item=item):
            print(CONTENT.text('take_item_print_3'), item['nl'] + tags)

    def inspect_fixture(self, subject):
        for item in self.room.get('items', ()):
            if subject == item['id'] or strip_article(subject) == strip_article(item['nl']):
                if item['id'] in self.s['inventory']:
                    print(CONTENT.text('inspect_fixture_print', value=item['nl']))
                print(CONTENT.text('inspect_fixture_print_5_message', value=CONTENT.text('inspect_fixture_print_3', value=item['nl']), value_2=lighting.item_tags(item), value_3=item.get('description', '')))
                return True
        for key in self.room.get('fixtures', ()):
            fixture = objects.fixture(key)
            if strip_article(subject) != strip_article(fixture['nl']):
                continue
            if fixture.get('action') == 'local_map':
                print(bold(CONTENT.text('inspect_fixture_print_4')))
                print(local_maps.draw(fixture, ROOMS, self.room['id']))
            else:
                print(CONTENT.text('inspect_fixture_print_2', value=fixture['nl']) + fixture.get('description', ''))
            return True
        return False

    def look_direction(self, target):
        if target.startswith('naar het '):
            target = target.removeprefix('naar het ').removesuffix('en')
        direction = DIRS.get(target, target)
        if direction not in DIRS.values():
            print(CONTENT.text('look_direction_print_4'))
            return
        room_id = self.room['exits'].get(direction)
        if room_id is None:
            print(CONTENT.text('look_direction_print', direction=direction))
            return
        room = ROOMS[room_id]
        print(CONTENT.text('look_direction_print_2', direction=direction) + bold(room['name'] + CONTENT.text('look_direction_print_7')))
        if doors.blocked(self.s, self.room['id'], room_id) or quest_system.blocked_entry(self.s, self.room['id'], room_id):
            print(CONTENT.text('look_direction_print_5'))
        elif not lighting.visibility(self.s, room):
            print(CONTENT.text('look_direction_print_6'))
        else:
            people = self.people(room)
            for person in people:
                print(CONTENT.text('look_direction_print_3', value=person['npc']))
            if not people:
                print(CONTENT.text('look_direction_print_8'))

    def atlas(self, sheet=''):
        if sheet and sheet not in (*world_maps.SHEETS, 'diensten'):
            print(CONTENT.text('atlas_print_19'))
            return
        if sheet != 'diensten':
            for key in (sheet,) if sheet else world_maps.SHEETS:
                world_maps.regional(key, ROOMS, LEGACY_AREAS, self.s['room'])
            print(CONTENT.text('atlas_print_20'))
            print(CONTENT.text('atlas_print_21'))
            if sheet:
                world_maps.services(sheet, ROOMS, self.s)
                print(CONTENT.text('atlas_print_22'))
                return
        print(CONTENT.text('atlas_print_4'))
        print(CONTENT.text('atlas_print_5'))
        print(CONTENT.text('atlas_print_6'))
        visited=set()
        for origin in sorted(set(foundation.ROAD_LINKS) | set(foundation.PORTS) | set(foundation.RIDE_STABLES)):
            for dest, kind, medium, fare, hours in foundation.travel_services(origin, save=self.s):
                pair = (frozenset((origin, dest)), kind)
                if pair in visited:
                    continue
                visited.add(pair)
                label = {'coastal': 'kustboot', 'road': CONTENT.text('atlas_label_road', kind=kind), 'riding': CONTENT.text('atlas_label_riding')}[medium]
                print(CONTENT.text('atlas_print_3', value=foundation.destination_name(origin), value_2=foundation.destination_name(dest), label=label, fare=fare, hours=hours))
        print(CONTENT.text('atlas_print', FARE=river_ferry.FARE, MINUTES=river_ferry.MINUTES))
        print(CONTENT.text('atlas_print_2', value=len(foundation.STOP_NAMES)))
        print(CONTENT.text('atlas_print_7'))
        print(CONTENT.text('atlas_print_8'))
        print(CONTENT.text('atlas_print_9'))
        print(CONTENT.text('atlas_print_10'))
        print(CONTENT.text('atlas_print_11'))
        print(CONTENT.text('atlas_print_12'))
        print(CONTENT.text('atlas_print_13'))
        categories={'metropolis':'metropool','major_city':CONTENT.text('atlas_categories_major_city'),'trading_town':'handelsplaats',
                    'hamlet':'gehucht','fortress_city':'vestingstad','trading_city':'handelsstad',
                    'city_and_waypoint':CONTENT.text('atlas_categories_city_and_waypoint'),'mining_city':'mijnstad',
                    'port_city':'havenstad','town':'stadje','village':'dorp'}
        for city in sorted(GEOGRAPHY_REGISTRY,key=lambda c:(c['priority'],c['name'])):
            print(CONTENT.text('atlas_print_25_message', value=city['name'], value_2=categories[city['type']], value_3=city['parent_region']))
        print(CONTENT.text('atlas_print_14'))
        print(CONTENT.text('atlas_print_15'))
        print(CONTENT.text('atlas_print_16'))
        print(CONTENT.text('atlas_print_17'))
        print(CONTENT.text('atlas_print_18'))
    def plan_route(self, target, *, avoid_stairs=False):
        if self.s['foundation'].get('transit'):
            print(CONTENT.text('plan_route_print'))
            return
        snapshot = deepcopy(self.s)
        journey_planner.show(
            self.s['room'], target, ROOMS, LEGACY_AREAS,
            lambda origin, dest: quest_system.blocked_entry(snapshot, origin, dest),
            avoid_stairs=avoid_stairs, save=snapshot,
        )

    def plan_workpost(self):
        origin = self.s['room']
        if self.room['area'] in LEGACY_AREAS or self.s['foundation'].get('transit'):
            self.plan_route('fd_wd_guild')
            return
        snapshot = deepcopy(self.s)
        candidates = [room for room in foundation.GUILDS if ROOMS[room]['area'] == self.room['area']]
        routes = []
        for target in candidates or foundation.GUILDS:
            steps = journey_planner.find_route(origin, target, ROOMS, LEGACY_AREAS,
                                               lambda a, b: quest_system.blocked_entry(snapshot, a, b), save=snapshot)
            if steps is not None:
                routes.append((sum(step.price for step in steps), sum(step.minutes for step in steps), target))
        if not routes:
            print(CONTENT.text('plan_workpost_print'))
            return
        target = min(routes)[2]
        print(CONTENT.text('plan_workpost_print_2_message', value=self.room_name(target)))
        self.plan_route(target)

    def institutions(self):
        print(CONTENT.text('institutions_print'))
        print(CONTENT.text('institutions_print_2'))
        print(CONTENT.text('institutions_print_3'))
        print(CONTENT.text('institutions_print_4'))
        print(CONTENT.text('institutions_print_5'))
        print(CONTENT.text('institutions_print_6'))
        print(CONTENT.text('institutions_print_7'))
    def action(self,s):
        w=self.wild;r=self.room;f=r.get('feature');parts=s.lower().strip().split()
        if s in {'lidwoorden aan','lidwoorden uit'}:
            self.s.setdefault('magicSettings',{})['nouns']=s.endswith('aan');self.save()
            print(CONTENT.text('action_print_13_message', value=CONTENT.text('action_print_20') if s.endswith('aan') else CONTENT.text('action_print_21')));return
        if s in {'lidwoorden','dehet'}:
            print(CONTENT.text('action_print_14_message', value=CONTENT.text('action_print_22') if self.s.get('magicSettings', {}).get('nouns', True) else CONTENT.text('action_print_23')));return
        if s.startswith('onderzoek ') and not f:
            subject=s[len('onderzoek '):].strip()
            it=r['item']; valid={normalize(it['nl']),strip_article(it['nl'])}
            if subject not in valid and subject not in {'omgeving','kamer','ruimte'}:
                print(CONTENT.text('action_print_24_message', value=it['nl']));return
            key='find_'+r['id']
            if key not in self.s['done']:self.s['done'].append(key);self.save()
            transit.observe(self)
            print(CONTENT.text('action_print_27_message', value=it['nl'], value_2=lighting.item_tags(it), value_3=it.get('description', r['intro'])));return
        if s in {'drink','drink water','drink wat water','drink een slok water'}:
            if w['water']<1:print(CONTENT.text('action_print_3'))
            elif w['thirst']<1:foundation.refuse_need('thirst')
            else:
                w['water']-=1;w['thirst']=max(0,w['thirst']-40);self.save()
                if not echo.act(self, 'drink', item=echo.item_record(self.s, 'water'), need_left=w['thirst']):
                    print(CONTENT.text('action_print_4'))
            return
        if s in {'eet','eet appel','eet een appel'}:
            # PT1-1: works in every room. `eet appel` eats a plucked wild apple first (it was picked here and now, and
            # `pluk appel` is the way to get one), else a bought apple from the bag; bare `eet` says what to type.
            if s=='eet':foundation.eat_usage();return
            wild=w['apples']>0
            if not wild and foundation.bought_apples(self.s)<1:print(CONTENT.text('action_print_9'))
            elif w['hunger']<1:foundation.refuse_need('hunger')
            else:
                if wild:w['apples']-=1
                else:foundation.use_bought_apple(self.s)
                w['hunger']=max(0,w['hunger']-25);self.save()
                if not echo.act(self, 'eet', item=echo.item_record(self.s, 'appel'), need_left=w['hunger']):
                    print(CONTENT.text('action_print_10'))
            return
        if s in {'vul','vul fles','vul de fles','vul water'}:
            if f in {'bron','waterput'}:
                w['water']+=1;self.save()
                if not echo.act(self, 'vul', item=echo.item_record(self.s, 'water')):
                    print(CONTENT.text('action_print_11'))
            else:print(CONTENT.text('action_print_12'))
            return
        if not f:return None
        if s.startswith('onderzoek '):
            subject=s[len('onderzoek '):].strip()
            allowed={'omgeving',f,article_for_feature(f)+' '+f}
            if f in {'beek','bron','waterput'}:allowed.add('water')
            if f=='bessenstruik':allowed.add('struik')
            if subject not in allowed:print(CONTENT.text('action_print_25_message', f=f));return
            if not r['item'].get('collectible',False):
                key='find_'+r['id']
                if key not in self.s['done']:self.s['done'].append(key);self.save()
            if f=='appelboom':print(CONTENT.text('action_print_5'))
            elif f=='beek':print(CONTENT.text('action_print_18'))
            elif f in {'bron','waterput'}:print(CONTENT.text('action_print_26'))
            else:print(CONTENT.text('action_print_29_message', f=f))
            return
        if s in {'pluk appel','pluk appels'}:
            if f != 'appelboom':
                print(CONTENT.text('action_print_6'))
            elif capacity.room_for(self.s):
                w['apples'] += 1
                print(CONTENT.text('action_print_19'))
                self.save()
            return
        if s in {'pluk bes','pluk bessen'}:
            print(CONTENT.text('action_print_7') if f=='bessenstruik' else CONTENT.text('action_print_8'))
            return
        return None
    def quiz(self):
        r = self.room
        i = self.s.get('quizIndex', 0)
        words = r['words']
        verb = r.get('verb') or {}
        forms = [(key, verb[key]) for key in ('present', 'past', 'participle') if verb.get(key)]
        if not words and not (verb.get('base') and forms):
            print(CONTENT.text('quiz_print_2'))
            return
        self.s['quizIndex'] = i + 1
        isverb = bool(verb.get('base') and forms and (not words or i % 4 == 3))
        if isverb:
            form, text = forms[(i // 4 if words else i) % len(forms)]
            question = CONTENT.text('quiz_question', value=verb['base'], form=form)
            answers = [answer.strip() for answer in text.split(' / ')]
        else:
            index = i - i // 4 if verb.get('base') and forms else i
            word = words[index % len(words)]
            english = word['en']
            meaning = normalize(english)
            sense = QUIZ_SENSES.get((meaning, word['nl']))
            question = CONTENT.text('quiz_question_2', english=english)
            answers = [word['nl']]
            if sense:
                question += CONTENT.text('quiz', sense=sense)
            else:
                local = [entry['nl'] for entry in words if normalize(entry['en']) == meaning]
                answers = list(dict.fromkeys(local))
                if meaning == 'explanation' and word['nl'] in {'de uitleg', 'de toelichting'}:
                    answers = list(dict.fromkeys(answers + list(CONTENT.answers('quiz_answers'))))
                question += CONTENT.text('quiz_2')
            question += ': '
        print(CONTENT.text('quiz_print'))
        attempt=0
        while attempt<3:
            ans=input(question if attempt==0 else CONTENT.text('quiz_ans_input')).strip()
            if ans=='?':
                print(CONTENT.text('quiz_print_10_message', value=answers[0][0] + CONTENT.text('quiz_print_14') + str(len(strip_article(answers[0]))) + CONTENT.text('quiz_print_13') if not isverb else CONTENT.text('quiz_print_12')))
                continue
            attempt+=1
            result=grade(ans,answers,not isverb)
            if result=='correct':
                self.s['attempted']+=1;self.s['correct']+=1
                self.s['score'][r['id']]=self.s['score'].get(r['id'],0)+1
                if self.s['score'][r['id']]>=3 and 'study_'+r['id'] not in self.s['done']:
                    self.s['done'].append('study_'+r['id']);print(CONTENT.text('quiz_print_11'))
                self.save();print(CONTENT.text('quiz_print_5'));return
            if result=='typo':print(CONTENT.text('quiz_print_6'));continue
            if result=='wrong_article':print(CONTENT.text('quiz_print_7'));continue
            if result=='empty':print(CONTENT.text('quiz_print_8'));continue
            print(CONTENT.text('quiz_print_3'));
        self.s['attempted']+=1;self.save()
        print(CONTENT.text('quiz_print_9_message', value=answers[0]))
    def sentences(self):
        r=self.room;d=DISTRICTS[r['district']]
        lev=d['level'] if d['level'] in {'A1','A2','B1','B2','C1'} else 'A2'
        sample=SENTENCE_MODELS.get(d['id'], handbook.MODELS[lev])
        print(CONTENT.text('sentences_print', value=d['name'], lev=lev))
        print(CONTENT.text('sentences_print_2'))
        print(CONTENT.text('sentences_print_5').join(reversed(sample.rstrip('.').replace(',','').split())))
        attempts=0
        while attempts<3:
            ans=input(CONTENT.text('sentences_ans_input')).strip()
            if ans.casefold()=='stop':print(CONTENT.text('sentences_print_6'));return
            if ans=='?':print(CONTENT.text('sentences_print_7'));continue
            result=grade(ans,[sample])
            if result=='correct':
                old=self.s['sentenceProgress'].setdefault(d['id'],{'order':0,'gap':0,'write':0})
                old['order']=old.get('order',0)+1
                print(CONTENT.text('sentences_print_8'));self.save();return
            if result=='typo': print(CONTENT.text('sentences_print_9'))
            elif result=='empty':print(CONTENT.text('sentences_print_10'))
            else:print(CONTENT.text('sentences_print_11'))
            attempts+=1
        print(CONTENT.text('sentences_print_4_message', sample=sample))
        print(CONTENT.text('sentences_print_3'))
    def school(self):
        topics=[SCHOOL['scenarios'][i*4]['topic'] for i in range(SCHOOL['topics'])]
        print(CONTENT.text('school_print_2'))
        for i,t in enumerate(topics,1):print(CONTENT.text('school_print', i=f'{i:2}', t=t))
        try:
            idx=int(input(CONTENT.text('school_idx_input')))-1
            if not 0<=idx<len(topics):raise ValueError()
        except ValueError:
            print(CONTENT.text('school_print_15'));return
        level=input(CONTENT.text('school_level_input')).strip().upper() or 'A1'
        if level not in {'A1','A2','B1','B2'}:print(CONTENT.text('school_print_11'));return
        obj=next((a for a in SCHOOL['scenarios'] if a['id']==f'school_{idx}_{level}'),None)
        if not obj:print(CONTENT.text('school_print_12'));return
        print(CONTENT.text('school_print_3'),obj['topic'],CONTENT.text('school_print_4'),obj['focus'])
        print(CONTENT.text('school_print_5'),obj['question'])
        print(CONTENT.text('school_print_6'), obj['goal'])
        print(CONTENT.text('school_print_7'))
        answer = input(CONTENT.text('school_answer_input')).strip()
        if answer:
            progress = self.s['schoolProgress'].setdefault(obj['id'], {'attempts': 0})
            progress['attempts'] += 1
            progress['selfReviewNeeded'] = True
            self.save()
            print(CONTENT.text('school_print_13'))
        else:
            print(CONTENT.text('school_print_14'))
        print(CONTENT.text('school_print_8'), obj['model'])
        checklist = obj.get('self_check', CONTENT.text('writing_self_check'))
        print(CONTENT.text('school_print_9'), checklist, CONTENT.text('school_print_10'))
    def translate(self, text):
        r=self.room
        q=text.strip().lower()
        if q in {'kamer','ruimte','beschrijving','alles'}:
            if r['level'] not in {'A1','A2'}:
                print(CONTENT.text('translate_print_8'))
                return
            print(CONTENT.text('translate_print'))
            for w in r['words'][:8]:print(CONTENT.text('translate_print_9'),w['nl'],CONTENT.text('translate_print_10'),w['en'])
            return
        q=re.sub(r'^(zin|woord|uitdrukking)\s+','',q).strip().strip('?.!')
        if gloss := quest_system.current_gloss(self, q):
            print(*gloss, sep=' — ')
            return
        if q in COMMON_PHRASES:
            print(CONTENT.text('translate_print_2'),COMMON_PHRASES[q]);return
        for w in [*r['words'], r['item'], *r.get('items', ()), *r.get('focus', ())]:
            if q in {w.get('nl','').lower(),re.sub(r'^(de|het|een) ','',w.get('nl','').lower())}:
                print(w['nl'],CONTENT.text('translate_print_11'),w['en']);return
        v=next(handbook.match_verbs(WORLD, q), None)
        if v:
            print(v['base'],CONTENT.text('translate_print_3'),v['present'],CONTENT.text('translate_print_4'),v['past'],CONTENT.text('translate_print_5'),v['participle']);return
        if ' ' in q:print(CONTENT.text('translate_print_6'))
        else:print(CONTENT.text('translate_print_7'))

    def show_darkness(self):
        print(CONTENT.text('show_darkness_print_message', value=self.interaction_hint(CONTENT.text('show_darkness_print_2'), 'hulp licht')))

    def darkness_blocks(self, command):
        verb, _, target = command.partition(' ')
        visual = verb in {'bekijk', 'onderzoek', 'neem', 'pak', 'pluk', 'zoek'} or command == 'vertaal kamer'
        if not visual or lighting.visibility(self.s, self.room):
            return False
        if verb == 'bekijk' and carried_items.inspect(self, target):
            return True
        if command == 'onderzoek rugzak':
            return False
        self.show_darkness()
        return True

    def run(self,cmd):
        snap=needs.begin(self)
        handled=self._run(cmd)
        if needs.finish(self,snap,' '.join(cmd.lower().strip().split())) and self.autosave:persist(self.slot,self.s)
        side_column.update(self)
        return handled

    def _run(self,cmd):
        if player_reports.intercept(self, cmd, MELDINGEN, quest_lookup):
            return True
        self.previous_room = self.s['room']
        self.previous_clock = self.s['worldClock'].copy()
        s=' '.join(cmd.lower().strip().split())
        echo.begin_command(self)  # also for an empty line: it ends a streak of repeated echoes
        if not s:return True
        if natural_commands.route(self, s, self.dispatch):return True
        handled = self.dispatch(s)
        if handled and s in {'praat', 'spreek'}:      # CR1-4: a bare `praat` answered by a module is contact too
            people = self.people(self.room)
            if people:
                echo.mark_talked(self, people[0])
        return handled

    def dispatch(self, s, probe=False):
        """Run one normalised command. With `probe`, stop before the generic fallbacks and say whether a
        specific handler accepted it (natural_commands tries rewritten forms this way)."""
        if echo.handle_setting(self, s):
            return True
        if side_column.handle(self, s):
            return True
        if side_column.page(self, s, lambda: numbers_help.handle(s)):
            return True
        if (newbie.handle(self, s) or lighting.handle(self, s)
                or appearance.inspect_self(self, s) or appearance.handle(self, s)
                or guilds.handle(self, s)):
            return True
        if self.darkness_blocks(s):
            return True
        if doors.handle_phrase(self, s):        # `doe/maak <deur> open`, `doe <deur> van het slot`, before the crafting `maak`
            return True
        if followup_practice.run(self, s) or language_practice.run(self, s):
            return True
        if s in {'onderweg', 'onderweg voorbeeld'} or s.startswith('onderweg antwoord '):
            transit.practice(self, s)
            return True
        if self.s['foundation'].get('transit'):
            if s in {'reisplan', 'wacht', 'slaap'} or s.startswith(('reisplan ', 'wacht ')):
                print(CONTENT.text('run_print_5'))
                return True
        if bank.handle(self, s, probe):
            return True
        if s=='prompt':print(CONTENT.text('run_print_12_message', value=self.s.get('promptMode', 'standaard')));return True
        if s.startswith('prompt '):
            mode=s.split(' ',1)[1]
            if mode not in {'minimaal','standaard','uitgebreid','uit'}:print(CONTENT.text('run_print_7'))
            else:self.s['promptMode']=mode;self.save();print(CONTENT.text('run_print_17_message', mode=mode))
            return True
        if s == 'specialisatie' or s.startswith('specialisatie '):
            return advancement.specialization(self, s.partition(' ')[2])
        if s == 'loopbaan' or s.startswith('loopbaan '):
            return journey_progress.handle(self, s.partition(' ')[2], quest_lookup)
        if (magic_items.handle(self, s) or guild_work.inspect(self, s) or guild_techniques.handle(self, s)
                or riverward_water.water_service(self, s) or adbar_tool_loan.loan_service(self, s)
                or river_ferry.handle(self, s)):
            return True
        if s == 'verzameling':
            advancement.collection(self, '')
            campaign_rewards.show_list(self.s)
            magic_items.list_items(self, quest_lookup)
            return True
        if s.startswith('verzameling '):
            action = s.partition(' ')[2]
            if action == 'af' or advancement.ALIASES.get(action, action) in advancement.LABELS:
                return advancement.collection(self, action)
            return magic_items.collection(self, action) or campaign_rewards.read(self, action)
        if s == 'speld' or s.startswith('speld '):
            return advancement.collection(self, s.partition(' ')[2])
        if s == 'klasse' or s.startswith('klasse '):
            return class_actions.handle(self, s, advancement.active_classes(self.s), quest_lookup)
        if class_actions.observe(self, s):
            return True
        if advancement.rumor(self.s, s) or campaign_rewards.observe(self, s):
            return True
        if s == 'schrijf':
            return quest_system.handle(self, CONTENT.text('run_return'), quest_lookup)
        if s == 'maak' or s.startswith('maak '):
            return guild_work.make(self, s.partition(' ')[2], quest_lookup)
        if s=='quest' or s.startswith('quest '):
            tracked = self.s.get('trackedQuest')
            special = s == 'quest inleveren' and (
                tracked == advancement.BROOCH or tracked in advancement.COINS or tracked in campaign_rewards.REWARD_QUESTS
            )
            magic = magic_items.AWARDS.get(tracked) if s == 'quest inleveren' else None
            had_magic = magic and magic_items.owned(self.s, magic)
            followup = next((key for key, topic in followup_practice.TOPICS.items()
                             if topic.quest == tracked), None) if s == 'quest inleveren' else None
            completed_before = quest_system.done(self.s, tracked) if special or followup else False
            quest_action(self,s)
            if s.startswith('quest neem') or s == 'quest lees':
                self.show_class_actions()
            if s == 'quest lees' and any(exercise.quest == tracked
                                         for exercise in language_practice.EXERCISES.values()):
                print(CONTENT.text('run_print_8'))
            if special and not completed_before and quest_system.done(self.s, tracked):
                if tracked == advancement.BROOCH:
                    name = CONTENT.text('run_name')
                elif tracked in advancement.COINS:
                    name = advancement.COINS[tracked][0]
                else:
                    name, benefit = reward_perks.PERKS[tracked]
                    print(benefit)
                print(CONTENT.text('run_print', name=name))
            if followup and not completed_before and quest_system.done(self.s, tracked):
                print(CONTENT.text('run_print_18_message', followup=followup))
            if magic and not had_magic and magic_items.owned(self.s, magic):
                print(CONTENT.text('run_print_2', title=magic.title, hint=magic.hint))
            return True
        if s == 'routes' and (tip := marches_ride.local_scene(self.s)):
            print(tip)
        if s == 'reisplan' or s.startswith('reisplan '):
            name = s.removeprefix('reisplan ').casefold()
            avoid_stairs = name.endswith(' vermijd trappen')
            if avoid_stairs:
                name = name.removesuffix(' vermijd trappen')
            target = next((room for room, city in foundation.STOP_NAMES.items()
                           if city.casefold() == name), None)
            if target is None:
                print(CONTENT.text('run_print_9'))
            else:
                self.plan_route(target, avoid_stairs=avoid_stairs)
            return True
        if doors.handle(self, s) or foundation.keyring_action(self, s):
            return True
        if (s == 'bekijk' or s.startswith('bekijk ')) and carried_items.inspect(self, s.partition(' ')[2]):
            return True
        if s.startswith(('onderzoek ', 'bekijk ')) and self.inspect_fixture(s.partition(' ')[2]):
            return True
        if narrative_cases.handle(self,s):return True
        if narrative_cases.observe(self,s):return True
        if narrative_cases.take_sample(self,s):return True
        if quest_system.observe(self, s, quest_lookup):return True
        if narrative_cases.interview(self,s):return True
        if regional_tasks.handle(self,s):return True
        if institution_tasks.handle(self,s):return True
        if foundation.run(self,s):return True
        if probe:return False
        if s.startswith('bekijk ') or s.startswith('onderzoek '):
            target=s.split(' ',1)[1].strip()
            for person in self.people(self.room):
                if normalize(target) in npc_names(person) or target in {'persoon', 'npc'}:
                    description = person.get('npc_description', CONTENT.text('missing_npc_description'))
                    print(CONTENT.text('run_print_19_message', value=person['npc'], mark_nouns=mark_nouns(description, self.s['magicSettings'].get('nouns', True))))
                    return True
            if s.startswith('bekijk '):s='onderzoek '+target
        if s in QUIT_COMMANDS:self.save();print(CONTENT.text('run_print_4'));return False
        if s in {'tijd','weer','datum','seizoen'}:
            info = weather_info(self.s, self.room['area'])
            print(CONTENT.text('run_print_15_message', value=info[0], value_2=info[1]))
            if s == 'datum':
                current = date_on(self.s['worldClock']['day'])
                if current.festival:
                    print(CONTENT.text('run_print_16'))
                else:
                    period, day = divmod(current.day - 1, 10)
                    print(CONTENT.text('run_print_3', value=day + 1, value_2=period + 1))
                print(daylight_text(self.s['worldClock']))
            return True
        if s=='slaap' or s=='wacht' or s.startswith('wacht '):
            if s=='slaap':hours=8
            elif s=='wacht':hours=1
            else:
                try:hours=int(s.split(' ',1)[1])
                except ValueError:hours=0
            if not 1<=hours<=12:print(CONTENT.text('run_print_10'));return True
            advance_clock(self.s,hours*60);self.save();print(CONTENT.text('run_print_11_message', value=weather_info(self.s, self.room['area'])[0]));return True
        if s in {'kijk','look'}:self.look()
        elif s in DIRS or s in DIRS.values():self.move(DIRS.get(s,s))
        elif s == 'loop bekend' or s.startswith('loop bekend '):
            self.walk_known(s.removeprefix('loop bekend').strip())
        elif s.startswith('ga ') or s.startswith('loop ') or s.startswith('reis naar '):
            target=s.split(' ',1)[1].strip()
            if target.startswith('naar '):target=target[5:]
            target=self.room.get('exit_aliases', {}).get(target, target)
            options=[(d,dest) for d,dest in self.room['exits'].items() if normalize(d)==target or target in normalize(ROOMS[dest]['name'])]
            if len(options)==1:self.move(options[0][0])
            elif len(options)>1:print(CONTENT.text('run_print_20'))
            else:print(CONTENT.text('run_print_21'))
        elif s.startswith('kijk '):self.look_direction(s.partition(' ')[2])
        elif s in {'kaart','map'} or s.startswith('kaart '):self.map(s.partition(' ')[2])
        elif s in {'atlas toestand', 'wereldkaart toestand'}:marches_world_state.show(self.s)
        elif s in {'atlas','wereldkaart'} or s.startswith('atlas '):self.atlas(s.partition(' ')[2])
        elif s in {'instellingen','huis van de taal','museum','bibliotheek'}:self.institutions()
        elif s.partition(' ')[0] in {'help', 'hulp', '?'}:side_column.page(self, s, lambda: game_help.command(s.partition(' ')[2]) or True)
        elif s.startswith('vertaal '):self.translate(s[len('vertaal '):])
        elif s=='vertaal':print(CONTENT.text('run_print_22'))
        elif s=='waar ben ik':print(self.room['name'])
        elif s=='omgeving':print(CONTENT.text('run_print_23_message', value=SETTING_LABELS[ROOM_SETTINGS[self.room['id']]]))
        elif s in {'regios','regio’s',"regio's"}:
            for a in WORLD['areas']:print(str(a['id']+1).rjust(2),a['name'])
        elif re.fullmatch(CONTENT.text('run'),s):
            print(CONTENT.text('run_print_24'))
        elif s.startswith('lidwoorden') or s=='dehet' or (s.startswith('onderzoek ') and self.room.get('feature')) or s in {'pluk appel','pluk appels','pluk bes','pluk bessen','eet','eet appel','eet een appel','drink','drink water','drink wat water','drink een slok water','vul','vul fles','vul de fles','vul water'}:self.action(s)
        elif s.startswith('onderzoek '):self.action(s)
        elif s in {'inventaris', 'tas'}:
            carried_items.show_inventory(self.s)
        elif s == 'geef' or s.startswith('geef '):
            print(CONTENT.text('run_print_25'))
        elif s=='personage':
            print(CONTENT.text('run_print_26'),self.s['profile'].get('name') or self.slot,CONTENT.text('run_print_27'),len(self.s['visited']))
            print(CONTENT.text('run_print_28'),self.s['correct'],CONTENT.text('run_print_29'),self.s['attempted'],CONTENT.text('run_print_31', thirst=needs.stage_word(self.s,'thirst')),CONTENT.text('run_print_30', hunger=needs.stage_word(self.s,'hunger')))
            print(CONTENT.text('run_print_32'),money_format.purse_short(purse.purse_of(foundation.initialize(self.s))) + CONTENT.text('run_print_33'),len(self.s['foundation']['learning_evidence']))
            f = self.s['foundation']
            profession = f['profession'] if f['career']['started'] else CONTENT.text('profession_none')
            print(CONTENT.text('run_print_34'),self.s['profile'].get('race','mens'),CONTENT.text('run_print_35'),CONTENT.text('run_print_37').join(advancement.active_classes(self.s)),CONTENT.text('run_print_36'),profession)
            print(journey_progress.summary(self))
            campaign_journal.show_character_progress(self.s)
        elif s=='woorden':
            def show_words():
                for w in self.room['words']:print(w['nl'],CONTENT.text('run_print_38'),w['en'])
                return True
            side_column.page(self, s, show_words)
        elif s=='neem' or s=='pak' or s.startswith('neem ') or s.startswith('pak '):
            self.take_item(s.partition(' ')[2])
        elif s=='draag':
            appearance.wear_usage()
        elif s.partition(' ')[0]=='draag':
            appearance.wear_refused(s.partition(' ')[2])
        elif s in {'praat','spreek'} or s.startswith(('praat ','spreek ')):
            target = normalize(s.partition(' ')[2])
            people = self.people(self.room)
            speaker = next((person for person in people if not target or target in npc_names(person)), None)
            if not people:
                print(CONTENT.text('run_print_41'))
            elif speaker is None:
                names = natural_commands.names_of(people)
                print(CONTENT.text('run_print_44_message', names=names))
            else:
                if not (speaker is self.room and guilds.recognized(self)):
                    echo.greet(self, speaker)       # [R31] a known person's greeting, before the dialogue
                else:
                    echo.mark_talked(self, speaker)
                words = mark_nouns(speaker['dialogue'], self.s['magicSettings'].get('nouns', True))
                print(dialogue(speaker['npc'], words))
                if speaker is self.room:
                    guilds.greet(self)
                    if self.s['room'] in advancement.RUMORS:
                        print(CONTENT.text('run_print_47_message', value=advancement.RUMORS[self.s['room']][0]))
                    quest_system.show_conversation(self, quest_lookup)
        elif s=='oefen':self.quiz()
        elif s in {'zinnen','zinsbouw'}:self.sentences()
        elif s in {'school','kleuterschool','peuterklas'}:self.school()
        elif s == 'handboek' or s.startswith('handboek '):
            side_column.page(self, s, lambda: handbook.show(self, s.partition(' ')[2]) or True)
        elif s.startswith('woordenboek '):
            side_column.page(self, s, lambda: handbook.dictionary(WORLD, s.partition(' ')[2]) or True)
        else:print(CONTENT.text('run_print_46'))
        return True


def existing_characters():
    result=[]
    for file in sorted(SAVES.glob(CONTENT.text('existing_characters'))):
        if not re.fullmatch(r'[a-z0-9_-]{1,35}',file.stem):continue
        try:
            profile = read_save(file).get('profile', {})
            label = profile.get('name') if isinstance(profile, dict) else None
        except SaveLoadError:
            label = None
        result.append((file.stem, label if isinstance(label, str) and label else file.stem))
    return result


def choose_profile_option(label, options, default, topic):
    print(CONTENT.text('choose_profile_option_print_2', label=label) + CONTENT.text('choose_profile_option_print_3').join(options))
    print(CONTENT.text('choose_profile_option_print', default=default))
    while True:
        answer = ' '.join(input(CONTENT.text('choose_profile_option_answer_input', label=label, default=default)).casefold().split())
        command, _, subject = answer.partition(' ')
        if command in {'help', 'hulp', '?'}:
            game_help.creation(topic, subject)
        elif not answer or answer in options:
            return answer or default
        else:
            print(CONTENT.text('choose_profile_option_print_4'))


def create_character(entries):
    taken = {'nieuw', 'stop', 'quit', 'exit'}
    taken.update(name.casefold() for entry in entries for name in entry)
    while True:
        name = input(CONTENT.text('create_character_name_input')).strip()
        if not name or len(name) > 60:
            print(CONTENT.text('create_character_print_4'))
        elif name.casefold() in taken:
            print(CONTENT.text('create_character_print_5'))
        else:
            break

    genders = {'1': 'unspecified', '2': 'female', '3': 'male', '4': 'nonbinary'}
    print(CONTENT.text('create_character_print'))
    while True:
        gender = genders.get(input(CONTENT.text('create_character_gender_input')).strip() or '1')
        if gender is not None:
            break
        print(CONTENT.text('create_character_print_3'))

    race = choose_profile_option(CONTENT.text('create_character_race'), RACES, 'mens', 'rassen')
    spec = choose_profile_option(CONTENT.text('create_character_spec'), SPECIALISATIONS, 'ontdekkingsreiziger', 'klassen')
    slot = 'slot_' + uuid.uuid4().hex[:12]
    state = fresh()
    state['profile'] = {'name': name, 'gender': gender, 'race': race, 'specialisation': spec}
    persist(slot, state)
    print(CONTENT.text('create_character_print_2'), name)
    return slot


def choose_character():
    while True:
        entries=existing_characters()
        print(CONTENT.text('choose_character_print_2'))
        for slot,name in entries:print(CONTENT.text('choose_character_print', name=name, slot=slot))
        print(CONTENT.text('choose_character_print_3'))
        try:answer=input(CONTENT.text('choose_character_answer_input')).strip()
        except EOFError:return None
        if answer.lower() in {'stop','quit','exit'}:return None
        if answer.lower()=='nieuw':
            if len(entries)>=20:print(CONTENT.text('choose_character_print_6'));continue
            try:
                return create_character(entries)
            except EOFError:
                return None
        matches=[slot for slot,name in entries if name.casefold()==answer.casefold() or slot==answer.lower()]
        if len(matches)==1:return matches[0]
        print(CONTENT.text('choose_character_print_4') if not matches else CONTENT.text('choose_character_print_5'))
        print()


def show_opening():
    print(CONTENT.text('show_opening_print'))


def confirm_save():
    while True:
        try:
            answer = input(CONTENT.text('confirm_save_answer_input')).strip().casefold()
        except EOFError:
            return True
        except KeyboardInterrupt:
            print()
            return False
        if answer in ('', 'y', 'yes', 'j', 'ja'):
            return True
        if answer in ('n', 'no', 'nee'):
            return False
        print(CONTENT.text('confirm_save_print'))


def main():
    parser=argparse.ArgumentParser(description=CONTENT.text('main_parser_description'),
                                   epilog=CONTENT.text('main_help_zijkolom'))
    parser.add_argument('--slot',default=None,help=CONTENT.text('main_help'))
    parser.add_argument('--list',action='store_true',help=CONTENT.text('main_help_2'))
    args=parser.parse_args()
    player_reports.install_screen_log()
    if args.list:
        for slot,name in existing_characters():print(name, CONTENT.text('main_print_8_message', slot=slot))
        return
    if args.slot:
        entries=existing_characters()
        matches=[slot for slot,name in entries if slot==args.slot or name.casefold()==args.slot.casefold()]
        if len(matches)!=1:parser.error(CONTENT.text('main'))
        slot=matches[0]
    else:
        slot = None
    show_opening()
    while True:
        if slot is None:
            slot = choose_character()
        if slot is None:
            return
        try:
            game = Game(slot, autosave=False)
        except SaveLoadError as error:
            print(CONTENT.text('main_print', slot=slot, error=error))
            print(CONTENT.text('main_print_7'))
            slot = None
        else:
            break
    print(CONTENT.text('main_print_2'))
    print(CONTENT.text('main_ai_notice'))
    side_column.enable(SIDE_DIR)
    game.look(arriving=True)
    side_column.update(game)
    try:
        try:
            while True:
                print()
                cmd = input(prompt_text(game.s, game.room))
                print()
                if cmd.strip().casefold() in QUIT_COMMANDS:
                    break
                if not game.run(cmd):break
        except EOFError:print()
        except KeyboardInterrupt:print(CONTENT.text('main_print_5'))
        if confirm_save():
            game.save(commit=True)
            print(CONTENT.text('main_print_3'))
        else:
            print(CONTENT.text('main_print_4'))
    finally:
        side_column.stop()      # `state: stopped` in the side file, also after Ctrl+C or EOF

if __name__=='__main__':main()
