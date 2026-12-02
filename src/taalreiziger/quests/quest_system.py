"""Unified player-facing quest lifecycle.

One accepted/tracked quest namespace for narrative cases, authored document
assignments, the intercity contract and old room objectives. No `zaak` verbs.
Specific reading-task commands remain internal/compatibility adapters.
"""
from __future__ import annotations
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from copy import copy, deepcopy
from itertools import islice
from taalreiziger.paths import DATA_DIR
from taalreiziger.records import objects
from taalreiziger.terminal_colors import bold, source_text
from taalreiziger.quests.discovery import Opening
from taalreiziger.language import person_names
from taalreiziger.language.answer_quality import normalize, strip_article
from taalreiziger.quests.linked_quest import Stage, alternate_source
from taalreiziger.quests import adbar_chain, delivery_correction, dock_neighbourhood, gray_harbor_chain, silverymoon_study, library_recommendation, museum_visit, workshop_chain
from taalreiziger.quests import audit_quests
from taalreiziger.quests import everyday_quests
from taalreiziger.quests import highroad_chain
from taalreiziger.quests import crate_inquiry
from taalreiziger.quests import witness_quest
from taalreiziger.quests import medium_quests
from taalreiziger.quests import housing_quest
from taalreiziger.quests import routebook_quest
from taalreiziger.quests import music_meeting
from taalreiziger.quests import repair_record
from taalreiziger.quests import market_allocation
from taalreiziger.quests import listening_survey
from taalreiziger.quests import sailmakers_trial
from taalreiziger.quests import adbar_iron_door
from taalreiziger.quests import adbar_echoes
from taalreiziger.quests import harbor_second_charge
from taalreiziger.quests import felbarr_memorial
from taalreiziger.quests import dock_permit
from taalreiziger.quests import reopening_residents
from taalreiziger.quests import unsealed_letter
from taalreiziger.quests import high_captain_commitment
from taalreiziger.quests import luskan_apprentice
from taalreiziger.quests import northern_everyday
from taalreiziger.quests import guild_work
from taalreiziger.quests import riverward_water
from taalreiziger.quests import adbar_tool_loan
from taalreiziger.quests import stable_care
from taalreiziger.quests import awning_market
from taalreiziger.quests import silverymoon_ferry
from taalreiziger.quests import academy_cover
from taalreiziger.quests import coastal_handoff
from taalreiziger.quests import joiners_passage, community_key
from taalreiziger.story import silver_marches
from taalreiziger.quests import sundabar_table
from taalreiziger.story import campaign_journal
from taalreiziger.story import marches_south
from taalreiziger.quests import ordinary_lives
from taalreiziger.quests import music_and_markets
from taalreiziger.quests import local_approaches
from taalreiziger.quests import adbar_kitchen
from taalreiziger.quests import exhibition_loan
from taalreiziger.quests import civic_receipt
from taalreiziger.quests import stable_hire
from taalreiziger.quests import rauvin_access
from taalreiziger.quests import waiting_time_study
from taalreiziger.quests import neighbourhood_lesson
from taalreiziger.quests import adbar_residents, dock_cart, lower_city_stall, rebuilding_yard, silverymoon_music
from taalreiziger.quests import narrative_cases, institution_tasks, regional_tasks, coastal_dispatch, repair_coordination, archive_editing, harbor_order, parcel_practice, courier_round, museum_counts, civic_access
from taalreiziger.engine import foundation

LESSONS={**institution_tasks.TASKS,**regional_tasks.TASKS,
 'dossier':{'id':'museum_sources_1917_1944','title':CONTENT.text('lessons_dossier_title'),'level':'B1','start':'fd_wd_memorial_gallery','submit':'fd_wd_museum'}}
CONTRACT_ID='contract:caravan'
STARTER_ID = audit_quests.WATERDEEP.KEY
LOCAL_QUESTS = {task.KEY: task for task in (repair_coordination, archive_editing, harbor_order, parcel_practice, courier_round, museum_counts, civic_access, museum_visit, library_recommendation, delivery_correction, dock_neighbourhood, rebuilding_yard, dock_cart)}

LORE_CHAINS = (
    adbar_iron_door, harbor_second_charge, felbarr_memorial, dock_permit,
    reopening_residents, unsealed_letter, high_captain_commitment,
)
LORE_QUEST_IDS = {stage.KEY for chain in LORE_CHAINS for stage in chain.STAGES}
LORE_QUEST_IDS.update(stage.KEY for stage in northern_everyday.STAGES)

