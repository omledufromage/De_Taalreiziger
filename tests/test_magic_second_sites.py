"""Play the additional ring, cloak and amulet encounters."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.quests import harbor_second_charge
from taalreiziger.engine import magic_items as magic
from taalreiziger.quests import riverward_water
from taalreiziger import terminal


def run(game, cmd, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(cmd)
    message = out.getvalue()
    for fragment in fragments:
        assert fragment in message, (cmd, fragment, message)
    return message


def start(slot, room, foundation):
    save = terminal.fresh()
    save['room'] = room
    save['foundation'].update(foundation)
    terminal.persist(slot, save)
    return terminal.Game(slot)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    game = start('ring', magic.ITEMS['mantel'].room, {'dock_permit:sequence': {'complete': True},
                                                   'narrative_cases': {'verdwijning': {'complete': True}}})
    run(game, 'draag ring')
    run(game, magic.GUILD_QUESTION, 'Neem eerst')
    run(game, 'quest neem dock_permit:lobby')
    run(game, magic.GUILD_QUESTION, magic.GUILD_LIE, magic.CHIME)
    assert not game.s['foundation']['dock_permit:lobby'].get('sources')
    run(game, 'quest antwoord voorwaardelijk overleg', 'Lees eerst beide bronnen')

    game = start('cloak', harbor_second_charge.STAGES[1].START,
                 {'delivery_correction': {'complete': True}, 'harbor_charge:authority': {'complete': True}})
    stage = harbor_second_charge.STAGES[1]
    run(game, 'quest neem ' + stage.KEY)
    game.s['room'] = 'fd_bg_r09'
    expected = magic.CLOAK_SITES['fd_bg_r09'][2]
    run(game, 'gebruik mantel', magic.HARBOR_CLOAK.text, expected, 'Bron genoteerd')
    assert not any('invisib' in field for field in game.s['foundation'])
    assert game.s['room'] == 'fd_bg_r09'
    game = terminal.Game('cloak')
    # The existing direct conversation remains possible immediately.
    run(game, 'praat liv over de losbeurt', stage.sources[1].text)
    game.s['room'] = stage.START
    run(game, 'quest antwoord vrijwillig achteraan', 'Lees eerst beide bronnen')
    run(game, stage.sources[0].command, stage.sources[0].text)
    run(game, 'quest antwoord vrijwillig achteraan', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '26 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['mantel']

    game = start('amulet', riverward_water.WORK_TERRACE,
                 {'riverwater:address': {'complete': True}, 'narrative_cases': {'karavaan': {'complete': True}}})
    stage = riverward_water.STAGES[1]
    run(game, 'quest neem ' + stage.KEY)
    run(game, stage.sources[0].command)
    game.s['room'] = riverward_water.GARDEN
    game.s['worldClock']['minute'] = 15 * 60 + 59
    run(game, 'gebruik amulet', 'blijft koud', '16.00 en 20.00')
    game.s['worldClock']['minute'] = 16 * 60
    run(game, 'gebruik amulet', 'wordt warm', 'ten zuiden')
    run(game, 'zuid')
    run(game, 'praat saar over de vragen van de buren', magic.GARDEN_SCENE.text, 'Bron genoteerd')
    game = terminal.Game('amulet')
    game.s['room'] = riverward_water.WORK_TERRACE
    run(game, 'quest antwoord namiddag ouders', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '21 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['amulet']

print('PASS: additional manual dialogue and two real alternate sources with no lingering cloak effects')
