"""Play the study chain from Everlund and continue on to Citadel Adbar."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger.quests import silverymoon_study as study
from taalreiziger import terminal

new_rooms = {
    study.ENTRY, study.BOARD, study.BOOKING, study.HOURS, study.NOTICE, study.UPDATE,
    'fd_sm_notice_bench', 'fd_sm_north_porch', 'fd_sm_public_reading', 'fd_sm_return_desk',
}
assert new_rooms <= set(terminal.AREAS[45]['rooms'])
opposite = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for room in new_rooms:
    for direction, destination in terminal.ROOMS[room]['exits'].items():
        assert terminal.ROOMS[destination]['exits'][opposite[direction]] == room


def command(game, *lines):
    out = StringIO()
    with redirect_stdout(out):
        for line in lines:
            assert game.run(line)
    return out.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_ev_r00'
    terminal.persist('study', save)
    game = terminal.Game('study')
    assert study.TITLE in command(game, 'quest reeks')
    assert 'naar Silverymoon' in command(game, 'reis silverymoon gewone')
    balance = purse.purse_value(game.s['foundation'])
    command(game, *(['zuid'] * 4))
    assert game.s['room'] == study.ENTRY
    command(game, 'west')
    assert 'Op slot' in command(game, 'quest neem')
    command(game, 'oost')

    tries = (
        (('praat mila over het bezoek', 'zuid', 'bekijk programma', 'noord'), 'b', 'in zaal a'),
        (('praat sem over de boeking', 'zuid', 'onderzoek het uurrooster', 'noord'), '19:00', 'om halfzeven'),
        (('onderzoek oude wegwijzer', 'zuid', 'bekijk wijziging', 'noord'), 'zuid blijft', 'noorddeur blijft'),
    )
    for index, (stage, (sources, wrong, answer)) in enumerate(zip(study.STAGES, tries)):
        assert stage.TITLE + f' [{stage.LEVEL}]' in command(game, 'quest aanbod')
        npc = terminal.ROOMS[stage.START]['npc']
        assert npc in command(game, 'bekijk ' + npc)
        command(game, 'quest neem')
        assert 'Lees eerst' in command(game, 'quest antwoord ' + answer)
        found = command(game, *sources)
        assert all(source.text in found for source in stage.sources)
        assert stage.feedback in command(game, 'quest antwoord ' + wrong)
        assert 'Geef eerst' in command(game, 'quest inleveren')
        assert stage.result in command(game, 'quest antwoord ' + answer)
        game = terminal.Game('study')
        assert not quest_system.done(game.s, stage.KEY)
        if index < 2:
            command(game, 'west')
            assert 'Op slot' in command(game, 'quest neem')
            command(game, 'oost')
        command(game, 'quest inleveren', 'quest inleveren')
        game = terminal.Game('study')
        assert quest_system.done(game.s, stage.KEY)
        fixture = terminal.ROOMS[stage.START]['item']['nl']
        assert stage.result in command(game, 'onderzoek ' + fixture)
        if index < 2:
            command(game, 'west')

    command(game, 'noord')
    assert 'Zelfcheck' in command(game, 'onderzoek oefenkaartje')
    command(game, 'zuid', 'west')
    assert 'Noorddeur' in command(game, 'onderzoek deurkaartje')
    command(game, 'west')
    assert 'kort verhaal' in command(game, 'onderzoek blad voor lezers')
    command(game, 'oost', 'oost', 'oost', 'noord')
    assert 'boeken bovenaan' in command(game, 'onderzoek kaartje op het rek')
    assert new_rooms <= set(game.s['visited'])
    assert purse.purse_value(game.s['foundation']) == balance + sum(stage.reward for stage in study.STAGES)
    assert [e['task'] for e in game.s['foundation']['learning_evidence']] == [stage.KEY for stage in study.STAGES]

    command(game, 'zuid', 'oost', *(['noord'] * 4))
    assert game.s['room'] == 'fd_sm_r00'
    assert 'naar Citadel Adbar' in command(game, 'reis citadel adbar gewone')
    assert game.s['room'] == 'fd_ca_r00'

print('PASS: ten study rooms, Everlund–Silverymoon–Adbar, Dutch checks, retries and saved hand-ins')