CHAINS = (workshop_chain, adbar_chain, gray_harbor_chain, silverymoon_study, adbar_residents, lower_city_stall, silverymoon_music, highroad_chain, crate_inquiry, witness_quest, housing_quest, routebook_quest, music_meeting, repair_record, market_allocation, listening_survey, sailmakers_trial, adbar_kitchen, exhibition_loan, civic_receipt, stable_hire, rauvin_access, waiting_time_study, neighbourhood_lesson) + medium_quests.ARCS + LORE_CHAINS + guild_work.ARCS + (riverward_water, adbar_tool_loan, stable_care, awning_market, silverymoon_ferry, academy_cover, coastal_handoff, joiners_passage, silver_marches, marches_south) + ordinary_lives.ARCS + music_and_markets.ARCS + local_approaches.ARCS + (adbar_echoes, luskan_apprentice, sundabar_table)
LOCAL_QUESTS[community_key.STAGE.KEY] = community_key.STAGE
LOCAL_QUESTS.update((stage.KEY, stage) for chain in CHAINS for stage in chain.STAGES)
LOCAL_QUESTS.update((stage.KEY, stage) for stage in (*audit_quests.ASSIGNMENTS, *everyday_quests.ASSIGNMENTS, *northern_everyday.STAGES))
AUTHORED_STARTS = (
    {task.START for task in LOCAL_QUESTS.values()}
    | {task['start'] for task in narrative_cases.CASES.values()}
    | {task['start'] for task in LESSONS.values()}
    | {coastal_dispatch.START, 'fd_wd_stop'}
)
ENTRY_REQUIREMENTS = {**adbar_chain.ENTRY_REQUIREMENTS, **witness_quest.ENTRY_REQUIREMENTS,
                      **joiners_passage.ENTRY_REQUIREMENTS}


def blocked_entry(save, origin, destination):
    required = ENTRY_REQUIREMENTS.get((origin, destination))
    return required if required and not done(save, required) else None

CHAPTER_IDS = {stage.KEY for chain in CHAINS for stage in chain.STAGES}

PREREQUISITES = {
    stage.KEY: previous.KEY
    for chain in CHAINS
    for previous, stage in zip(chain.STAGES, chain.STAGES[1:])
}
PREREQUISITES[silver_marches.COUNCIL_OPENING] = silver_marches.FELBARR_OFFER


def missing_prerequisite(save, qid):
    predecessor = PREREQUISITES.get(qid)
    return predecessor if predecessor and not done(save, predecessor) else None


def show_locked_here(game, lookup):
    for qid in PREREQUISITES:
        if LOCAL_QUESTS[qid].START == game.s['room']:
            predecessor = missing_prerequisite(game.s, qid)
            if predecessor:
                print(CONTENT.text('show_locked_here_print_2', value=label(qid, lookup), value_2=label(predecessor, lookup)))
    for qid, task in guild_work.TASKS.items():
        if task.START == game.s['room'] and (reason := guild_work.restriction(game.s, qid)):
            print(CONTENT.text('show_locked_here_print', value=label(qid, lookup), reason=reason))


def chain_matches(query):
    if not query:
        return CHAINS
    needle = normalize(query)
    exact = [chain for chain in CHAINS if normalize(chain.TITLE) == needle]
    return exact or [
        chain for chain in CHAINS
        if any(needle in normalize(part) for part in (chain.TITLE, chain.CITY))
    ]


def show_chains(save, lookup, query=''):
    chains = chain_matches(query)
    if not chains:
        print(CONTENT.text('show_chains_print_3'))
        return
    save = deepcopy(save)
    for chain in chains:
        start = chain.STAGES[0]
        print(CONTENT.text('show_chains_print', CITY=chain.CITY, TITLE=chain.TITLE, location=start.location))
        for index, stage in enumerate(chain.STAGES, 1):
            status = 'afgerond' if done(save, stage.KEY) else 'beschikbaar'
            if missing_prerequisite(save, stage.KEY) or guild_work.restriction(save, stage.KEY):
                status = 'op slot' if status != 'afgerond' else status
            branch = CONTENT.text('show_chains_branch') if stage == silver_marches.PRIVATE_CHAPTER else ''
            print(CONTENT.text('show_chains_print_2', index=index, value=label(stage.KEY, lookup), status=status, location=stage.location, branch=branch))


def quest_destination(qid, lookup):
    if qid in LOCAL_QUESTS:
        return LOCAL_QUESTS[qid].START
    if qid.startswith('case:'):
        return narrative_cases.CASES[qid[5:]]['start']
    if qid.startswith('lesson:'):
        return LESSONS[qid[7:]]['start']
    if qid == coastal_dispatch.KEY:
        return coastal_dispatch.START
    if qid == CONTRACT_ID:
        return 'fd_wd_stop'
    room = lookup(qid)
    return room[0]['id'] if room else None


def current_gloss(game, term):
    stage = LOCAL_QUESTS.get(game.s.get('trackedQuest'))
    if not isinstance(stage, Stage):
        return None
    selected = strip_article(term)
    return next(((entry, meaning) for entry, meaning in stage.glossary()
                 if selected == strip_article(entry)), None)


