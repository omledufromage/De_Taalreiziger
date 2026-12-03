"""Narrated echo, phase 2b (CR1-2): the [R33] validator rules for the `begroet` event and the counted-reaction report.

Each rule gets one mutation of a valid fixture. The Dutch is test fixture text, not game content.
"""
import copy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))

from taalreiziger.content_loader import read_content
from taalreiziger.engine import echo
from tools.validate_content import check_npc_reactions, report_counted_reactions, validate_echo_content

CHECKS = 0
BASE = read_content(ROOT / 'tests/fixtures/echo_sample.json')


def check(condition, *details):
    global CHECKS
    CHECKS += 1
    assert condition, details


def validate(data):
    errors, reports = [], []
    catalog = {key: {} for key in ('water', 'lampolie', 'groentesoep', 'gerstpap', 'lantaarn')}
    validate_echo_content(data, catalog, errors, reports)
    return errors, reports


def valid():
    data = copy.deepcopy(BASE)
    data['echo'].update({'draag': ['Je trekt {item} aan.', 'Je doet {item} aan en trekt {it} recht.', 'Voorzichtig trek je {item_deze} aan.'],
                         'eet': ['Je eet {item} op.', 'Je pakt {item} en eet {it} op.', 'Voorzichtig eet je {item} op.'],
                         'drink': ['Je drinkt {item}.', 'Je drinkt {item} uit je fles.', 'Voorzichtig drink je {item}.']})
    data['status'] = {**data['status'], 'honger': 'Je hebt minder honger.', 'verzadigd': 'Je hebt geen honger meer.',
                      'dorst': 'Je hebt minder dorst.', 'gelest': 'Je hebt geen dorst meer.'}
    return data


GOOD = ['{Person} knikt: “Dag, fijn {p:je|u} weer te zien.”', '{Person} kijkt op en glimlacht.', '{Person} groet {p:je|u} kort.']

errors, _ = validate(valid())
check(not [e for e in errors if 'begroet' in e], errors)       # the base: no begroet error

# a manner without its `.bekend` pool
data = valid()
del data['reaction']['begroet']['druk.bekend']
errors, _ = validate(data)
check(any('reaction.begroet.druk.bekend' in e and 'no pool' in e for e in errors), errors)

# a plain pool is not allowed
data = valid()
data['reaction']['begroet']['vriendelijk'] = GOOD
errors, _ = validate(data)
check(any('reaction.begroet.vriendelijk' in e and 'plain pool' in e for e in errors), errors)

# fewer than 3 variants
data = valid()
data['reaction']['begroet']['nors.bekend'] = GOOD[:2]
errors, _ = validate(data)
check(any('reaction.begroet.nors.bekend' in e and 'at least' in e for e in errors), errors)

# no item, price or count fields in a greeting
for field in ('{item}', '{price}', '{count}', '{n}'):
    data = valid()
    data['reaction']['begroet']['formeel.bekend'] = [GOOD[0], GOOD[1], f'{{Person}} bekijkt {field}.']
    errors, _ = validate(data)
    check(any('reaction.begroet.formeel.bekend' in e and 'not available' in e for e in errors), field, errors)

# the NPC's own `npc_reactions.begroet`: at least 3 variants, no item/price/count fields
errors, reports = [], []
check_npc_reactions('npc', {'npc_register': 'u'}, 'begroet', GOOD, errors, reports)
check(not errors, errors)
errors, reports = [], []
check_npc_reactions('npc', {'npc_register': 'u'}, 'begroet', GOOD[:2], errors, reports)
check(any('at least' in e for e in errors), errors)
errors, reports = [], []
check_npc_reactions('npc', {'npc_register': 'u'}, 'begroet', [GOOD[0], GOOD[1], '{Person} telt {price}.'], errors, reports)
check(any('not available' in e for e in errors), errors)

# the count report (a report, not an error): a counted event whose variants all lack the count
reports = []
report_counted_reactions('reaction.koopt_in.druk', 'koopt_in', [(1, 'Wout knikt over {item}.', None)] * 3, reports)
check(len(reports) == 1 and 'count above 1' in reports[0], reports)
reports = []
report_counted_reactions('reaction.koopt_in.druk', 'koopt_in', [(1, 'Wout telt {count} {item}.', None)] * 3, reports)
check(not reports, reports)
reports = []
report_counted_reactions('reaction.begroet.druk', 'begroet', [(1, 'Wout knikt.', None)] * 3, reports)
check(not reports, reports)       # a greeting is no counted event

print(f'{CHECKS} checks passed')
