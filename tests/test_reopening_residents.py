"""Test the reopening dispute without disturbing Neverwinter's older cases."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.quests import reopening_residents as reopening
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
    for index, source in enumerate(stage.sources, 1):
        run(game, f'quest route bron {index}', 'Commando bij de bron: ' + source.command)
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    announce, inspection, proof, final = reopening.STAGES
    expected = {reopening.MEETING, reopening.SQUARE, reopening.WORKS, reopening.TERRACE,
                reopening.HOUSING, reopening.LIBRARY, reopening.DESK, reopening.BOARD}
    assert expected == {stage.START for stage in reopening.STAGES} | {
        source.room for stage in reopening.STAGES for source in stage.sources if source.room
    }
    for branch in ('private', 'joint'):
        save = terminal.fresh()
        save['room'] = 'fd_wd_stop'
        terminal.persist(branch, save)
        game = terminal.Game(branch)
        run(game, 'reis neverwinter gewone', '40 koperstukken')
        run(game, 'quest route de bewoners die nog wachten', 'De wijkvergadering')
        walk(game, reopening.MEETING)
        run(game, 'quest route de bewoners die nog wachten', 'Typ quest neem ' + announce.TITLE)
        run(game, 'quest aanbod', 'Een droge gang voor Noor')
        run(game, 'quest neem ' + announce.TITLE, 'Opdracht aanvaard: ' + announce.TITLE)
        run(game, 'quest antwoord bewonersloket donderdag', 'Lees eerst beide bronnen')
        sources(game, announce)
        run(game, 'quest antwoord woningen donderdag', 'Lees na de korte aankondiging')
        run(game, 'quest antwoord Loket vanaf donderdag!', announce.result)
        run(game, 'quest inleveren', '17 koperstukken')

        walk(game, reopening.WORKS)
        run(game, 'quest neem ' + inspection.TITLE, 'Opdracht aanvaard: ' + inspection.TITLE)
        sources(game, inspection)
        run(game, 'quest antwoord begeleid kijken bewoning toegestaan', 'controle die nog ontbreekt')
        run(game, 'quest antwoord kijken onder begeleiding bewoning uitgesteld', inspection.result)
        run(game, 'quest inleveren', '25 koperstukken')
        game = terminal.Game(branch)

        walk(game, reopening.HOUSING)
        run(game, 'quest neem ' + proof.TITLE, 'Opdracht aanvaard: ' + proof.TITLE)
        sources(game, proof)
        run(game, 'quest antwoord aankoopbon sleutel toegekend', 'werkelijk op het adres woonde')
        run(game, 'quest antwoord verklaring van een buur nog geen sleutel', proof.result)
        run(game, 'quest inleveren', '3 zilverstukken')
        run(game, 'praat noor over de volgende stap', 'niet wanneer ik weer iets hoor')

        walk(game, reopening.DESK)
        run(game, 'quest neem ' + final.TITLE, 'Opdracht aanvaard: ' + final.TITLE)
        sources(game, final)
        run(game, 'quest antwoord gezamenlijk overleg meteen verhuizen', 'schriftelijk bericht')
        decision = ('afspraak bij het loket tijdelijk blijven' if branch == 'private'
                    else 'gezamenlijke wijkvergadering tijdelijk blijven')
        chosen = reopening.APPOINTMENT if branch == 'private' else reopening.JOINT
        run(game, 'quest antwoord ' + decision, chosen)
        with patch('builtins.input', return_value='Mijn bericht voor de bewoners'):
            run(game, 'quest schrijf', 'om uw dossier te vervolledigen' if branch == 'private'
                else 'bewijsstukken apart naar het loket', 'Je tekst blijft buiten je opgeslagen spel')
        run(game, 'quest inleveren', '35 koperstukken')
        run(game, 'quest inleveren')
        game = terminal.Game(branch)
        walk(game, reopening.BOARD)
        run(game, 'bekijk heropeningsbericht', 'voorlopig op uw tijdelijke adres blijven',
            'maak een afspraak' if branch == 'private' else 'bespreekt de wachttijd')
        walk(game, reopening.HOUSING)
        run(game, 'praat noor over de volgende stap', 'mijn afspraak' if branch == 'private'
            else 'Mijn verklaring toon ik apart')
        assert 'Mijn bericht voor de bewoners' not in str(game.s)
        assert purse.purse_value(game.s['foundation']) == 300 - 40 + 17 + 25 + 30 + 35
        assert [entry['task'] for entry in game.s['foundation']['learning_evidence']] == [stage.KEY for stage in reopening.STAGES]
        assert all(entry['attempts'] == 2 for entry in game.s['foundation']['learning_evidence'])

print('PASS: Neverwinter rebuilding claims, actual scope, evidence, retained older quest and both saved outcomes.')