def translate_source(game, selection):
    stage = LOCAL_QUESTS.get(game.s.get('trackedQuest'))
    if not isinstance(stage, Stage):
        print(CONTENT.text('translate_source_print'))
        return
    sources = {str(index): source for index, source in enumerate(stage.available_sources(game.s), 1)}
    source = sources.get(selection)
    if source is None:
        print(CONTENT.text('translate_source_print_2'))
        return
    if not stage.has_read_source(game.s, source):
        print(CONTENT.text('translate_source_print_6_message', selection=selection))
        return
    task = game.s['foundation'][stage.KEY]
    if not source.english or alternate_source(task, source.command):
        print(CONTENT.text('translate_source_print_3'))
        return
    print(source.display(stage.noted_text(game.s, source)))
    print(CONTENT.text('translate_source_print_4_message', value=source.display(source.english)))
    if not task.get('complete'):
        used = task.setdefault('source_translation_help', [])
        if source.command not in used:
            used.append(source.command)
            game.save()


def show_source_route(game, selection):
    stage = LOCAL_QUESTS.get(game.s.get('trackedQuest'))
    if not isinstance(stage, Stage):
        print(CONTENT.text('show_source_route_print_2'))
        return

    numbered = {str(index): source for index, source in enumerate(stage.available_sources(game.s), 1)}
    if not selection:
        print(stage.TITLE)
        for number, source in numbered.items():
            status = 'genoteerd' if stage.has_read_source(game.s, source) else 'te bezoeken'
            language = CONTENT.text('show_source_route_language') if source.english else ''
            print(CONTENT.text('show_source_route_print', number=number, command=source.command, value=source.location or stage.location, status=status, language=language))
        print(CONTENT.text('show_source_route_print_3'))
        return

    source = numbered.get(selection)
    if source is None:
        print(CONTENT.text('show_source_route_print_4'))
        return
    destination = source.room or stage.START
    print(CONTENT.text('show_source_route_print_5_message', value=source.location or stage.location))
    print(CONTENT.text('show_source_route_print_6_message', command=source.command))
    if stage.has_read_source(game.s, source):
        print(CONTENT.text('show_source_route_print_7'))
    if destination == game.s['room']:
        print(CONTENT.text('show_source_route_print_8'))
    else:
        game.plan_route(destination)


def standalone_ids():
    """The quests that are not local stages: narrative cases, lessons, the caravan contract, the coastal dispatch."""
    return ['case:' + key for key in narrative_cases.CASES] + ['lesson:' + key for key in LESSONS] + [CONTRACT_ID, coastal_dispatch.KEY]


def show_quest_route(game, lookup, query):
    if query == 'bron' or query.startswith('bron '):
        show_source_route(game, query.partition(' ')[2])
        return
    save = deepcopy(game.s)
    qid = save.get('trackedQuest')
    if query:
        matches = chain_matches(query)
        # Standalone quests by their exact title: local quests, and the narrative cases, lessons and contracts.
        standalone = next((
            key for key in (*LOCAL_QUESTS, *standalone_ids())
            if key not in CHAPTER_IDS and normalize(query) == normalize(title(key, lookup))
        ), None)
        if standalone is not None and not any(normalize(query) == normalize(c.TITLE) for c in matches):
            qid, chain = standalone, None
            if qid in LOCAL_QUESTS:
                print(getattr(LOCAL_QUESTS[qid], CONTENT.text('show_quest_route_print_10'), game.room_name(LOCAL_QUESTS[qid].START)))
        elif len(matches) != 1:
            print(CONTENT.text('show_quest_route_print_13') if not matches else CONTENT.text('show_quest_route_print_14'))
            for chain in matches:
                print(CONTENT.text('show_quest_route_print_17_message', TITLE=chain.TITLE))
            print(CONTENT.text('show_quest_route_print_11'))
            return
        else:
            chain = matches[0]
    else:
        if not qid:
            print(CONTENT.text('show_quest_route_print_6'))
            return
        chain = next((c for c in CHAINS if any(stage.KEY == qid for stage in c.STAGES)), None)
    fieldwork = None
    if chain:
        stages = chain.STAGES
        if chain is silver_marches:
            private = silver_marches.PRIVATE_CHAPTER
            if qid == private.KEY and not done(save, private.KEY):
                stages = (private,)
            else:
                stages = tuple(stage for stage in stages if stage != private)
        stage = next((stage for stage in stages if not done(save, stage.KEY)), None)
        if stage is None:
            print(CONTENT.text('show_quest_route_print_7'))
            if chain is silver_marches and not done(save, silver_marches.PRIVATE_CHAPTER.KEY):
                print(CONTENT.text('show_quest_route_print_12'))
            return
        qid = stage.KEY
        fieldwork = routebook_quest.pending_field_source(save) if qid == 'routebook:field' else None
        destination = fieldwork.location if fieldwork else stage.location
        print(CONTENT.text('show_quest_route_print', TITLE=chain.TITLE, destination=destination))
    elif done(save, qid):
        print(CONTENT.text('show_quest_route_print_8'))
        return
    target = fieldwork.room if fieldwork else quest_destination(qid, lookup)
    if target is None:
        print(CONTENT.text('show_quest_route_print_4'))
        return
    print(CONTENT.text('show_quest_route_print_5_message', label=label(qid, lookup)))
    restriction = guild_work.restriction(save, qid)
    if restriction:
        print(restriction)
    if target == save['room']:
        if restriction:
            print(CONTENT.text('show_quest_route_print_9'))
        elif fieldwork:
            print(CONTENT.text('show_quest_route_print_18_message', command=fieldwork.command))
        else:
            if qid == save.get('trackedQuest'):
                print(CONTENT.text('show_quest_route_print_16'))
            elif qid in save.get('acceptedQuests', []):
                print(CONTENT.text('show_quest_route_print_2', value=title(qid, lookup)))
            else:
                options = available(game)
                if qid in options and len(options) > 1:
                    print(CONTENT.text('show_quest_route_print_3', value=title(qid, lookup)))
                else:
                    print(CONTENT.text('show_quest_route_print_19'))
        return
    game.plan_route(target)


