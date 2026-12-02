"""Quest routing finds the correct journal chapter without altering a save."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.quests import crate_inquiry as crate
from taalreiziger.engine import journey_planner
from taalreiziger import terminal


def command(game, action, contains=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    result = out.getvalue()
    assert contains in result, (action, result)
    return result


def walk(game, room):
    plan = journey_planner.find_route(game.s['room'], room, terminal.ROOMS,
                                      terminal.LEGACY_AREAS, lambda _a, _b: False)
    for step in plan:
        assert step.walking
        command(game, step.command)
    assert game.s['room'] == room


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_gate'
    terminal.persist('route', save)
    game = terminal.Game('route')
    before = deepcopy(game.s)
    command(game, 'quest route', 'Volg een opdracht')
    command(game, 'quest reeks onvindbaar', 'Geen reeks')
    query = command(game, 'quest reeks leilon', crate.TITLE)
    assert 'Het verdwenen routeboek' in query and 'Samen aan de werkbank' not in query
    assert game.s == before
    command(game, 'quest route waterdeep', 'Meerdere reeksen')
    command(game, 'quest route onvindbaar', 'Geen reeks')
    output = command(game, 'quest route de kist die verder reisde', crate.STAGES[0].TITLE)
    assert 'Te voet' in output and game.s == before

    walk(game, crate.DESK)
    command(game, 'quest neem', crate.STAGES[0].TITLE)
    command(game, 'quest route', 'al bij de opdrachtgever')
    for key in crate.STAGES[0].required:
        piece = crate.SOURCES[key]
        walk(game, piece.room)
        command(game, piece.command, piece.text)
    walk(game, crate.DESK)
    command(game, 'quest antwoord l42', 'Leilon krijgt')
    command(game, 'quest inleveren', 'Volgende hoofdstuk')
    game = terminal.Game('route')
    before = deepcopy(game.s)
    route = command(game, 'quest route', crate.STAGES[1].TITLE)
    assert '0 koperstukken' in route and 'ga hoge weg naar leilon' in route
    assert game.s == before
    walk(game, 'fd_wd_stop')
    command(game, 'reis leilon gewone verken', 'Betaald')
    command(game, 'quest route', 'Typ verder')
    command(game, 'verder', 'naar Leilon')
    walk(game, crate.LEILON)
    command(game, 'quest route', 'al bij de opdrachtgever')

print('PASS: filtered chains, next chapter after reload, foot route, transit and read-only help')
