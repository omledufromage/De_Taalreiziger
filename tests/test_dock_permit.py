"""Follow competing authority claims through the existing Dock Ward."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import dock_permit as permit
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


def take(game, stage):
    walk(game, stage.START)
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    assert game.s['trackedQuest'] == stage.KEY


def sources(game, stage):
    for index, source in enumerate(stage.sources, 1):
        run(game, 'quest route bron ' + str(index), 'Commando bij de bron: ' + source.command)
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    signature, sequence, lobby, disposition = permit.STAGES
    required = {permit.OFFICE, permit.LOADING, permit.WATCH, permit.RECEIVING,
                permit.INFORMATION, permit.YARD, permit.BOARD}
    assert required == {stage.START for stage in permit.STAGES} | {
        source.room for stage in permit.STAGES for source in stage.sources if source.room
    }
    for branch in ('register', 'meeting'):
        terminal.persist(branch, terminal.fresh())
        game = terminal.Game(branch)
        run(game, 'ga leerportaal waterdeep', 'De stadspoort')
        run(game, 'quest route wie tekende voor de kade?', 'Het kantoor voor zeetransport')
        walk(game, permit.INFORMATION)
        run(game, 'onderzoek het kaderegister', 'nog in behandeling')
        run(game, 'quest aanbod', 'Op slot: Wat kan het stadsbestuur nu doen? [C1]')
        walk(game, signature.START)
        run(game, 'quest route wie tekende voor de kade?', 'Typ quest neem ' + signature.TITLE)
        run(game, 'quest neem 0', 'Die opdracht kun je hier nu niet aannemen')
        run(game, 'quest neem ' + signature.TITLE, 'Opdracht aanvaard: ' + signature.TITLE)
        run(game, 'quest stop', 'Geen opdracht meer gevolgd')
        run(game, 'quest route wie tekende voor de kade?', 'Typ quest volg ' + signature.TITLE)
        run(game, 'quest volg ' + signature.TITLE, 'Je volgt: ' + signature.TITLE)
        run(game, signature.sources[0].command, 'Vak 2')
        run(game, 'quest antwoord uitvoering toegang onbevestigd', 'Lees eerst beide bronnen')
        sources(game, signature)
        run(game, 'quest antwoord aanvraag toegang goedgekeurd', 'het vak met de handtekening')
        run(game, 'quest antwoord Lossen toegang onbevestigd!', signature.result)
        run(game, 'quest inleveren', '19 koperstukken')

        take(game, sequence)
        sources(game, sequence)
        run(game, 'quest antwoord gedeeld stadswacht', 'Wie moet volgens de regeling')
        run(game, 'quest antwoord gedeeld gebruik het stadsloket', sequence.result)
        run(game, 'quest inleveren', '25 koperstukken')
        game = terminal.Game(branch)

        take(game, lobby)
        sources(game, lobby)
        run(game, 'quest antwoord voorwaardelijk goedkeuring', 'Wat heeft Jalester')
        run(game, 'quest antwoord voorwaardelijk alleen overleg', lobby.result)
        run(game, 'quest inleveren', '31 koperstukken')

        take(game, disposition)
        sources(game, disposition)
        run(game, 'quest antwoord gezamenlijk overleg exclusief', 'Wat mag volgens Lotte nog niet wijzigen')
        decision = ('openbaar register gedeeld' if branch == 'register' else 'overleg tussen beide partijen gedeeld')
        result = permit.REGISTER_NOTE if branch == 'register' else permit.MEETING
        run(game, 'quest antwoord ' + decision, result)
        model = 'De handtekening van de ploeg' if branch == 'register' else 'We nodigen het schippersgilde'
        with patch('builtins.input', return_value='Eigen bericht voor de gebruikers'):
            run(game, 'quest schrijf', model, 'Je tekst blijft buiten je opgeslagen spel')
        run(game, 'bekijk kaderegister', 'nog in behandeling')
        game = terminal.Game(branch)
        run(game, 'quest inleveren', '39 koperstukken')
        run(game, 'quest inleveren')
        game = terminal.Game(branch)
        run(game, 'onderzoek het kaderegister', 'gedeeld gebruik',
            'Handtekening van de ploeg' if branch == 'register' else 'Uitnodiging verstuurd')
        walk(game, permit.LOADING)
        run(game, 'praat jasmin over het vervolg', 'waarvoor ik getekend heb' if branch == 'register'
            else 'Tot het overleg lossen wij verder')
        assert 'Eigen bericht voor de gebruikers' not in str(game.s)
        assert purse.purse_value(game.s['foundation']) == 300 + 19 + 25 + 31 + 39
        evidence = game.s['foundation']['learning_evidence']
        assert [entry['task'] for entry in evidence] == [stage.KEY for stage in permit.STAGES]
        assert all(entry['attempts'] == 2 for entry in evidence)

print('PASS: Waterdeep permit scope, two civic remedies, existing rooms, writing and saved outcomes.')