def all_ids(world_rooms):
    result={CONTRACT_ID, coastal_dispatch.KEY}|LOCAL_QUESTS.keys()|{'case:'+k for k in narrative_cases.CASES}|{'lesson:'+k for k in LESSONS}
    result.update(q['id'] for r in world_rooms.values() for q in r.get('quests',[]))
    return result

def title(qid,lookup):
    if qid and qid.startswith('case:'):
        t=narrative_cases.CASES.get(qid[5:]);return t['title'] if t else None
    if qid and qid.startswith('lesson:'):
        t=LESSONS.get(qid[7:]);return t['title'] if t else None
    if qid in LOCAL_QUESTS:return LOCAL_QUESTS[qid].TITLE
    if qid==coastal_dispatch.KEY:return coastal_dispatch.TITLE
    if qid==CONTRACT_ID:return foundation.CONTRACT['title']
    r=lookup(qid) if qid else None
    return r[1]['title'] if r else None

def level(qid):
    if qid.startswith('case:'):
        return narrative_cases.CASES[qid[5:]]['level']
    if qid.startswith('lesson:'):
        return LESSONS[qid[7:]]['level']
    if qid in LOCAL_QUESTS:
        return LOCAL_QUESTS[qid].LEVEL
    if qid == coastal_dispatch.KEY:
        return coastal_dispatch.LEVEL
    if qid == CONTRACT_ID:
        return foundation.CONTRACT['cefr_target']
    return None


def label(qid, lookup):
    name = title(qid, lookup)
    if name is None:
        return None
    target = level(qid)
    return CONTENT.text('label_return', name=name, target=target) if target else name


def done(s,qid):
    f=foundation.initialize(s)
    if qid.startswith('case:'):return f.get('narrative_cases',{}).get(qid[5:],{}).get('complete',False)
    if qid.startswith('lesson:'):
        key=qid[7:]
        if key=='dossier':return f.get('museum_dossier')=='complete'
        storage='institution_tasks' if key in institution_tasks.TASKS else 'regional_tasks'
        return f.get(storage,{}).get(key,{}).get('complete',False)
    if qid in LOCAL_QUESTS:return LOCAL_QUESTS[qid].state(s).get('complete', False)
    if qid==coastal_dispatch.KEY:return coastal_dispatch.state(s).get('complete', False)
    if qid==CONTRACT_ID:return f.get('quest_state')=='complete'
    return qid in s.get('done',[])

def progress(s,qid):
    f=foundation.initialize(s)
    if qid.startswith('case:'):
        c=f.get('narrative_cases',{}).get(qid[5:],{});
        return CONTENT.text('progress_return', value=len(c.get('evidence', [])), value_2=len(c.get('interviews', [])), value_3=c.get('step', 0))
    if qid.startswith('lesson:'):
        key=qid[7:]
        if key=='dossier':return '['+f.get('museum_dossier','not_started')+']'
        store='institution_tasks' if key in institution_tasks.TASKS else 'regional_tasks';state=f.get(store,{}).get(key,{})
        return CONTENT.text('progress_return_2', value=max(0, state.get('stage', 0) - 1), value_2=len(LESSONS[key]['questions']))
    if qid in LOCAL_QUESTS:return LOCAL_QUESTS[qid].progress(s)
    if qid==coastal_dispatch.KEY:
        return CONTENT.text('progress_return_3') if coastal_dispatch.state(s).get('approved_at') is not None else CONTENT.text('progress_return_4')
    if qid==CONTRACT_ID:return '['+f.get('quest_state','not_started')+']'
    return ''

