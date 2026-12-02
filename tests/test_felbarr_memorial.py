"""Walk/ride the northern corridor and submit both original Felbarr inscriptions."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_chain
from taalreiziger.quests import felbarr_memorial as quest
from taalreiziger.engine import foundation
from taalreiziger.engine import geography
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes

SILVERYMOON = 'fd_sm_r00'
AUVANDELL = 'fd_av_stop'
SUNDABAR = 'fd_su_stop'
FELBARR = 'fd_fe_stop'
NEW_STOPS = (AUVANDELL, SUNDABAR, FELBARR)
LEGS = (
    (SILVERYMOON, AUVANDELL, 'walk_felbarr_pass', 40, 38),
    (AUVANDELL, SUNDABAR, 'walk_felbarr_vale', 24, 26),
    (SUNDABAR, FELBARR, 'walk_felbarr_redrun', 55, 46),
)


def run(game, command, *snippets):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(command)
    for snippet in snippets:
        assert snippet in output.getvalue(), (command, snippet, output.getvalue())
    return output.getvalue()


def plan(game, destination, fastest=False):
    return journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b), fastest=fastest, save=game.s)


def walk(game, destination):
    steps = plan(game, destination)
    assert steps is not None and all(step.walking for step in steps)
    before = clock_minutes(game.s['worldClock'])
    for step in steps:
        output = run(game, step.command)
        assert game.s['room'] == step.destination, (step, output)
    assert game.s['room'] == destination
    assert clock_minutes(game.s['worldClock']) - before == sum(step.minutes for step in steps)
    return steps


def take(game, stage):
    walk(game, stage.START)
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    assert game.s['trackedQuest'] == stage.KEY


def sources(game, stage):
    for number, source in enumerate(stage.sources, 1):
        run(game, f'quest route bron {number}', 'Commando bij de bron: ' + source.command)
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


for place, expected in (('Auvandell', 3), ('Sundabar', 6), ('Citadel Felbarr', 12)):
    region, = (area for area in terminal.AREAS.values() if area['name'] == place)
    original_rooms = [key for key in region['rooms'] if not key.startswith('marches_')]
    assert len(original_rooms) == expected
    assert all(terminal.ROOMS[key]['area'] == region['id'] for key in region['rooms'])
    assert foundation.STOP_NAMES[region['hub']] == place
    assert any(terminal.ROOMS[key]['level'] == 'A1' for key in region['rooms'])
    assert all(terminal.ROOMS[key]['item']['collectible'] is False for key in region['rooms'])

assert all(quest_system.blocked_entry(terminal.fresh(), first, last) is None for first, last, *_ in LEGS)
assert terminal.ROOMS['fd_fe_lowroad']['exits'] == {'oost': 'fd_fe_workbench'}
assert not any(terminal.ROOMS[key]['area'] == 46 for key in terminal.ROOMS[FELBARR]['exits'].values())
assert all('transit_service' not in terminal.ROOMS[stop] for stop in NEW_STOPS)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    save = terminal.fresh()
    save['room'] = SILVERYMOON
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('return', save)
    game = terminal.Game('return')
    run(game, 'atlas', 'Alle 17 nederzettingen', 'Silverymoon via Auvandell naar Sundabar',
        'Citadel Felbarr ↔ Sundabar')
    run(game, 'reisplan citadel felbarr', '0 koperstukken, 238 uur en 0 minuten', 'Snelste',
        'bergweg naar de splitsing')
    run(game, 'kaart', 'bergweg naar de splitsing')
    run(game, 'ga bergroute naar citadel adbar', 'De laatste bermbank buiten de stad')
    assert game.s['room'] == 'walk_pass_bank'
    walk(game, SILVERYMOON)
    for here, there, landmark, hours, price in LEGS:
        assert game.s['room'] == here
        assert foundation.ROAD_LINKS[here][there] == foundation.ROAD_LINKS[there][here] == {
            'hours': hours, 'price': price,
        }
        assert sum(step.minutes for step in plan(game, there, fastest=True)) == max(12, hours // 2) * 60
        steps = walk(game, there)
        assert sum(step.price for step in steps) == 0
        assert sum(step.minutes for step in steps) == hours * 120
        assert landmark in {step.destination for step in steps}
    game = terminal.Game('return')
    for start, target, landmark, hours, _ in reversed(LEGS):
        assert game.s['room'] == target
        run(game, 'reis ' + foundation.STOP_NAMES[start] + ' gewone', 'niet genoeg geld')
        steps = walk(game, start)
        assert any(step.destination == landmark for step in steps)
        assert sum(step.minutes for step in steps) == hours * 120
    assert purse.purse_value(game.s['foundation']) == 0
    assert not game.s['foundation']['journeys']

    copy, waybill, shelter, compare, inscription = quest.STAGES
    for branch in ('joint', 'attributed'):
        save = terminal.fresh()
        save['room'] = SILVERYMOON
        terminal.persist(branch, save)
        game = terminal.Game(branch)
        run(game, 'quest route twee versies van de terugkeer', 'De rustige leeszaal in Silverymoon')
        take(game, copy)
        run(game, 'quest antwoord ontvangen auvandell', 'Lees eerst beide bronnen')
        sources(game, copy)
        run(game, 'quest antwoord goedgekeurd auvandell', 'de stempel en het lege vak')
        run(game, 'quest antwoord Alleen ontvangen Auvandell!', copy.result)
        run(game, 'quest inleveren', '17 koperstukken')

        walk(game, SILVERYMOON)
        run(game, 'reis auvandell gewone verken', 'geen verkenbare tussenstop')
        assert purse.purse_value(game.s['foundation']) == 317
        clock = clock_minutes(game.s['worldClock'])
        run(game, 'reis auvandell gewone', '38 koperstukken')
        assert clock_minutes(game.s['worldClock']) - clock == 40 * 60
        take(game, waybill)
        sources(game, waybill)
        run(game, 'quest antwoord sundabar felbarr', 'eerste bestemming')
        run(game, 'quest antwoord kist felbarr gezinnen sundabar', waybill.result)
        run(game, 'quest inleveren', '22 koperstukken')
        walk(game, 'fd_av_rest')
        run(game, 'prijzen', 'het brood')
        run(game, 'koop brood', '8 koperstukken')
        walk(game, AUVANDELL)
        run(game, 'reis sundabar snelle', '56 koperstukken')
        assert game.s['room'] == SUNDABAR
        take(game, shelter)
        sources(game, shelter)
        run(game, 'quest antwoord opvang bevestigd iedereen terug', 'een datum van terugkeer')
        run(game, 'quest antwoord onderdak bevestigd terugkeer onbekend', shelter.result)
        run(game, 'quest inleveren', '27 koperstukken')
        walk(game, SUNDABAR)
        assert sum(step.minutes for step in walk(game, FELBARR)) == 110 * 60

        walk(game, inscription.START)
        run(game, 'quest aanbod', 'Op slot: Ruimte voor twee herinneringen [C1]')
        walk(game, quest.FEL_MEMORIAL)
        run(game, 'onderzoek de gedenksteen', 'De steen wacht op een goedgekeurde tekst.')
        take(game, compare)
        sources(game, compare)
        run(game, 'quest antwoord alle gezinnen iedereen terug', 'Bera noemt haar moeder en haar tante')
        run(game, 'quest antwoord de dragers terugkeer onbevestigd', compare.result)
        run(game, 'quest inleveren', '33 koperstukken')
        take(game, inscription)
        sources(game, inscription)
        walk(game, quest.FEL_AUDIENCE)
        run(game, 'bekijk koningin tithmel', 'Tithmel leest de aantekeningen')
        walk(game, inscription.START)
        run(game, 'quest antwoord gezamenlijke tekst archief met namen', 'Kijk bij Morinn')
        run(game, 'quest antwoord bronvermelding steen zonder namen', 'Kijk bij Morinn')
        decision = 'gezamenlijke versie archief zonder namen' if branch == 'joint' else 'vermelding met bronnen archief zonder namen'
        engraving = quest.JOINT_INSCRIPTION if branch == 'joint' else quest.ATTRIBUTED_INSCRIPTION
        run(game, 'quest antwoord ' + decision, 'Gebruik quest inleveren')
        with patch('builtins.input', return_value='Een eigen voorstel'):
            run(game, 'quest schrijf', engraving, 'Je tekst blijft buiten je opgeslagen spel')
        game = terminal.Game(branch)
        handed_in = run(game, 'quest inleveren', '45 koperstukken')
        assert 'bijzondere beloning: de berglaarzen van felbarr' in handed_in.lower() and '\nBijzondere beloning: ' in '\n' + handed_in
        assert 'Bijzondere beloning' not in run(game, 'quest inleveren')
        run(game, 'verzameling steenafdruk', engraving, 'praat bera over drorn')
        walk(game, quest.FEL_MEMORIAL)
        game = terminal.Game(branch)
        run(game, 'bekijk gedenksteen', engraving)
        walk(game, quest.FEL_ARCHIVE)
        run(game, 'onderzoek het eerdere voorstel', 'Bij de heropening keerden alle gezinnen terug', 'ontwerptekst')
        walk(game, quest.FEL_FAMILIES)
        run(game, 'praat bera over de afgewerkte tekst',
            'Ik ben blij' if branch == 'joint' else 'kunnen verschillen')
        assert 'Een eigen voorstel' not in str(game.s)
        assert purse.purse_value(game.s['foundation']) == 300 + 17 - 38 + 22 - 8 - 56 + 27 + 33 + 45
        assert [data['task'] for data in game.s['foundation']['learning_evidence']] == [stage.KEY for stage in quest.STAGES]
        assert [data['attempts'] for data in game.s['foundation']['learning_evidence']] == [2, 2, 2, 2, 3]
        run(game, 'quest route twee versies van de terugkeer', 'Deze reeks is afgerond.')
        run(game, 'praat bera over drorn', 'in Adbar bij de wacht gediend')
        walk(game, adbar_chain.COURT)
        for old_stage in adbar_chain.STAGES[:2]:
            take(game, old_stage)
            sources(game, old_stage)
            run(game, 'quest antwoord ' + old_stage.answers[0], old_stage.result)
            run(game, 'quest inleveren', old_stage.result)
        walk(game, adbar_chain.INSPECTION)
        game = terminal.Game(branch)
        run(game, 'praat drorn over de gedenksteen', 'Ik was erbij toen we Felbarr heroverden',
            'onderdak boden' if branch == 'joint' else 'Met die bronvermelding')

print('PASS: three reversible northern legs, zero-fare return, both tested inscriptions, actual commerce and reload.')
