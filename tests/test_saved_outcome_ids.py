"""Saved quest outcomes are stable IDs; old saves holding only Dutch text keep their outcome.

Covers: every reader of a saved stage outcome (old-style save with the Dutch text and new-style
save with the outcome ID give identical output), the same after all outcome texts are reworded
in a copy of the content files, new saves storing the ID, the class-action status IDs and the
plan IDs of dock_cart, rebuilding_yard and dock_neighbourhood.
"""
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import replace
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from tools.project_copy import copy_project
from taalreiziger.paths import CONTENT_DIR, PROJECT_ROOT
CONTENT_REL = CONTENT_DIR.relative_to(PROJECT_ROOT)

from taalreiziger import terminal  # noqa: E402
from taalreiziger.engine import class_actions  # noqa: E402
from taalreiziger.quests import dock_cart, dock_neighbourhood, dock_permit, quest_system, rebuilding_yard  # noqa: E402
from taalreiziger.quests import linked_quest  # noqa: E402
from taalreiziger.quests.linked_quest import (  # noqa: E402
    STAGES_BY_KEY, chosen, legacy_outcomes, outcome_fingerprint, resolve_outcome,
)
from taalreiziger.story import marches_council  # noqa: E402

LEGACY = json.loads((ROOT / 'tests/fixtures/legacy_outcome_texts.json').read_text(encoding='utf-8'))
MARK = ' (herschreven)'


def probe(root):
    env = {**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONDONTWRITEBYTECODE': '1', 'NO_COLOR': '1'}
    done = subprocess.run([sys.executable, str(ROOT / 'tests/outcome_probe.py'), str(root)],
                          capture_output=True, text=True, env=env, check=False)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout)


def check_probe(results):
    ids = results.pop('outcome ids')
    for key, codes in ids.items():
        for code, found in codes.items():
            assert found == [code, code], (key, code, found)
    pairs = [name[:-len(' | old')] for name in results if name.endswith(' | old')]
    assert len(pairs) > 400, len(pairs)
    for name in pairs:
        assert results[name + ' | old'] == results[name + ' | new'], name
    return results


# 1. The frozen legacy map matches the fixture of texts stored by saves before outcome IDs.
legacy = legacy_outcomes()
assert legacy.keys() == LEGACY.keys() and len(LEGACY) == 60
for key, codes in LEGACY.items():
    stage = STAGES_BY_KEY[key]
    assert list(stage.outcomes) == list(codes), key
    assert {outcome_fingerprint(text): code for code, text in codes.items()} == legacy[key], key
for stage in STAGES_BY_KEY.values():
    if stage.alternatives:
        assert stage.KEY in LEGACY, stage.KEY
        assert not stage.choice_codes or len(stage.choice_codes) == 1 + len(stage.alternatives), stage.KEY
        assert len(set(stage.outcomes.values())) == len(stage.outcomes), stage.KEY

# 2. Resolution rules, in process.
permit = STAGES_BY_KEY['dock_permit:disposition']
old_main, old_alternative = LEGACY[permit.KEY]['main'], LEGACY[permit.KEY]['alternative']
assert permit.outcome_id({'result': old_alternative}) == 'alternative'
assert permit.outcome_id({'outcome_code': 'alternative', 'result': 'Stale text.'}) == 'alternative'
assert permit.outcome_id({}) is None and permit.outcome_text({}) == permit.result
assert permit.outcome_id({'result': 'Unknown text.'}) is None
assert chosen({'result': 'Unknown text.'}, permit.KEY) == 'Unknown text.'
assert chosen({}, permit.KEY, 'default') == 'default'
reworded = replace(permit, result='Nieuw.', alternatives=((permit.alternatives[0][0], 'Ook nieuw.'),))
assert STAGES_BY_KEY[permit.KEY] is permit  # copies made by replace() are not registered
for code, text in (('main', old_main), ('alternative', old_alternative)):
    assert reworded.outcome_id({'result': text}) == code
    assert reworded.outcome_text({'result': text}) == reworded.outcomes[code]
assert resolve_outcome({'result': old_main}, 'unknown:key', {'main': 'Nieuw.'}) is None
council = STAGES_BY_KEY[marches_council.DECISION]
for code, text in LEGACY[council.KEY].items():
    assert linked_quest.choice_code({'result': text}, council.KEY, {c: 'x' + c for c in council.outcomes}) == code

# 3. Every reader gives the same output for old-style and new-style saves.
current = check_probe(probe(ROOT))