def available(g):
    save = {**g.s, 'foundation': deepcopy(g.s['foundation'])}
    loc=save['room'];f=foundation.initialize(save);result=[]
    for k,t in narrative_cases.CASES.items():
        if t['start']==loc and not f.get('narrative_cases',{}).get(k,{}).get('complete'):result.append('case:'+k)
    for k,t in LESSONS.items():
        if t['start']==loc and not done(save,'lesson:'+k):result.append('lesson:'+k)
    locals_here = [
        qid for qid, task in LOCAL_QUESTS.items()
        if loc == task.START and not done(save, qid) and not missing_prerequisite(save, qid)
        and not guild_work.restriction(save, qid)
    ]
    result.extend(qid for qid in locals_here if qid not in LORE_QUEST_IDS)
    if loc==coastal_dispatch.START and not done(save, coastal_dispatch.KEY):result.append(coastal_dispatch.KEY)
    if loc=='fd_wd_stop' and f.get('quest_state')!='complete':result.append(CONTRACT_ID)
    for q in g.room.get('quests',[]):
        if q['id'] not in g.s['done']:result.append(q['id'])
    result.extend(qid for qid in locals_here if qid in LORE_QUEST_IDS)
    return result

def new_offers(game):
    f = game.s['foundation']
    expired_contract = (
        f.get('quest_state') == 'delivery' and foundation.parcel_due(f) is not None
        and foundation.clock_minutes(game.s['worldClock']) > foundation.parcel_due(f)
    )
    return [qid for qid in available(game) if qid not in game.s['acceptedQuests']
            or (qid == CONTRACT_ID and expired_contract)]


OPENING_TEXT = objects.read_records(DATA_DIR / 'quest_openings.json')


def opening(qid):
    task = LOCAL_QUESTS.get(qid)
    if qid.startswith('case:'):
        return Opening(OPENING_TEXT.get(qid, narrative_cases.CASES[qid[5:]]['goal']))
    situation = OPENING_TEXT.get(qid) or task.goal
    if qid == crate_inquiry.STAGES[0].KEY:
        return Opening(situation, crate_inquiry.SOURCES['klacht'].command)
    if qid == 'marches:felbarr_terms':
        return Opening(situation, 'onderzoek de hulp die felbarr aanbiedt')
    if qid == delivery_correction.KEY:
        return Opening(situation, 'onderzoek het meldingsblad')
    for source in getattr(task, 'sources', ()):
        if (not source.room or source.room == task.START) and source.command.startswith(('praat ', 'onderzoek ')):
            return Opening(situation, source.command)
    return Opening(situation, hint=getattr(task, 'OPENING_HINT', ''))


def local_openings(game):
    if game.s['room'] not in AUTHORED_STARTS:
        return
    for qid in new_offers(game):
        if level(qid):
            yield qid, opening(qid)


def show_openings(game, lookup):
    for qid, lead in local_openings(game):
        line = lead.room_text()
        if lead.command.startswith('onderzoek '):
            target = strip_article(lead.command.removeprefix('onderzoek '))
            if target in normalize(game.room['intro']):
                continue
        if not lead.command:
            hints = [lead.hint] if lead.hint else []
            if not game.room['npc']:
                hints.append(CONTENT.text('show_openings') + title(qid, lookup))
            if hints:
                line += game.interaction_hint(*hints)
        print(line)


def show_conversation(game, lookup):
    for qid, lead in local_openings(game):
        if lead.command.startswith('onderzoek '):
            print(lead.room_text())
            print(CONTENT.text('show_conversation_print_2_message', command=lead.command))
        else:
            print(lead.situation)
            if lead.command:
                print(CONTENT.text('show_conversation_print_4_message', command=lead.command))
            print(lead.invitation(title(qid, lookup)))


def show_offers(game, lookup):
    offers = new_offers(game)
    if not offers:
        print(CONTENT.text('show_offers_print_3'))
        show_locked_here(game, lookup)
        return
    print(bold(CONTENT.text('show_offers_print_4')))
    for index, qid in enumerate(offers, 1):
        print(CONTENT.text('show_offers_print', index=index, value=label(qid, lookup)))
    print(CONTENT.text('show_offers_print_2'))
    show_locked_here(game, lookup)


def dispatch(g,qid,action,lookup):
    if reason := guild_work.restriction(g.s, qid):
        print(reason)
        return True
    predecessor = missing_prerequisite(g.s, qid)
    if predecessor:
        print(CONTENT.text('dispatch_print', value=label(predecessor, lookup)))
        return True
    if qid.startswith('case:'):return narrative_cases.perform(g,qid[5:],action)
    if qid.startswith('lesson:'):
        key=qid[7:]
        if key in institution_tasks.TASKS:return institution_tasks.handle(g,key+' '+action)
        if key in regional_tasks.TASKS:return regional_tasks.handle(g,key+' '+action)
        return foundation.run(g,'dossier '+action)
    if qid in LOCAL_QUESTS:return LOCAL_QUESTS[qid].perform(g,action)
    if qid==coastal_dispatch.KEY:return coastal_dispatch.perform(g,action)
    if qid==CONTRACT_ID:
        if action=='inleveren':action='afleveren fien'
        return foundation.run(g,'opdracht '+action)
    room=lookup(qid)
    if action in {'','lees'}:
        print(room[1]['description'] if room else CONTENT.text('dispatch_print_3'));return True
    print(CONTENT.text('dispatch_print_2'));return True

