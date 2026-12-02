"""Verify both captain's limited authority and the old freight assignment."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import high_captain_commitment as story
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *snippets):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(command)
    for snippet in snippets:
        assert snippet in output.getvalue(), (command, snippet, output.getvalue())
    return output.getvalue()


def walk(game, destination):
    route = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert route is not None and all(step.walking for step in route)
    for step in route:
        run(game, step.command)
        assert game.s['room'] == step.destination


def sources(game, stage):
    for idx, source in enumerate(stage.sources, 1):
        run(game, f'quest route bron {idx}', 'Commando bij de bron: ' + source.command)
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    save = terminal.fresh()
    save['room'] = 'fd_nw_stop'
    terminal.persist('luskan', save)
    game = terminal.Game('luskan')
    run(game, 'reis luskan gewone', '30 koperstukken')
    run(game, 'quest route van wie is de toezegging?', 'Het vrachtloket')
    first, second, third = story.STAGES
    walk(game, first.START)
    run(game, 'quest neem ' + first.TITLE, first.TITLE)
    run(game, 'quest antwoord 6 vis', 'Lees eerst beide bronnen')
    sources(game, first)
    run(game, 'quest antwoord 8 zout', 'Tel alleen de kisten')
    run(game, 'quest antwoord Zes kisten met vis!', first.result)
    run(game, 'quest inleveren', '17 koperstukken')

    walk(game, second.START)
    run(game, 'quest neem ' + second.TITLE, second.TITLE)
    sources(game, second)
    run(game, 'quest antwoord baram bevestigd', 'op dit moment in het boek')
    run(game, 'quest antwoord het kantoor van kurth in behandeling', second.result)
    game = terminal.Game('luskan')
    run(game, 'quest inleveren', '25 koperstukken')
    run(game, 'praat jelle over het vertrek', 'wacht nog op het bericht')

    walk(game, third.START)
    run(game, 'quest neem ' + third.TITLE, third.TITLE)
    sources(game, third)
    run(game, 'quest antwoord aanvaarden meteen vertrekken', 'voor de wagen vertrekt')
    run(game, 'quest antwoord voorwaardelijk aanvaarden na bevestiging', third.result)
    with patch('builtins.input', return_value='Mijn eigen antwoord'):
        run(game, 'quest schrijf', 'zodra het kantoor van Kurth', 'Je tekst blijft buiten je opgeslagen spel')
    run(game, 'quest inleveren', '32 koperstukken')
    run(game, 'quest inleveren')
    game = terminal.Game('luskan')
    walk(game, story.MANIFEST)
    run(game, 'bekijk vrachtbericht', 'zes kisten vis', 'Wacht op bevestiging van plek vier')
    assert 'lesson:vrachtbrief' in quest_system.available(game)
    walk(game, story.QUAY)
    run(game, 'praat jelle over het vertrek', 'zodra plek vier is bevestigd')
    assert 'Mijn eigen antwoord' not in str(game.s)
    assert purse.purse_value(game.s['foundation']) == 300 - 30 + 17 + 25 + 32
    evidence = game.s['foundation']['learning_evidence']
    assert [entry['task'] for entry in evidence] == [stage.KEY for stage in story.STAGES]
    assert all(entry['attempts'] == 2 for entry in evidence)

print('PASS: two High Captains, scoped freight promise, validated conditions and persistent handoff.')
