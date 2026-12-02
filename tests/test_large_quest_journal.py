"""A character can continue a tracked quest with more than 100 journal entries."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.quests import northern_everyday
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def command(game, text, fragment=None):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(text)
    if fragment:
        assert fragment in output.getvalue(), (text, output.getvalue())


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups',
):
    water = northern_everyday.STAGES[0]
    earlier = [key for key in quest_system.LOCAL_QUESTS if key != water.KEY][:110]
    assert len(earlier) > 100

    save = terminal.fresh()
    save['room'] = water.START
    save['acceptedQuests'] = earlier
    terminal.persist('long-journal', save)
    game = terminal.Game('long-journal')
    assert game.s['acceptedQuests'] == earlier
    command(game, 'quest neem ' + water.TITLE, 'Opdracht aanvaard: ' + water.TITLE)
    command(game, water.sources[0].command, water.sources[0].text)
    game = terminal.Game('long-journal')
    assert game.s['acceptedQuests'] == [*earlier, water.KEY]
    assert game.s['trackedQuest'] == water.KEY
    assert water.state(game.s)['sources'] == [water.sources[0].command]
    command(game, 'quest lijst 14', '111. ' + water.TITLE)
    command(game, 'quest stand 111', water.sources[0].text)
    command(game, 'quest route stand 111', water.sources[1].command)
    command(game, 'quest volg 111', 'Je volgt: ' + water.TITLE)
    command(game, 'west')
    assert game.s['room'] == water.sources[1].room
    command(game, water.sources[1].command, water.sources[1].text)
    command(game, 'oost')
    command(game, 'quest antwoord twee bij de oven', water.result)
    command(game, 'quest inleveren', '7 koperstukken')

    game = terminal.Game('long-journal')
    assert quest_system.done(game.s, water.KEY)
    assert game.s['acceptedQuests'] == [*earlier, water.KEY]
    assert game.s['trackedQuest'] == water.KEY
    state = game.s
    state['acceptedQuests'] += [water.KEY, 'unregistered:quest', {}, None]
    terminal.persist('filtered-journal', state)
    game = terminal.Game('filtered-journal')
    assert game.s['acceptedQuests'] == [*earlier, water.KEY]
    assert game.s['trackedQuest'] == water.KEY

print('PASS: a quest accepted after 110 existing entries stays tracked, can finish after reload, and keeps valid history.')
