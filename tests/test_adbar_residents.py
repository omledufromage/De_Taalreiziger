"""Visit Adbar's new loop and verify the delivery chain in a real save."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_residents as halls
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, action, text=None, room=None):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(action)
    result = output.getvalue()
    if text:
        assert text in result, (action, result)
    if room:
        assert game.s['room'] == room, (action, result)


rooms = {halls.ENTRY, halls.RECEIVING, halls.NOTICE, halls.DELIVERY, halls.ROUTE,
         halls.QUIET, 'fd_ca_boot_bench', 'fd_ca_shared_landing'}
inverse = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for key in rooms:
    for direction, neighbor in terminal.ROOMS[key]['exits'].items():
        assert terminal.ROOMS[neighbor]['exits'][inverse[direction]] == key
assert all(a not in rooms and b not in rooms for a, b in quest_system.ENTRY_REQUIREMENTS)

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_sm_r00'
    terminal.persist('adbar', save)
    game = terminal.Game('adbar')
    command(game, 'reis Citadel Adbar gewone', '78 koperstukken', 'fd_ca_r00')
    command(game, 'quest reeks', halls.TITLE)
    command(game, 'zuid', room='fd_ca_r04')
    command(game, 'zuid', room='fd_ca_r08')
    command(game, 'west', room=halls.ENTRY)
    command(game, 'bekijk elke', 'Leverancier Elke')
    command(game, 'west', room=halls.ROUTE)
    command(game, 'zuid', room=halls.RECEIVING)
    command(game, 'quest aanbod', 'Op slot: Waar wachten de dozen? [A2]')
    command(game, 'oost', room=halls.NOTICE)
    command(game, 'quest aanbod', 'Op slot: Een doorgang die vrij blijft [B1]')
    command(game, 'west', room=halls.RECEIVING)
    command(game, 'noord', room=halls.ROUTE)
    command(game, 'oost', room=halls.ENTRY)

    command(game, 'quest neem De deur voor de kar', 'De deur voor de kar [A1]')
    command(game, 'quest antwoord brede deur', 'Lees eerst beide bronnen')
    command(game, 'praat elke over de kar', 'twee dozen')
    command(game, 'west', room=halls.ROUTE)
    command(game, 'onderzoek de wegwijzer', 'Te voet naar de kleine deur')
    command(game, 'oost', room=halls.ENTRY)
    command(game, 'quest antwoord kleine deur', 'voor een kar')
    command(game, 'quest antwoord Door de brede deur!', 'Gebruik quest inleveren')
    game = terminal.Game('adbar')
    assert not quest_system.done(game.s, halls.STAGES[0].KEY)
    before = dict(game.s['foundation']['purse'])
    command(game, 'quest inleveren', '1 zilverstuk')
    after = game.s['foundation']['purse']                      # a silver reward is received as a silver coin, not 10 copper
    assert after['zilver'] == before['zilver'] + 1 and after['koper'] == before['koper'] and after['goud'] == before['goud'], (before, after)
    command(game, 'quest inleveren')
    command(game, 'onderzoek de routekaart', 'brede deur als ingang')
    command(game, 'west', room=halls.ROUTE)
    command(game, 'zuid', room=halls.RECEIVING)
    command(game, 'bekijk mette', 'Ontvangstmedewerkster Mette')

    command(game, 'quest neem Waar wachten de dozen?', 'Waar wachten de dozen? [A2]')
    command(game, 'onderzoek de ontvangstkaart', 'tot samen vijftien kilo')
    command(game, 'zuid', room=halls.DELIVERY)
    command(game, 'onderzoek de leverlijst', 'De kar komt om 16 uur aan')
    command(game, 'noord', room=halls.RECEIVING)
    command(game, 'quest antwoord tafel 12 kilo', 'om 16 uur vrij')
    command(game, 'quest antwoord rek twaalf kilo', 'Gebruik quest inleveren')
    command(game, 'quest inleveren', '16 koperstukken')
    game = terminal.Game('adbar')
    command(game, 'onderzoek het ontvangstboek', 'Samen wegen ze twaalf kilo')
    command(game, 'oost', room=halls.NOTICE)
    command(game, 'bekijk elsa', 'Bewoonster Elsa')

    command(game, 'quest neem Een doorgang die vrij blijft', 'Een doorgang die vrij blijft [B1]')
    command(game, 'onderzoek de aantekening', 'Drorn Waranvil')
    command(game, 'oost', room=halls.QUIET)
    command(game, 'onderzoek de melding', 'Zet de lege kar naast het rek')
    command(game, 'west', room=halls.NOTICE)
    command(game, 'quest antwoord brede deur naast het rek', 'Lees de twee momenten apart')
    command(game, 'quest antwoord kleine deur naast het rek', 'Zelfcheck')
    command(game, 'quest inleveren', '29 koperstukken')
    command(game, 'quest inleveren')
    game = terminal.Game('adbar')
    command(game, 'onderzoek het bewonersbericht', 'De kleine deur blijft vrij')
    assert purse.purse_value(game.s['foundation']) == 300 - 78 + 10 + 16 + 29
    assert all(quest_system.done(game.s, stage.KEY) for stage in halls.STAGES)
    evidence = game.s['foundation']['learning_evidence']
    assert [entry['task'] for entry in evidence] == [stage.KEY for stage in halls.STAGES]
    assert [entry['attempts'] for entry in evidence] == [2, 2, 2]

    command(game, 'oost', room=halls.QUIET)
    command(game, 'zuid', room='fd_ca_boot_bench')
    command(game, 'onderzoek de laars', 'Het pad naar de kleine deur is vrij')
    command(game, 'oost', room='fd_ca_shared_landing')
    command(game, 'noord', room='fd_ca_r10')
    assert rooms <= set(game.s['visited'])
    command(game, 'noord', room='fd_ca_r06')
    command(game, 'west', room='fd_ca_r05')
    command(game, 'west', room='fd_ca_r04')
    command(game, 'noord', room='fd_ca_r00')
    command(game, 'reis silverymoon gewone', '78 koperstukken', 'fd_sm_r00')

print('PASS: Adbar residential delivery, A1–A2–B1 sequence, saved notices and paid return')
