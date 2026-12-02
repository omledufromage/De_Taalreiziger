"""Follow the visitor route from Silverymoon and check each saved unlock."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_chain as adbar
from taalreiziger import terminal

gate = 'fd_ca_r00'
new_rooms = {
    adbar.COURT, adbar.QUEUE, adbar.RAMP, adbar.DISPATCH, adbar.SCALES,
    adbar.LOADING, adbar.INSPECTION, adbar.RECORDS, adbar.LANDING,
    'fd_ca_lockers', 'fd_ca_lookout', 'fd_ca_reading',
}
assert new_rooms <= set(terminal.AREAS[46]['rooms'])
assert set(adbar.ENTRY_REQUIREMENTS.values()) == {stage.KEY for stage in adbar.STAGES}
reverse = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for room_id in new_rooms:
    for direction, destination in terminal.ROOMS[room_id]['exits'].items():
        assert terminal.ROOMS[destination]['exits'][reverse[direction]] == room_id


def command(game, *commands):
    output = StringIO()
    with redirect_stdout(output):
        for line in commands:
            assert game.run(line)
    return output.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_sm_r00'
    terminal.persist('adbar', save)
    game = terminal.Game('adbar')
    assert 'Citadel Adbar' in command(game, 'quest reeks')
    assert 'naar Citadel Adbar' in command(game, 'reis citadel adbar gewone')
    assert game.s['room'] == gate
    arrival_coins = purse.purse_value(game.s['foundation'])
    command(game, 'west')

    paths = (
        (('praat brina over het bezoek', 'noord', 'bekijk bord', 'zuid'),
         'rechts', 'ik meld me links', 'loketbediende brina', 'west', adbar.RAMP),
        (('zuid', 'onderzoek de vrachtbrief', 'noord', 'noord', 'onderzoek het laadbord', 'zuid'),
         'c 40', 'b veertig kilo', 'vrachtbediende edda', 'west', adbar.INSPECTION),
        (('praat drorn waranvil over de doorgang', 'noord', 'onderzoek het verslag', 'zuid'),
         'mijntrap zand is gestort', 'bewonersgang zand is gestort', 'drorn waranvil', 'west', adbar.LANDING),
    )
    for index, (stage, (sources, wrong, correct, person, direction, destination)) in enumerate(zip(adbar.STAGES, paths)):
        assert game.s['room'] == stage.START
        assert '[op slot]' in command(game, 'kaart').split('Uitgangen:\n', 1)[1]
        assert 'op slot' in command(game, 'ga naar ' + terminal.ROOMS[destination]['name'])
        assert game.s['room'] == stage.START
        assert terminal.ROOMS[stage.START]['npc'] in command(game, 'bekijk ' + person)
        assert stage.TITLE + f' [{stage.LEVEL}]' in command(game, 'quest aanbod')
        command(game, 'quest neem')
        assert 'Lees eerst beide bronnen' in command(game, 'quest antwoord ' + correct)
        output = command(game, *sources)
        assert all(source.text in output for source in stage.sources)
        assert stage.feedback in command(game, 'quest antwoord ' + wrong)
        assert 'Geef eerst' in command(game, 'quest inleveren')
        assert stage.result in command(game, 'quest antwoord ' + correct)
        assert 'op slot' in command(game, direction)
        game = terminal.Game('adbar')
        assert 'op slot' in command(game, direction)
        command(game, 'quest inleveren', 'quest inleveren')
        fixture = terminal.ROOMS[stage.START]['item']['nl']
        assert stage.result in command(game, 'onderzoek ' + fixture)
        game = terminal.Game('adbar')
        assert '[op slot]' not in command(game, 'kaart').split('Uitgangen:\n', 1)[1]
        command(game, direction)
        assert game.s['room'] == destination
        if index == 0:
            assert 'vrachtloket: west' in command(game, 'onderzoek wegwijzer')
            command(game, 'noord')
            assert 'groen kaartje' in command(game, 'onderzoek kaartje')
            command(game, 'zuid', 'west')

    assert 'Leeszaal: west' in command(game, 'onderzoek plattegrond')
    command(game, 'noord')
    assert 'gesmolten metaal' in command(game, 'onderzoek uitlegbord')
    command(game, 'zuid', 'west')
    assert 'Zelfcheck' in command(game, 'onderzoek leesblad')
    assert new_rooms <= set(game.s['visited'])
    assert purse.purse_value(game.s['foundation']) == arrival_coins + sum(s.reward for s in adbar.STAGES)
    assert [e['task'] for e in game.s['foundation']['learning_evidence']] == [s.KEY for s in adbar.STAGES]
    assert all(e['attempts'] == 2 for e in game.s['foundation']['learning_evidence'])
    command(game, *(['oost'] * 6))
    assert game.s['room'] == gate
    assert 'naar Silverymoon' in command(game, 'reis silverymoon gewone')

print('PASS: 12 Adbar rooms, paid arrival and return, all three Dutch stages, retry and saved entry checks')
