"""Run every reader of a saved quest outcome against old-style and new-style saves.

Usage: python3 tests/outcome_probe.py <project root>. Prints JSON: probe name -> output.
An old-style task holds only the Dutch text in 'result' (saves made before outcome IDs);
a new-style task holds only 'outcome_code'. The texts of old saves come from
tests/fixtures/legacy_outcome_texts.json, so they stay the old texts when the content is reworded.
"""
from contextlib import redirect_stdout
from copy import deepcopy
import importlib
from io import StringIO
import json
from pathlib import Path
import pkgutil
import sys
from types import SimpleNamespace

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger import terminal  # noqa: E402
import taalreiziger.quests
import taalreiziger.story
for package in (taalreiziger.quests, taalreiziger.story):
    for info in pkgutil.iter_modules(package.__path__):
        importlib.import_module(f'{package.__name__}.{info.name}')

from taalreiziger.quests import linked_quest  # noqa: E402
from taalreiziger.quests.linked_quest import ConditionalUpdate, Stage  # noqa: E402

# MODERN is False for a tree from before outcome IDs; then only old-style saves are probed,
# so the output can be compared with the current tree.
MODERN = hasattr(linked_quest, 'STAGES_BY_KEY')
if MODERN:
    STAGES_BY_KEY, chosen = linked_quest.STAGES_BY_KEY, linked_quest.chosen
else:
    import gc
    STAGES_BY_KEY = {}
    for package in (taalreiziger.quests, taalreiziger.story):
        for info in pkgutil.iter_modules(package.__path__):
            for value in vars(importlib.import_module(f'{package.__name__}.{info.name}')).values():
                for candidate in (value if isinstance(value, tuple) else (value,)):
                    if isinstance(candidate, Stage):
                        STAGES_BY_KEY.setdefault(candidate.KEY, candidate)
    for candidate in gc.get_objects():
        if isinstance(candidate, Stage):
            STAGES_BY_KEY.setdefault(candidate.KEY, candidate)
STYLES = ('old', 'new') if MODERN else ('old',)

LEGACY = json.loads((Path(__file__).resolve().parent / 'fixtures' / 'legacy_outcome_texts.json')
                    .read_text(encoding='utf-8'))
BASE = terminal.fresh()


def task(key, code, style):
    record = {'complete': True, 'checked': True, 'attempts': 1}
    if style == 'old':
        record['result'] = LEGACY[key][code]
    else:
        record['outcome_code'] = code
    return record


def run(save, room, call):
    save['room'] = room or save['room']
    game = SimpleNamespace(s=save, save=lambda: None)
    output = StringIO()
    with redirect_stdout(output):
        try:
            value = call(game, save, save['foundation'])
        except Exception as error:  # a probe without the full quest state; compared like any output
            value = f'raised {type(error).__name__}: {error}'
    return [output.getvalue(), repr(value)]


def m(name):
    return importlib.import_module(name)


def stage_of(cls):
    return next(stage for stage in STAGES_BY_KEY.values() if type(stage) is cls)


def medium_letter(game, save):
    reply = stage_of(m('taalreiziger.quests.medium_quests').SettlementReply)
    save['foundation'][reply.KEY] = {'complete': True}
    save['room'] = reply.START
    return reply.observe(game, 'onderzoek de privébrief')


