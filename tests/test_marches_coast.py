"""Both real witness paths and a private, repeatable follow-up."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_coast as coast
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches as marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command)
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
        assert step.walking, step.command
        act(game, step.command)
    assert game.s['room'] == target


witness, trace = marches.STAGES[2:4]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for scope, result, money in (('lotte', marches.PORT_PERMISSION, 300), ('havenwerker', marches.PORT_PUBLIC, 0)):
        save = terminal.fresh()
        save['room'] = marches.PATH
        save['acceptedQuests'] = [marches.SHELTER, marches.LEAD]
        save['foundation'][marches.SHELTER] = {'complete': True}
        save['foundation'][marches.LEAD] = {'complete': True, 'result': result}
        save['foundation']['purse'] = purse.from_legacy(money)
        terminal.persist(scope, save)
        game = terminal.Game(scope)
        if money:
            walk(game, marches.DOCK)
            act(game, 'reis waterdeep boot', 'Betaald: 38')
        else:
            walk(game, coast.QUAY)
        hidden = act(game, coast.PUBLIC_QUESTION, 'vertrouwelijke vraag')
        assert 'Jelle' not in hidden and 'Mara' not in hidden
        walk(game, witness.START)
        act(game, 'quest neem ' + witness.KEY, witness.TITLE)
        act(game, f'quest antwoord {scope} luskan zelf gezien', 'Lees eerst beide bronnen')
        if scope == 'havenwerker':
            walk(game, coast.QUAY)
            act(game, 'kijk', coast.PUBLIC_QUESTION)
            act(game, coast.PUBLIC_QUESTION, 'Ik sprak met Jelle Veld')
            game = terminal.Game(scope)
            walk(game, witness.START)
            act(game, coast.LOTTE.command, 'het verhaal van de havenwerker genoteerd')
        else:
            act(game, coast.LOTTE.command, 'Ik zag hem van boord gaan')
            walk(game, coast.QUAY)
            assert 'Jelle' not in act(game, coast.PUBLIC_QUESTION, 'vertrouwelijke vraag')
        walk(game, coast.HARBOR_OFFICE)
        act(game, coast.NELE.command, 'nooit ontmoet')
        walk(game, witness.START)
        wrong = 'lotte' if scope == 'havenwerker' else 'havenwerker'
        act(game, f'quest antwoord {wrong} luskan zelf gezien', witness.feedback)
        act(game, f'quest antwoord {scope} waterdeep zelf gezien', witness.feedback)
        act(game, f'quest antwoord {scope} luskan zelf gezien', witness.result)
        act(game, 'quest inleveren', '22 koperstukken')
        if money:
            walk(game, coast.QUAY)
            act(game, 'reis neverwinter boot', 'Betaald: 38')
            act(game, 'reis luskan boot', 'Betaald: 44')
        else:
            walk(game, coast.LUSKAN)
        act(game, 'quest neem ' + trace.KEY, trace.TITLE)
        act(game, coast.MARIT.command, 'wagen naar Mirabar')
        walk(game, coast.LUSKAN_QUAY)
        act(game, coast.JELLE.command, 'Jelle Dijk')
        walk(game, coast.LUSKAN)
        act(game, 'quest antwoord mirabar marit gebleven', trace.feedback)
        act(game, 'quest antwoord mirabar marit onderweg', trace.result)
        act(game, 'quest inleveren', '24 koperstukken')
        game = terminal.Game(scope)
        act(game, 'onderzoek het spoor naar mirabar', trace.result)
        act(game, 'kijk', 'Laat iets weten als je hen vindt')
        if money:
            act(game, 'reis neverwinter boot', 'Betaald: 44')
            assert purse.purse_value(game.s['foundation']) == 300 + 46 - 164
        else:
            walk(game, marches.PATH)
            assert purse.purse_value(game.s['foundation']) == 46
        assert len(game.s['foundation']['learning_evidence']) == 2
        wanted = ['havenwerker'] if scope == 'havenwerker' else None
        assert game.s['foundation']['learning_evidence'][0].get('hulpmiddelen') == wanted

print('PASS: private and public witness paths, persistent lead, paid and free round trips')
