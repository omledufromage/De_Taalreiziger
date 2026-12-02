"""The hold's limited choice must turn into exactly the agreed help."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_chain
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_adbar as adbar
from taalreiziger.story import marches_siege
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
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


offer, handoff = silver_marches.STAGES[9:11]
with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for offer_reply, contribution, opposite, result in (
        ('lamp woonhal', 'lamp', 'gids', adbar.DELIVERED_LAMP),
        ('gids openbare ingang', 'gids', 'lamp', adbar.DELIVERED_GUIDE),
    ):
        save = terminal.fresh()
        save['room'] = marches_siege.SUNDABAR
        save['foundation']['purse'] = purse.from_legacy(0)
        for old in silver_marches.STAGES[:9]:
            save['acceptedQuests'].append(old.KEY)
            save['foundation'][old.KEY] = {'complete': True, 'result': old.result}
        terminal.persist(contribution, save)
        game = terminal.Game(contribution)
        walk(game, offer.START)
        assert 'Dagna' in act(game, 'bekijk dagna', 'dwerg')
        act(game, 'quest neem ' + offer.KEY, offer.TITLE)
        act(game, offer.sources[0].command)
        walk(game, adbar.FENN)
        act(game, offer.sources[1].command, 'openbare')
        act(game, 'onderzoek de woorden van drorn', 'kleine afspraak')
        walk(game, offer.START)
        act(game, 'quest antwoord lamp mijn', offer.feedback)
        act(game, 'quest antwoord ' + offer_reply, 'Gebruik quest inleveren')
        act(game, 'quest inleveren', '24 koperstukken')
        walk(game, handoff.START)
        act(game, 'quest neem ' + handoff.KEY, handoff.TITLE)
        act(game, handoff.sources[0].command)
        walk(game, adbar.RECEPTION)
        act(game, handoff.sources[1].command, 'openbare ingang')
        walk(game, handoff.START)
        act(game, f'quest antwoord {opposite} wachtstrook', handoff.feedback)
        act(game, f'quest antwoord {contribution} mijnpoort', handoff.feedback)
        act(game, f'quest antwoord {contribution} wachtstrook', result)
        with patch('builtins.input', return_value='Eigen concept'):
            act(game, 'quest schrijf', 'Voorbeeld')
        act(game, 'quest inleveren', '28 koperstukken')
        game = terminal.Game(contribution)
        act(game, 'kijk', result)
        assert purse.purse_value(game.s['foundation']) == 52
        assert quest_system.blocked_entry(game.s, adbar_chain.DISPATCH, adbar_chain.INSPECTION)
        assert all(not quest_system.done(game.s, stage.KEY) for stage in adbar_chain.STAGES)
        walk(game, 'fd_fe_stop')
        assert purse.purse_value(game.s['foundation']) == 52

print('PASS: both actual Adbar contributions, scoped restrictions, persistent handoff and free Felbarr approach')
