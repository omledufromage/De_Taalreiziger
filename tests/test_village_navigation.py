"""Exercise the sign, directional preview, doors, and key quest in the terminal."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.engine import capacity, doors
from taalreiziger.engine.careers import BONUS_XP


class TTY(io.StringIO):
    def isatty(self):
        return True


with TemporaryDirectory() as tmp:
    saves = Path(tmp) / 'saves'
    with patch.multiple(terminal, SAVES=saves, BACKUPS=saves / 'backups'):
        state = terminal.fresh()
        terminal.persist('village', state)
        game = terminal.Game('village')

        def command(raw, *, colored=False):
            out = TTY() if colored else io.StringIO()
            with patch.dict('os.environ', {}, clear=True), redirect_stdout(out):
                assert game.run(raw)
            return out.getvalue()

        start = command('kijk')
        sections = (
            'Bij de fontein praten buren met elkaar.',
            'Hier staat een wegwijzer. (Typ onderzoek wegwijzer.)',
            '[Uitgangen: noord · zuid · oost]',
            'Er ligt een notitieboekje op de grond. (Typ neem notitieboekje.)',
            'MEVROUW PEETERS:',
        )
        positions = [start.index(section) for section in sections]
        assert positions == sorted(positions)
        assert 'PLATTEGROND OP DE WEGWIJZER' not in start
        assert start.count('onderzoek wegwijzer') == 1
        assert start.count('neem notitieboekje') == 1
        assert 'Interactietips uit.' in command('newbie off')
        plain = command('kijk')
        assert ' (Typ ' not in plain
        assert all(section in plain for section in (
            'Hier staat een wegwijzer.', 'Er ligt een notitieboekje op de grond.', 'MEVROUW PEETERS:',
        ))
        assert 'PLATTEGROND OP DE WEGWIJZER' in command('onderzoek wegwijzer')
        assert 'Interactietips aan.' in command('newbie on')
        assert ' (Typ neem notitieboekje.)' in command('kijk')
        command('neem notitieboekje')
        assert 'Er ligt een notitieboekje op de grond. (Typ neem notitieboekje.)' not in command('kijk')
        sign = command('onderzoek de wegwijzer')
        heading, diagram = sign.split('\n', 1)
        assert heading == 'PLATTEGROND OP DE WEGWIJZER'
        assert diagram == command('kaart')
        assert 'Noord ↑' in diagram and 'Uitgangen:' not in diagram
        lines = diagram.splitlines()
        square = next(i for i, line in enumerate(lines) if 'Het dorpsplein [hier]' in line)
        assert 'De Boomgaard' in lines[square - 2] and lines[square - 1].strip() == '|'
        assert 'Het dorpsplein [hier] ------------- De stadspoort' in lines[square]
        assert lines[square + 1].count('|') == 2
        for offset, destination in enumerate(
            ('De winkelruit', 'De boekenstand', 'Het rustige hoekje', 'Het buurthuis'), start=1
        ):
            assert destination in lines[square + 2 * offset]
        for offset, destination in enumerate(
            ('Het Kennisplein', 'Het Huis van de Taal', 'De Belgische oefenstudio'), start=1
        ):
            assert destination in lines[square + 2 * offset]
        command('oost')
        assert game.s['room'] == 'fd_wd_gate'
        for _ in range(3):
            command('zuid')
        assert game.s['room'] == 'fd_wd_modern_studio'
        map_text = command('kaart', colored=True)
        assert '\x1b[38;5;213mga leerwereld 2\x1b[0m' in map_text
        assert ('\x1b[38;5;213mbenoemde uitgangen\x1b[0m (Typ \x1b[3mkaart\x1b[0m.)'
                in command('kijk', colored=True))
        assert '\x1b[' not in command('kaart')
        with patch.dict('os.environ', {'NO_COLOR': ''}), redirect_stdout(TTY()) as plain:
            game.run('kaart')
        assert '\x1b[' not in plain.getvalue()
        for _ in range(3):
            command('noord')
        command('west')
        command('zuid')
        saved = (saves / 'village.json').read_bytes()
        peek = command('kijk naar het noorden')
        assert 'Je kijkt naar het noorden en ziet:\n\nHet dorpsplein:\n- Mevrouw Peeters' in peek
        assert game.s['room'] == 'r0_0_4' and (saves / 'village.json').read_bytes() == saved
        assert 'Typ kijk noord' in command('kijk north')
        for _ in range(3):
            command('zuid')
        assert game.s['room'] == 'r0_1_0'
        assert ' (Typ open binnendeur.)' in command('kijk')
        assert 'Samira' not in command('kijk oost')
        assert 'binnendeur is dicht' in command('oost') and game.s['room'] == 'r0_1_0'
        command('open deur')
        assert 'binnendeur' in game.s['foundation']['opened_doors']
        assert '- Samira' in command('kijk oost')
        command('oost')
        assert game.s['room'] == 'r0_1_1'

        for direction in ('oost', 'oost'):
            command(direction)
        assert game.s['room'] == 'r0_1_3'
        assert 'is op slot' in command('ontgrendel zijdeur')
        assert 'is op slot' in command('noord')
        for direction in ('west', 'west'):
            command(direction)
        assert game.s['room'] == 'r0_1_1'
        assert 'Opdracht aanvaard' in command('quest neem De sleutel van het buurthuis')
        assert 'Lees eerst beide bronnen' in command('quest antwoord blauw materiaal naar de werktafel')
        assert 'Te voet: west' in command('quest route bron 1')
        command('west')
        assert 'Wie materiaal naar de werktafel brengt' in command('onderzoek het openingsbord')
        command('oost')
        assert 'De blauwe sleutel past op de zijdeur' in command('onderzoek het uitgiftebriefje')
        assert 'Lees op het openingsbord' in command('quest antwoord groen materiaal naar de werktafel')
        assert not doors.has_key(game.s)
        assert 'Gebruik quest inleveren' in command('quest antwoord blauw omdat ik materiaal naar de werktafel breng')
        assert not doors.has_key(game.s)
        goods = game.s['foundation']['goods']
        goods['fakkel'] = capacity.LIMIT - capacity.used(game.s)
        assert capacity.used(game.s) == capacity.LIMIT
        assert 'geeft je de blauwe sleutel' in command('quest inleveren')
        assert capacity.used(game.s) == capacity.LIMIT + 1
        assert doors.KEY_NAME in command('inventaris')
        coins = purse.purse_value(game.s['foundation'])
        command('quest inleveren')
        assert purse.purse_value(game.s['foundation']) == coins
        for direction in ('oost', 'oost'):
            command(direction)
        assert 'Typ ontgrendel zijdeur' in command('open zijdeur')
        unlocked = command('ontgrendel zijdeur')
        assert 'zijdeur' in game.s['foundation']['unlocked_doors'] and 'zijdeur' not in game.s['foundation'].get('opened_doors', ())
        assert 'De deur is nog dicht' in unlocked and 'Typ open zijdeur' in unlocked
        game = terminal.Game('village')
        assert 'Typ open zijdeur' in command('noord')
        assert game.s['room'] == 'r0_1_3'
        assert 'Je kunt niet naar binnen kijken' in command('kijk noord')
        saved = (saves / 'village.json').read_bytes()
        assert 'Typ open zijdeur' in command('ontgrendel zijdeur')
        assert (saves / 'village.json').read_bytes() == saved
        command('open zijdeur')
        assert 'zijdeur' in game.s['foundation']['opened_doors']
        game = terminal.Game('village')
        command('noord')
        assert game.s['room'] == 'r0_0_15'
        command('zuid')
        assert game.s['room'] == 'r0_1_3'
        assert set(game.s['foundation']['opened_doors']) == {'binnendeur', 'zijdeur'}
        assert game.s['foundation']['unlocked_doors'] == ['zijdeur']

        profession_xp = game.s['foundation']['profession_xp']
        profession_xp['koerier'] = BONUS_XP - 1
        assert 'Interactietips aan.' in command('newbie')
        profession_xp['koerier'] += 1
        out = io.StringIO()
        with redirect_stdout(out):
            game.save()
        assert 'permanent uit' in out.getvalue()
        game = terminal.Game('village')
        assert game.s['newbie_retired'] and not game.wild['tips']
        assert 'Interactietips blijven uit.' in command('newbie on')
        assert 'Interactietips blijven uit.' in command('tips aan')
        assert ' (Typ ' not in command('kijk')

        old_state = terminal.fresh()
        old_state['room'] = 'r0_1_3'
        old_state['foundation']['opened_doors'] = ['zijdeur']
        terminal.persist('legacy-open', old_state)
        game = terminal.Game('legacy-open')
        command('noord')
        assert game.s['room'] == 'r0_0_15'

print('PASS: walkable village map, live NPC preview, named exit color, door and quest key persistence')