# 4. The same after every outcome text is reworded in a copy of the content files.
with TemporaryDirectory() as folder:
    copy = Path(folder)
    copy_project(copy)
    old_texts = {text for codes in LEGACY.values() for text in codes.values()}
    changed = set()

    def reword(value):
        if isinstance(value, str) and value in old_texts:
            changed.add(value)
            return value + MARK
        if isinstance(value, dict):
            return {key: reword(item) for key, item in value.items()}
        if isinstance(value, list):
            return [reword(item) for item in value]
        return value

    for path in (copy / CONTENT_REL).rglob('*.json'):
        data = json.loads(path.read_text(encoding='utf-8'))
        path.write_text(json.dumps(reword(data), ensure_ascii=False, indent=2), encoding='utf-8')
    assert changed == old_texts, sorted(old_texts - changed)[:3]
    rewritten = check_probe(probe(copy))
assert rewritten.keys() == current.keys()
same_branch = 0
for name, output in current.items():
    if not any(text in ''.join(output) for text in old_texts):
        assert rewritten[name] == output, (name, output, rewritten[name])
        same_branch += 1
    else:
        assert MARK in ''.join(rewritten[name]), name
assert same_branch > 300, same_branch

# 5. New saves store the outcome ID (and still the text, for older versions of the game).
for stage, branch, code in ((permit, 1, 'alternative'), (council, 2, 'local'), (council, 0, 'renewed')):
    save = terminal.fresh()
    save['room'] = stage.START
    save['acceptedQuests'] = [stage.KEY]
    save['foundation'][stage.KEY] = {'sources': [source.command for source in stage.sources]}
    game = SimpleNamespace(s=save, save=lambda: None)
    answers = (stage.answers, *(variants for variants, _ in stage.alternatives))[branch]
    with redirect_stdout(StringIO()):
        linked_quest.Stage.perform(stage, game, 'antwoord ' + answers[0])
    task = save['foundation'][stage.KEY]
    assert task['outcome_code'] == code, (stage.KEY, task)
    assert task['result'] == stage.outcomes[code]
    assert stage.outcome_id(task) == code

# 6. Class-action status IDs: stored words stay in code, the label comes from the content file.
assert class_actions.STATUS_LABELS.keys() == {'oude voorbereiding gelezen', 'bronnen gelezen',
                                              'vergeleken', 'uitgevoerd', 'voorbereid'}   # every stored status has a label
action = class_actions.ACTIONS[0]
for before, stored in (('voorbereid', 'oude voorbereiding gelezen'), (None, 'bronnen gelezen')):
    save = terminal.fresh()
    save['room'] = action.room
    save['acceptedQuests'] = [action.quest]
    if before:
        save['class_actions'] = {action.key: before}
    game = SimpleNamespace(s=save, save=lambda: None)
    labels = {key: 'Label ' + key for key in class_actions.STATUS_LABELS}
    original = class_actions.STATUS_LABELS
    class_actions.STATUS_LABELS = labels  # as if a writer reworded the labels
    try:
        with redirect_stdout(StringIO()):
            assert class_actions.handle(game, 'klasse ' + action.key, {action.role}, {})
        assert save['class_actions'][action.key] == stored
        with redirect_stdout(StringIO()) as output:
            class_actions.handle(game, 'klasse', {action.role}, {})
        assert 'Label ' + stored in output.getvalue()
        old_save = deepcopy(save)  # a save written before this change holds the same word
        with redirect_stdout(StringIO()) as output:
            class_actions.handle(SimpleNamespace(s=old_save, save=lambda: None),
                                 'klasse ' + action.key + ' a|b', {action.role}, {})
        assert action.hint in output.getvalue()  # accepted as 'sources read', so the answer is checked
    finally:
        class_actions.STATUS_LABELS = original

# 7. Plan IDs stored by three quests are code literals, identical to what old saves hold.
assert set(dock_cart.ANSWERS.values()) == set(dock_cart.PLANS) == {'afhalen', 'bezorgen'}
assert all(answer.startswith(plan) for answer, plan in dock_cart.ANSWERS.items()
           if not answer.startswith('bezorger '))
assert set(rebuilding_yard.ANSWERS) == set(rebuilding_yard.PLANS) == {'trap', 'luik'}
assert set(dock_neighbourhood.ANSWERS) == set(dock_neighbourhood.NOTICES) == {'openbaar', 'gesloten'}
for module, plans in ((rebuilding_yard, rebuilding_yard.ANSWERS), (dock_neighbourhood, dock_neighbourhood.ANSWERS)):
    for plan, answers in plans.items():
        assert all(answer.split()[0] == plan for answer in answers), (module.__name__, plan)

assert quest_system and dock_permit  # imported for registration of their stages
print(f'PASS: {len(LEGACY)} stages, {len(current)} reader probes identical for old and new saves, '
      f'{same_branch} unchanged after rewording all {len(old_texts)} outcome texts')