WORLD_OBSERVERS = (
    ordinary_lives.observe,
    local_approaches.observe,
    adbar_echoes.observe,
    luskan_apprentice.observe,
    sundabar_table.observe,
    silver_marches.observe,
    academy_cover.observe_notice,
    crate_inquiry.observe,
    adbar_iron_door.observe_archive_notice,
    harbor_second_charge.observe_public_result,
    felbarr_memorial.observe_memorial,
    dock_permit.observe_permit_outcome,
    reopening_residents.observe_resident_update,
    unsealed_letter.observe_letter_circulation,
    high_captain_commitment.observe_freight_commitment,
)


def local_scene(game):
    room = game.s['room']
    state = game.s['foundation']
    scenes = (
        silver_marches.local_scene(game),
        ordinary_lives.local_scene(room, state),
        music_and_markets.local_scene(room, state),
        local_approaches.local_scene(room, state),
        adbar_echoes.local_scene(room, state),
        luskan_apprentice.local_scene(room, state),
        sundabar_table.local_scene(room, state),
    )
    return '\n'.join(scene for scene in scenes if scene)


def observe(game, command, lookup):
    handled = any(observe_world(game, command) for observe_world in WORLD_OBSERVERS)
    if not handled and game.s['room'] == crate_inquiry.DESK:
        lead = crate_inquiry.SOURCES['klacht']
        if (crate_inquiry.STAGES[0].KEY not in game.s['acceptedQuests']
                and Opening(CONTENT.text('observe'), lead.command).matches(command)):
            print(source_text(lead.command, lead.text))
            handled = True
    if not handled:
        handled = any(
            task.observe(game, command) for task in LOCAL_QUESTS.values()
            if not isinstance(task, crate_inquiry.Chapter)
        )
    if handled:
        for qid, lead in local_openings(game):
            # A quest may name more commands that open it (OPENED_BY), e.g. reading its notice board.
            opened_by = getattr(LOCAL_QUESTS.get(qid), 'OPENED_BY', ())
            if lead.matches(command) or any(source.matches(command) for source in opened_by):
                print(lead.situation)
                print(lead.invitation(title(qid, lookup)))
    return handled


JOURNAL_PAGE_SIZE = 8


def accepted_quest(save, selector, lookup):
    accepted = save['acceptedQuests']
    if not selector:
        return save.get('trackedQuest')
    if selector in accepted:
        return selector
    if selector.isdecimal() and len(selector) <= len(str(len(accepted))):
        number = int(selector)
        return accepted[number - 1] if 1 <= number <= len(accepted) else None
    matches = [key for key in accepted if normalize(title(key, lookup)) == normalize(selector)]
    if len(matches) > 1:
        print(CONTENT.text('accepted_quest_print'))
    return matches[0] if len(matches) == 1 else None


def show_journal(game, lookup, query):
    words = query.split()
    filters = {'alles': None, 'open': False, 'afgerond': True}
    selection = words.pop(0) if words and words[0] in filters else 'alles'
    if len(words) > 1 or words and (not words[0].isdecimal() or len(words[0]) > 6):
        print(CONTENT.text('show_journal_print_7'))
        return
    page = int(words[0]) if words else 1
    save = deepcopy(game.s)
    accepted = save['acceptedQuests']
    status = filters[selection]
    rows = ((number, key) for number, key in enumerate(accepted, 1)
            if status is None or done(save, key) == status)
    start = (page - 1) * JOURNAL_PAGE_SIZE
    if page < 1 or start >= len(accepted) and page > 1:
        print(CONTENT.text('show_journal_print_8'))
        return
    visible = list(islice(rows, start, start + JOURNAL_PAGE_SIZE + 1))
    if not visible and page > 1:
        print(CONTENT.text('show_journal_print_9'))
        return
    print(CONTENT.text('show_journal_print', selection=selection, page=page, value=len(accepted)))
    if visible:
        print(CONTENT.text('show_journal_print_10'))
    if not accepted:
        print(CONTENT.text('show_journal_print_11'))
    elif not visible:
        print(CONTENT.text('show_journal_print_12'))
    for number, key in visible[:JOURNAL_PAGE_SIZE]:
        state = '✓' if done(save, key) else progress(save, key)
        tracked = ' [GEVOLGD]' if key == save.get('trackedQuest') else ''
        print(CONTENT.text('show_journal_print_2', number=number, value=label(key, lookup), state=state, tracked=tracked))
    if len(visible) > JOURNAL_PAGE_SIZE:
        print(CONTENT.text('show_journal_print_3', selection=selection, value=page + 1))
    if page > 1:
        print(CONTENT.text('show_journal_print_4', selection=selection, value=page - 1))
    tracked = save.get('trackedQuest')
    if tracked in accepted and all(key != tracked for _, key in visible[:JOURNAL_PAGE_SIZE]):
        number = accepted.index(tracked) + 1
        print(CONTENT.text('show_journal_print_5', number=number, value=label(tracked, lookup)))
    print(CONTENT.text('show_journal_print_6'))