# (probe name, saved stage key, room or None, call(game, save, foundation))
PROBES = [
    ('dock_permit register', 'dock_permit:disposition', m('taalreiziger.quests.dock_permit').INFORMATION,
     lambda g, s, f: m('taalreiziger.quests.dock_permit').observe_permit_outcome(g, 'onderzoek het kaderegister')),
    ('dock_permit reply', 'dock_permit:disposition', m('taalreiziger.quests.dock_permit').LOADING,
     lambda g, s, f: m('taalreiziger.quests.dock_permit').observe_permit_outcome(g, 'praat jasmin over het vervolg')),
    ('harbor charge board', 'harbor_charge:distribution', m('taalreiziger.quests.harbor_second_charge').TOLL,
     lambda g, s, f: m('taalreiziger.quests.harbor_second_charge').observe_public_result(g, 'onderzoek het tariefbericht')),
    ('reopening board', 'reopening_residents:next', m('taalreiziger.quests.reopening_residents').BOARD,
     lambda g, s, f: m('taalreiziger.quests.reopening_residents').observe_resident_update(g, 'onderzoek het heropeningsbericht')),
    ('unsealed letter sender', 'unsealed_letter:circulation', m('taalreiziger.quests.unsealed_letter').EXCHANGE,
     lambda g, s, f: m('taalreiziger.quests.unsealed_letter').observe_letter_circulation(g, 'praat runa over de verspreiding')),
    ('felbarr monument', 'felbarr_memory:inscription', m('taalreiziger.quests.felbarr_memorial').FEL_MEMORIAL,
     lambda g, s, f: m('taalreiziger.quests.felbarr_memorial').observe_memorial(g, 'onderzoek de gedenksteen')),
    ('riverward water notice', 'riverwater:publish', m('taalreiziger.quests.riverward_water').WATER_POINT,
     lambda g, s, f: m('taalreiziger.quests.riverward_water').water_service(g, 'onderzoek openingstijden van het waterpunt')),
    ('awning stock', 'awning_market:publish', None,
     lambda g, s, f: m('taalreiziger.quests.awning_trade').stock(f)),
    ('council outcome', 'marches:decision', None,
     lambda g, s, f: (m('taalreiziger.story.marches_council').outcome(s), sorted(m('taalreiziger.story.marches_council').stations(s)))),
    ('siege hearth', 'marches:sundabar', None,
     lambda g, s, f: (m('taalreiziger.story.marches_siege').local_scene(m('taalreiziger.story.marches_siege').HEARTH, f),
                      m('taalreiziger.story.marches_siege').local_scene('fd_su_gatehouse', f))),
    ('luskan scenes', 'luskan_apprentice:repair', m('taalreiziger.quests.luskan_apprentice').QUAY,
     lambda g, s, f: (m('taalreiziger.quests.luskan_apprentice').local_scene(m('taalreiziger.quests.luskan_apprentice').QUAY, f),
                      m('taalreiziger.quests.luskan_apprentice').local_scene(m('taalreiziger.quests.luskan_apprentice').MARKET, f),
                      m('taalreiziger.quests.luskan_apprentice').observe(g, 'bekijk riske'))),
    ('sundabar plan', 'sundabar_table:site', None,
     lambda g, s, f: m('taalreiziger.quests.sundabar_table').plan(f)),
    ('witness pressure link', m('taalreiziger.quests.witness_quest').STAGES[2].KEY, None,
     lambda g, s, f: m('taalreiziger.quests.witness_quest').pressure_link(s).command),
    ('rehearsal audience model', 'rehearsal:update', None,
     lambda g, s, f: stage_of(m('taalreiziger.quests.music_meeting').AudienceNotice).draft_model_index({}, s)),
    ('adbar offer', 'marches:adbar_offer', None,
     lambda g, s, f: m('taalreiziger.story.marches_adbar').offer_choice(f)),
    ('adbar handoff scene', 'marches:adbar_handoff', None,
     lambda g, s, f: m('taalreiziger.story.marches_adbar').local_scene(m('taalreiziger.story.marches_adbar').AWNING, f)),
    ('felbarr terms', 'marches:felbarr_terms', None,
     lambda g, s, f: (m('taalreiziger.story.marches_felbarr').terms_choice(f),
                      m('taalreiziger.story.marches_felbarr').local_scene(m('taalreiziger.story.marches_felbarr').COURT, f))),
    ('felbarr closure', 'marches:mara_closure', None,
     lambda g, s, f: (m('taalreiziger.story.marches_felbarr').private_choice(f),
                      m('taalreiziger.story.marches_felbarr').local_scene(m('taalreiziger.story.marches_felbarr').MARA_PATH, f))),
    ('south reception', 'marches_south:help', None,
     lambda g, s, f: m('taalreiziger.story.marches_south').reception(f)),
    ('silver marches public scope', 'marches:lead', None,
     lambda g, s, f: m('taalreiziger.story.silver_marches').public_scope(g)),
    ('inland refuge scene', 'marches:refuge', m('taalreiziger.story.marches_inland').REFUGE,
     lambda g, s, f: m('taalreiziger.story.marches_inland').local_scene(m('taalreiziger.story.marches_inland').REFUGE, f)),
    ('ordinary invitation', 'ordinary:invitation', None,
     lambda g, s, f: (m('taalreiziger.quests.ordinary_lives').local_scene(m('taalreiziger.quests.ordinary_lives').BENCH, f),
                      m('taalreiziger.quests.ordinary_lives').local_scene(m('taalreiziger.quests.ordinary_lives').ROW_HOUSES, f))),
    ('approaches pass on', 'approaches:pass_on', None,
     lambda g, s, f: (m('taalreiziger.quests.local_approaches').local_scene(m('taalreiziger.quests.local_approaches').TRIBOAR, f),
                      m('taalreiziger.quests.local_approaches').local_scene(m('taalreiziger.quests.local_approaches').CROSSING, f))),
    ('academy notice', 'academy_cover:publish', m('taalreiziger.quests.academy_cover').DESK,
     lambda g, s, f: m('taalreiziger.quests.academy_cover').observe_notice(g, 'onderzoek aangepast lesrooster')),
    ('listening bulletin', 'listening_survey:publish', m('taalreiziger.quests.listening_survey').PUBLIC,
     lambda g, s, f: STAGES_BY_KEY['listening_survey:publish'].observe(g, 'onderzoek het enquêtebord')),
    ('medium private letter', 'medium:billing:terms', None, lambda g, s, f: medium_letter(g, s)),
    ('campaign reward result', 'felbarr_memory:inscription', None,
     lambda g, s, f: m('taalreiziger.engine.campaign_rewards').result(s, STAGES_BY_KEY['felbarr_memory:inscription'])),
]
for key in sorted({k for k, *_ in m('taalreiziger.quests.music_and_markets').SCENES}):
    rooms = sorted({room for k, room, *_ in m('taalreiziger.quests.music_and_markets').SCENES if k == key})
    PROBES.append((f'music_and_markets {key}', key, None,
                   lambda g, s, f, rooms=rooms: [m('taalreiziger.quests.music_and_markets').local_scene(r, f) for r in rooms]))

