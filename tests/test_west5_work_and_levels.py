"""Exercise language labels and both branches of each new Waterdeep job."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import courier_round as courier
from taalreiziger.quests import museum_counts as research
from taalreiziger import terminal


def command(game, *lines):
    result = StringIO()
    with redirect_stdout(result):
        for line in lines:
            assert game.run(line)
    return result.getvalue()


def fixture(slot, room):
    state = terminal.fresh()
    state['room'] = room
    terminal.persist(slot, state)
    return terminal.Game(slot)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for item, method in (('brief', 'persoonlijk'), ('folders', 'bak')):
        game = fixture(item, courier.START)
        assert courier.TITLE + ' [A2]' in command(game, 'quest aanbod')
        assert 'quest neem ' + courier.TITLE in command(game, 'praat bas')
        assert 'bemiddelaar' in command(game, 'specialisatie bemiddelaar')
        assert 'naast elkaar' in command(game, 'quest neem')
        assert courier.TITLE + ' [A2]' in terminal.prompt_text(game.s, game.room)
        assert 'Bezorg de zending eerst' in command(game, 'quest inleveren')
        assert 'geeft je de zending' in command(game, f'quest kies {item}')
        game = terminal.Game(item)
        assert game.s['profile']['specialisation'] == 'bemiddelaar'
        assert 'zending onderweg' in command(game, 'quest lijst')
        command(game, 'z', 'z', *['o'] * 5)
        assert game.s['room'] == courier.DESK
        assert 'bespreek' in command(game, 'quest bezorg ' + method)
        assert 'Gesloten post' in command(game, 'praat lotte over bezorging')
        wrong = 'bak' if method == 'persoonlijk' else 'persoonlijk'
        assert 'Lees het etiket' in command(game, 'quest bezorg ' + wrong)
        assert courier.RESULTS[item] in command(game, 'quest bezorg ' + method)
        assert courier.RESULTS[item] in command(game, 'praat lotte over bezorgen')
        command(game, *['w'] * 5, 'n', 'n')
        assert '1 beroepservaring als koerier' in command(game, 'quest inleveren')
        game = terminal.Game(item)
        assert 'al geregistreerd' in command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == 300 + courier.REWARD
        assert game.s['foundation']['profession_xp'] == {'koerier': 1}
        assert len(game.s['foundation']['learning_evidence']) == 1

    for caption, answer in (('bezoeken', 'twintig'), ('personen', 'onbekend')):
        game = fixture(caption, research.START)
        assert 'onderzoeker' in command(game, 'specialisatie geleerde')
        assert research.TITLE + ' [B1]' in command(game, 'quest aanbod')
        assert 'kladblaadje' in command(game, 'quest neem')
        assert game.s['foundation']['profession'] == 'koerier'
        assert '80 bezoeken' in command(game, 'onderzoek de grafiek')
        assert 'Lees eerst' in command(game, f'quest duid {caption} {answer}')
        command(game, 'w', 'n', 'w', 'z')
        assert game.s['room'] == research.GALLERY
        assert 'tellen opnieuw mee' in command(game, 'praat ivo over telling')
        command(game, 'n', 'o', 'z', 'o')
        assert 'verschillende personen' in command(game, 'quest duid personen 20')
        assert 'Voorstel' in command(game, f'quest duid {caption} {answer}')
        game = terminal.Game(caption)
        assert 'hangt het bijschrift op' in command(game, 'quest inleveren')
        assert research.CHOICES[caption][1] in command(game, 'bekijk grafiek')
        game = terminal.Game(caption)
        command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == 300 + research.REWARD
        assert game.s['foundation']['profession_xp'] == {'geleerde': 1}

    for room, target in (
        ('fd_bg_r13', 'Een bestelling voor de kade [A2–B1]'),
        ('fd_wd_language_hall', 'Een pakje afhalen [A2–B1]'),
        ('fd_wd_school_notice', 'Een afwezigheid correct melden [B1]'),
    ):
        game = fixture('labels', room)
        assert target not in command(game, 'quest lijst')
        assert target in command(game, 'quest aanbod')
        assert target in command(game, 'quest neem ' + target.rsplit(' [', 1)[0])
        assert target in command(game, 'quest lees')

print('PASS: authored CEFR labels, persistent specialization, both courier and research paths, retry and single XP payment')