def stage_resume(game, stage):
    save = game.s
    record = stage.state(save)
    sources = stage.available_sources(save)
    for number, source in enumerate(sources, 1):
        noted = stage.has_read_source(save, source)
        print(CONTENT.text('stage_resume_print', number=number, value=CONTENT.text('source_recorded') if noted else CONTENT.text('source_open'), command=source.command))
        if noted:
            print(CONTENT.text('stage_resume_print_2_message', value=source.display(stage.noted_text(save, source))))
    if record.get('complete'):
        return None, None
    if physical := stage.pending_action(record):
        return physical.room, physical.command
    if stage.KEY == sundabar_table.BREAD and record.get('checked') and not record.get('placed'):
        if record.get('carrying'):
            return sundabar_table.plan(save['foundation']), sundabar_table.SET_DOWN
        return stage.START, sundabar_table.CARRY
    if record.get('checked'):
        return stage.START, CONTENT.text('stage_resume_return_2_2')
    for source in sources:
        if not stage.has_read_source(save, source):
            return source.room or stage.START, source.command
    if stage.KEY == 'witness:pressure' and not record.get('handover_read'):
        source = witness_quest.pressure_link(save)
        return source.room, source.command
    return stage.START, CONTENT.text('stage_resume_return_2')


def resume_destination(save, key, lookup):
    f = save['foundation']
    target = quest_destination(key, lookup)
    command = 'quest lees'
    if key.startswith('case:'):
        case = key[5:]
        state = f.get('narrative_cases', {}).get(case, {})
        for clue in narrative_cases.CASES[case]['clues']:
            if clue['id'] not in state.get('evidence', ()):
                return clue['id'], 'onderzoek ' + clue['feature']
            if clue['id'] not in state.get('interviews', ()):
                return clue['id'], CONTENT.text('resume_destination_return_2', value=person_names.mid_sentence(clue['npc']), value_2=clue['topic'])
        if not state.get('conclusion'):
            return None, command
        if case == 'kruid' and not state.get('sample'):
            return narrative_cases.CASES[case]['clues'][1]['id'], 'neem stek'
        return target, CONTENT.text('resume_destination_return_2_2')
    if key.startswith('lesson:'):
        lesson = key[7:]
        task = LESSONS[lesson]
        if lesson == 'dossier':
            ready = f.get('museum_dossier') == 'ready'
        else:
            store = 'institution_tasks' if lesson in institution_tasks.TASKS else 'regional_tasks'
            ready = f.get(store, {}).get(lesson, {}).get('stage', 0) > len(task['questions'])
        if ready:
            return task['submit'], CONTENT.text('resume_destination_return_2_5')
    if key == museum_visit.KEY:
        return museum_visit.resume(save)
    if key == coastal_dispatch.KEY and coastal_dispatch.state(save).get('approved_at') is not None:
        return coastal_dispatch.SUBMIT, CONTENT.text('resume_destination_return_2_3')
    if key == CONTRACT_ID and f.get('quest_state') == 'delivery':
        due = foundation.parcel_due(f)
        if due is None or foundation.clock_minutes(save['worldClock']) <= due:
            return 'fd_nw_guild', CONTENT.text('resume_destination_return_2_6')
        return target, CONTENT.text('resume_destination_return_2_4')
    return target, command


def show_quest_status(game, lookup, selector, route=False):
    qid = accepted_quest(game.s, selector, lookup)
    if qid is None:
        print(CONTENT.text('show_quest_status_print_5'))
        return
    # Some existing read handlers update their own bookkeeping. Inspect an
    # isolated copy so this journal view never records evidence or changes track.
    reader = copy(game)
    reader.s = deepcopy(game.s)
    reader.s['trackedQuest'] = qid
    reader.save = lambda: None
    completed = done(reader.s, qid)
    status = 'Afgerond' if completed else progress(reader.s, qid) or 'Aanvaard'
    print(CONTENT.text('show_quest_status_print', value=label(qid, lookup), status=status))
    if not completed and qid != game.s.get('trackedQuest'):
        print(CONTENT.text('show_quest_status_print_2', value=game.s['acceptedQuests'].index(qid) + 1))
    stage = LOCAL_QUESTS.get(qid)
    if isinstance(stage, Stage):
        print(stage.goal)
        target, command = stage_resume(reader, stage)
    elif completed:
        target, command = None, None
    else:
        target, command = resume_destination(reader.s, qid, lookup)
    if completed or not isinstance(stage, Stage) or command == 'quest lees':
        dispatch(reader, qid, 'lees', lookup)
    if command:
        where = CONTENT.text('show_quest_status_where', value=game.room_name(target)) if target else ''
        print(CONTENT.text('show_quest_status_print_3', where=where, command=command))
    if target and target != game.s['room']:
        if route:
            game.plan_route(target)
        else:
            print(CONTENT.text('show_quest_status_print_4', value=game.s['acceptedQuests'].index(qid) + 1))


