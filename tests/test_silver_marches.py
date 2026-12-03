"""Fresh characters use ordinary routes, make both privacy choices, and reload."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import joiners_passage
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches as marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


def walk(game, target):
    route = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route is not None
    for step in route:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == target


shelter, lead = marches.STAGES[:2]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for scope, saved_result, model in (
        ('lotte', marches.PORT_PERMISSION, 'Lotte, heb jij zelf'),
        ('havenwerkers', marches.PORT_PUBLIC, 'Heeft iemand hier'),
    ):
        terminal.persist(scope, terminal.fresh())
        game = terminal.Game(scope)
        act(game, 'ga leerportaal waterdeep')
        act(game, 'quest route wie komt er deze keer', shelter.TITLE)
        walk(game, shelter.START)
        act(game, 'bekijk tessel', 'halfling')
        assert 'natte jassen' not in act(game, 'kijk', 'Tessel zoekt een droge werkruimte')
        act(game, 'quest neem ' + shelter.KEY, shelter.TITLE)
        act(game, 'quest antwoord achterpad samen', 'Lees eerst beide bronnen')
        walk(game, marches.PATH)
        act(game, 'bekijk mara veld', 'Sundabar')
        act(game, lead.sources[0].command, 'als Mara je om hulp')
        act(game, shelter.sources[1].command, 'samen blijven')
        walk(game, marches.BENCH)
        act(game, 'quest aanbod', joiners_passage.STAGES[0].TITLE)
        act(game, 'ga door de bewonerspoort', 'op slot')
        act(game, shelter.sources[0].command, 'ligt hoger')
        walk(game, shelter.START)
        act(game, 'quest antwoord achterpad apart', shelter.feedback)
        act(game, 'quest antwoord via het hoge achterpad samen', shelter.result)
        assert 'natte jassen' not in act(game, 'kijk')
        act(game, 'quest inleveren', '12 koperstukken')
        assert 'natte jassen' in act(game, 'kijk')
        walk(game, marches.PATH)
        act(game, 'quest neem ' + lead.KEY, lead.TITLE)
        act(game, lead.sources[0].command, 'Jelle Veld bleef')
        walk(game, marches.DOCK)
        act(game, 'bekijk rein', 'dwerg')
        act(game, lead.sources[1].command, 'nooit gezien')
        walk(game, marches.PATH)
        act(game, f'quest antwoord {scope} gezien brief prive', lead.feedback)
        act(game, f'quest antwoord {scope} gehoord brief delen', lead.feedback)
        act(game, f'quest antwoord {scope} gehoord brief prive', saved_result)
        with patch('builtins.input', return_value='Mijn eigen conceptvraag'):
            act(game, 'quest schrijf', model, 'blijft buiten je opgeslagen spel')
        act(game, 'quest inleveren', '16 koperstukken')
        game = terminal.Game(scope)
        act(game, 'onderzoek de afspraak met mara', saved_result)
        act(game, 'kijk', 'bergt haar familiebrief op')
        act(game, 'quest inleveren', saved_result)
        assert purse.purse_value(game.s['foundation']) == 328
        assert len(game.s['foundation']['learning_evidence']) == 2
        assert 'Mijn eigen conceptvraag' not in str(game.s)
        assert not quest_system.done(game.s, joiners_passage.OPENING)

print('PASS: opening from fresh character, two consent branches, sources and recovery, saved shelter, no duplicate rewards, old gate')
