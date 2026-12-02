"""Guild-board commissions pay once and require the advertised rank and qualification."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import careers
from taalreiziger.engine.professions import GUILD_BOARD
from taalreiziger import terminal
from taalreiziger.engine.world_clock import clock_minutes


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for role, (first, advanced) in GUILD_BOARD.items():
        save = terminal.fresh()
        save['room'] = 'fd_wd_guild'
        f = save['foundation']
        f['profession'] = role
        f['career']['started'] = True
        f['profession_xp'][role] = 3
        terminal.persist(role, save)
        game = terminal.Game(role)
        assert first['title'] not in act(game, 'werk kies')
        f = game.s['foundation']
        f['career']['qualified'].append(role)
        f['profession_xp'][role] = 2
        act(game, 'werk kies', 'vanaf 3 punten')
        f['profession_xp'][role] = 3
        assert advanced['title'] not in act(game, 'werk kies', first['title'])
        act(game, 'werk kies ' + first['id'], '25 koperstukken', first['title'])
        game = terminal.Game(role)
        act(game, 'werk', first['text'])
        f = game.s['foundation']
        before = purse.purse_value(f)
        time = clock_minutes(game.s['worldClock'])
        act(game, 'werk antwoord onzin', first['hint'])
        assert purse.purse_value(f) == before and clock_minutes(game.s['worldClock']) == time
        act(game, 'werk antwoord ' + first['answers'][0], '25 koperstukken')
        assert purse.purse_value(f) == before + 25
        assert f['profession_xp'][role] == 4
        assert clock_minutes(game.s['worldClock']) - time == careers.SHIFT_HOURS * 60
        act(game, 'werk antwoord ' + first['answers'][-1], 'Lees eerst')
        assert first['title'] not in act(game, 'werk kies ' + first['id'])
        f['profession_xp'][role] = 7
        assert advanced['title'] not in act(game, 'werk kies')
        f['profession_xp'][role] = 8
        act(game, 'werk kies ' + advanced['id'], advanced['title'], '30 koperstukken')
        act(game, 'werk antwoord ' + advanced['answers'][-1], '30 koperstukken')
        game = terminal.Game(role)
        f = game.s['foundation']
        assert purse.purse_value(f) == before + 55 and f['profession_xp'][role] == 9
        assert {first['id'],advanced['id']} <= set(f['career']['paid_jobs'])
        assert advanced['title'] not in act(game, 'werk kies ' + advanced['id'])
        assert purse.purse_value(f) == before + 55
        assert [item['task'] for item in f['learning_evidence']] == [
            'job:' + first['id'], 'job:' + advanced['id']
        ]

print('PASS: six qualified one-off jobs, both rank thresholds, rereading, evidence, old repeat limits and distinct pay')