def handle(g,raw,lookup):
    if raw!='quest' and not raw.startswith('quest '):return False
    cmd=raw[5:].strip() if raw!='quest' else '';s=g.s;accepted=s.setdefault('acceptedQuests',[])
    if crate_inquiry.open_lead(g, cmd):
        return True
    if cmd in {'spoor', 'spoor route', 'spoor mara', 'spoor mara route'}:
        campaign_journal.show(g, route=cmd.endswith(' route'), private=cmd.startswith('spoor mara'))
        return True
    if cmd == 'reeks' or cmd.startswith('reeks '):
        show_chains(s, lookup, cmd.partition(' ')[2])
        return True
    if cmd == 'vertaal bron' or cmd.startswith('vertaal bron '):
        translate_source(g, cmd.removeprefix('vertaal bron').strip())
        return True
    if cmd == 'route stand' or cmd.startswith('route stand '):
        show_quest_status(g, lookup, cmd.removeprefix('route stand').strip(), route=True)
        return True
    if cmd == 'stand' or cmd.startswith('stand '):
        show_quest_status(g, lookup, cmd.partition(' ')[2])
        return True
    if cmd == 'route' or cmd.startswith('route '):
        show_quest_route(g, lookup, cmd.partition(' ')[2])
        return True
    if cmd == 'aanbod':
        show_offers(g, lookup)
        return True
    if cmd in {'','lees','herlees'}:
        tracked=s.get('trackedQuest')
        if tracked and tracked in accepted:
            print(CONTENT.text('handle_print_12_message', label=label(tracked, lookup)))
            dispatch(g,tracked,'lees',lookup)
        else:
            print(CONTENT.text('handle_print_6'))
        return True
    if cmd.split(' ', 1)[0] in {'lijst', 'list'}:
        show_journal(g, lookup, cmd.partition(' ')[2])
        return True
    if cmd.startswith(('neem','aanvaard')):
        opts = new_offers(g)
        selector = cmd.partition(' ')[2].strip()
        if not selector and len(opts) > 1:
            print(CONTENT.text('handle_print_7'))
            return True
        if selector:
            try:
                number = int(selector)
            except ValueError:
                chosen = normalize(selector)
                qid = next((key for key in opts if selector == key or chosen == normalize(title(key, lookup))), None)
            else:
                qid = opts[number - 1] if 1 <= number <= len(opts) else None
        else:
            qid = opts[0] if opts else next((key for key in available(g) if key in accepted), None)
        if not qid:
            if selector and opts:
                print(CONTENT.text('handle_print_13'))
            else:
                print(CONTENT.text('handle_print_14'))
            show_locked_here(g, lookup)
            return True
        if qid not in accepted:accepted.append(qid)
        s['trackedQuest']=qid;g.save();print(CONTENT.text('handle_print_8_message', label=label(qid, lookup)))
        if qid.startswith(('case:','lesson:')) or qid in {CONTRACT_ID, coastal_dispatch.KEY} or qid in LOCAL_QUESTS:dispatch(g,qid,'start',lookup)
        else:dispatch(g,qid,'lees',lookup)
        return True
    if cmd == 'volg' or cmd.startswith('volg '):
        qid = accepted_quest(s, cmd.partition(' ')[2], lookup)
        if not qid:print(CONTENT.text('handle_print_9'));return True
        s['trackedQuest']=qid;g.save();print(CONTENT.text('handle_print_10_message', label=label(qid, lookup)));return True
    if cmd=='stop':s['trackedQuest']=None;g.save();print(CONTENT.text('handle_print'));return True
    tracked=s.get('trackedQuest')
    if cmd == 'verleng' and tracked not in {CONTRACT_ID, coastal_dispatch.KEY}:
        print(CONTENT.text('handle_print_2'))
        return True
    if not tracked or tracked not in accepted:
        print(CONTENT.text('handle_print_3'));return True
    if cmd.startswith('bewijs') and tracked.startswith('case:'):
        # Natural examination is preferred; command alias is a prompt, not evidence collection.
        print(CONTENT.text('handle_print_4'));return True
    if cmd=='start':print(CONTENT.text('handle_print_5'));return True
    if tracked in silver_marches.CAMPAIGN_KEYS and cmd == 'inleveren':
        was_complete = done(s, tracked)
        handled = dispatch(g, tracked, cmd, lookup)
        if not was_complete and done(s, tracked) and tracked != silver_marches.STAGES[-1].KEY:
            print(CONTENT.text('handle_print_11'))
        return bool(handled)
    return bool(dispatch(g,tracked,cmd,lookup))