# Generic readers in linked_quest, for every stage with alternatives.
for key, stage in sorted(STAGES_BY_KEY.items()):
    if key not in LEGACY:
        continue
    PROBES.append((f'{key} outcome fixture', key, stage.START,
                   lambda g, s, f, stage=stage: stage.observe(g, 'onderzoek ' + stage.outcome_fixture)))
    PROBES.append((f'{key} quest lees', key, stage.START, lambda g, s, f, stage=stage: stage.perform(g, 'lees')))
    PROBES.append((f'{key} draft model', key, None,
                   lambda g, s, f, stage=stage: stage.draft_model_index(f[stage.KEY], s)))
    if MODERN:
        PROBES.append((f'{key} chosen', key, None, lambda g, s, f, key=key: chosen(f[key], key)))
for stage in STAGES_BY_KEY.values():
    if isinstance(stage, ConditionalUpdate) and stage.predecessor in LEGACY:
        PROBES.append((f'{stage.KEY} update from {stage.predecessor}', stage.predecessor, None,
                       lambda g, s, f, stage=stage: stage.current(s)))

results = {}
for name, key, room, call in PROBES:
    for code in LEGACY[key]:
        for style in STYLES:
            save = deepcopy(BASE)
            save['foundation'][key] = task(key, code, style)
            save['acceptedQuests'] = []
            results[f'{name} | {code} | {style}'] = run(save, room, call)
if MODERN:
    results['outcome ids'] = {key: {code: [STAGES_BY_KEY[key].outcome_id(task(key, code, style)) for style in STYLES]
                                    for code in codes} for key, codes in LEGACY.items()}
print(json.dumps(results, ensure_ascii=False))
