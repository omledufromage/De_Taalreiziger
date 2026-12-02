"""Compare both timed paths and exercise the recipient-specific notices."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner, lighting
from taalreiziger.quests import rauvin_access as quest
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes


def run(game, action, expected=''):
    while action.split()[0] in {'bekijk', 'onderzoek'} and not lighting.visibility(game.s, game.room):
        run(game, 'wacht 1')
    with redirect_stdout(StringIO()) as output:
        assert game.run(action), action
    result = output.getvalue()
    assert expected in result, (action, result)
    return result


def walk(game, destination):
    path = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                      lambda _a, _b: False)
    before = clock_minutes(game.s['worldClock'])
    for step in path:
        assert step.walking and step.price == 0
        run(game, step.command)
    assert game.s['room'] == destination
    assert clock_minutes(game.s['worldClock']) - before == sum(step.minutes for step in path)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, reply, expected in (
        ('public', 'routebord beide paden', quest.PUBLIC_NOTICE),
        ('school', 'routebrief hellingpad gele pijl', quest.PRIVATE_NOTICE),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_ev_r00'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        choice, marker, notice = quest.STAGES
        run(game, 'quest route ' + quest.TITLE, choice.TITLE)
        walk(game, quest.LODGE)
        run(game, 'bekijk hedda', 'wollen muts')
        run(game, 'quest neem', choice.TITLE)
        run(game, 'quest lees', 'Hedda begeleidt een schoolgroep')
        run(game, 'praat hedda over de groep', 'geen trappen nemen')
        run(game, 'quest antwoord hellingpad 50', 'Lees eerst')
        run(game, 'o', 'De splitsing')
        run(game, 'onderzoek het padenbord', '35 minuten')
        run(game, 'w', 'De schuilplaats')
        run(game, 'quest antwoord trappenpad 35', choice.feedback)
        run(game, 'quest antwoord het hellingpad 50', choice.result)
        run(game, 'quest inleveren', choice.result)
        run(game, 'o', 'De splitsing')

        run(game, 'kaart', '[trap]')
        snapshot = deepcopy(game.s)
        run(game, 'reisplan silverymoon vermijd trappen', 'vermijdt gemarkeerde trappen')
        assert game.s == terminal.load(slot) == snapshot
        for origin, target in ((quest.FORK, quest.CHECK), (quest.CHECK, quest.FORK)):
            route = journey_planner.find_route(origin, target, terminal.ROOMS, terminal.LEGACY_AREAS,
                                               lambda _a, _b: False, avoid_stairs=True)
            assert sum(step.minutes for step in route) == quest.RAMP_MINUTES
            assert all(step.destination != 'walk_rauvin_access_steps' for step in route)
        before = clock_minutes(game.s['worldClock'])
        run(game, 'o', 'Het brede begin van het hellingpad')
        run(game, 'o', 'De doorgang langs de struiken')
        run(game, 'o', 'De bank voor de gele bocht')
        run(game, 'o', 'Het bochtenbord na de rustbank')
        run(game, 'n', 'De samenkomst')
        assert clock_minutes(game.s['worldClock']) - before == quest.RAMP_MINUTES
        before = clock_minutes(game.s['worldClock'])
        run(game, 'w', 'De stenen trap')
        run(game, 'z', 'De splitsing')
        assert clock_minutes(game.s['worldClock']) - before == quest.SHORT_MINUTES
        before = clock_minutes(game.s['worldClock'])
        run(game, 'n', 'De stenen trap')
        run(game, 'o', 'De samenkomst')
        assert clock_minutes(game.s['worldClock']) - before == quest.SHORT_MINUTES

        run(game, 'quest neem', marker.TITLE)
        run(game, 'onderzoek de onderhoudsregel', 'herkenningspunt')
        run(game, 'quest antwoord na bank geel', 'Lees eerst')
        run(game, 'z', 'Het bochtenbord')
        run(game, 'onderzoek bochtenbord', 'grijze pijl gaat naar het dienstpad')
        run(game, 'o', 'Het opslagrek')
        run(game, 'onderzoek opslagrek', 'loopt hier dood')
        run(game, 'w', 'Het bochtenbord')
        game = terminal.Game(slot)
        run(game, 'n', 'De samenkomst')
        run(game, 'quest antwoord na bank grijs', marker.feedback)
        run(game, 'quest antwoord na de bank geel', marker.result)
        run(game, 'quest inleveren', marker.result)
        run(game, 'ga noordoost', 'De hoge bocht')
        run(game, 'n', 'De wegwijzersbalie')
        run(game, 'quest neem', notice.TITLE)
        run(game, 'bekijk aaf', 'houten letter')
        run(game, 'praat aaf over de ontvangers', 'alleen de schoolgroep')
        run(game, 'n', 'De schrijftafel')
        run(game, 'onderzoek tekstwijzer', 'geadresseerde')
        run(game, 'z', 'De wegwijzersbalie')
        run(game, 'quest antwoord brief beide paden', notice.feedback)
        run(game, 'quest antwoord ' + reply, expected)
        before = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn routebericht'):
            run(game, 'quest schrijf', 'Zelfcheck')
        assert terminal.load(slot) == game.s == before
        run(game, 'quest inleveren', expected)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', expected)
        run(game, 'o', 'Het openbare routebord')
        if slot == 'public':
            run(game, 'onderzoek het routebord', expected)
            run(game, 'onderzoek routebrief', 'geen aparte routebrief')
        else:
            run(game, 'onderzoek het routebord', 'beide paden komen uit bij de samenkomst')
            run(game, 'onderzoek routebrief', expected)
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in quest.STAGES)
        assert len(game.s['foundation']['learning_evidence']) == 3
        walk(game, 'fd_sm_r00')
        assert not game.s['foundation']['journeys']
        print(f'PASS: {slot}, 35-minute stair path, 50-minute ramp, saved scope and free onward way')
