"""Walk the complete Gray Harbor follow-up through the terminal dispatcher."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import gray_harbor_chain as harbor
from taalreiziger.quests import quest_system
from taalreiziger import terminal

GATE = 'fd_bg_r00'
BENCH = harbor.BENCH
RACK = 'fd_bg_linen_rack'
ARCHIVE = 'fd_bg_old_records'
new_rooms = {harbor.START, harbor.DOCK, harbor.OFFICE, BENCH, harbor.WINDOW, harbor.MESSAGES, RACK, ARCHIVE}
assert new_rooms <= set(terminal.AREAS[44]['rooms'])
opposite = {'noord': 'zuid', 'zuid': 'noord', 'oost': 'west', 'west': 'oost'}
for key in new_rooms:
    room = terminal.ROOMS[key]
    for direction, destination in room['exits'].items():
        assert terminal.ROOMS[destination]['exits'][opposite[direction]] == key


def command(game, *lines):
    out = StringIO()
    with redirect_stdout(out):
        for line in lines:
            assert game.run(line)
    return out.getvalue()


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups',
):
    fresh = terminal.fresh()
    fresh['room'] = 'fd_df_stop'
    terminal.persist('gray', fresh)
    game = terminal.Game('gray')
    assert harbor.TITLE in command(game, 'quest reeks')
    command(game, "reis baldur's gate gewone")
    assert game.s['room'] == GATE
    balance = purse.purse_value(game.s['foundation'])
    command(game, 'zuid', 'zuid', 'oost', 'zuid', 'zuid')
    assert game.s['room'] == harbor.START
    command(game, 'west', 'west')
    assert 'op slot' in command(game, 'quest reeks')
    assert 'Op slot' in command(game, 'quest neem')
    assert not game.s['acceptedQuests']
    command(game, 'oost', 'oost')

    paths = (
        (('onderzoek bestelblad', 'zuid', 'bekijk ontvangstbon', 'noord'), '8 0', 'vijf ontvangen drie onderweg'),
        (('onderzoek opslagafspraak', 'zuid', 'praat yara over de rol', 'noord'), 'terug stof', 'tafel b alleen de verpakking'),
        (('onderzoek leveringsbericht', 'zuid', 'bekijk de voorwaarden', 'noord'), 'terugbetaling geannuleerd', 'bevestiging nog niet bevestigd'),
    )
    for index, (stage, (sources, wrong, right)) in enumerate(zip(harbor.STAGES, paths)):
        assert game.s['room'] == stage.START
        assert stage.TITLE + f' [{stage.LEVEL}]' in command(game, 'quest aanbod')
        person = terminal.ROOMS[stage.START]['npc']
        assert person in command(game, 'bekijk ' + person)
        command(game, 'quest neem')
        assert 'Lees eerst' in command(game, 'quest antwoord ' + right)
        output = command(game, *sources)
        assert all(source.text in output for source in stage.sources)
        assert stage.feedback in command(game, 'quest antwoord ' + wrong)
        assert 'Geef eerst' in command(game, 'quest inleveren')
        assert stage.result in command(game, 'quest antwoord ' + right)
        if index < 2:
            command(game, 'west')
            assert 'Op slot' in command(game, 'quest neem')
            command(game, 'oost')
        game = terminal.Game('gray')
        assert not quest_system.done(game.s, stage.KEY)
        result = command(game, 'quest inleveren', 'quest inleveren')
        assert result.count('de Speld van Twee Vakken') == (1 if index == 2 else 0)
        game = terminal.Game('gray')
        assert quest_system.done(game.s, stage.KEY)
        fixture = terminal.ROOMS[stage.START]['item']['nl']
        assert stage.result in command(game, 'onderzoek ' + fixture)
        if index < 2:
            command(game, 'west')

    command(game, 'noord')
    assert '1482 DR' in command(game, 'onderzoek historische notitie')
    command(game, 'zuid', 'oost', 'noord')
    assert 'Alleen droge rollen' in command(game, 'onderzoek etiket')
    command(game, 'zuid', 'zuid')
    assert game.s['room'] == BENCH
    assert 'Controleur Yara' in command(game, 'bekijk yara')
    assert new_rooms <= set(game.s['visited'])
    assert purse.purse_value(game.s['foundation']) == balance + sum(stage.reward for stage in harbor.STAGES)
    assert [entry['task'] for entry in game.s['foundation']['learning_evidence']] == [stage.KEY for stage in harbor.STAGES]
    command(game, 'oost', 'noord', 'noord', 'noord', 'west', 'noord', 'noord')
    assert game.s['room'] == GATE
    command(game, 'reis daggerford gewone')
    assert game.s['room'] == 'fd_df_stop'

print('PASS: eight harbor rooms, both prerequisite locks, sources, retries, save and reload, and paid return')
