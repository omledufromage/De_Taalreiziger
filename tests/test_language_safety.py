"""S8: check article context and what the terminal actually credits."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger import terminal

de = '\033[4;32m'
het = '\033[4;36m'
reset = '\033[0m'
with patch.object(terminal.os, 'isatty', return_value=True), patch.object(terminal.os, 'getenv', return_value=None):
    descriptions = {
        'De oude pad zit op de steen.': (f'{de}pad{reset}', f'{het}pad{reset}'),
        'Het lange smalle pad is vrij.': (f'{het}pad{reset}', f'{de}pad{reset}'),
        'De paden zijn smal.': (f'{de}paden{reset}', f'{het}paden{reset}'),
        'Een grote bij vliegt rond.': (f'{de}bij{reset}', f'{het}bij{reset}'),
        'Het vertrek is om drie uur.': (f'{het}vertrek{reset}', f'{de}vertrek{reset}'),
        'De bergen liggen ver weg.': (f'{de}bergen{reset}', f'{het}bergen{reset}'),
        'Het eten staat klaar.': (f'{het}eten{reset}', f'{de}eten{reset}'),
        'Je vragen staan op het bord.': (f'{de}vragen{reset}', f'{het}vragen{reset}'),
    }
    for phrase, (required, forbidden) in descriptions.items():
        actual = terminal.mark_nouns(phrase)
        assert required in actual and forbidden not in actual, actual
        assert terminal.mark_nouns(phrase, enabled=False) == phrase
    for phrase, word in (
        ('Een oude pad ligt hier.', 'pad'),
        ('Wij lopen bij de bomen.', 'bij'),
        ('Ze las het. Weer hoorde ze iets.', 'weer'),
        ('Het! Weer is het gebeurd.', 'Weer'),
        ('Vertrek om drie uur.', 'Vertrek'),
        ('Overleg met de griffier.', 'Overleg'),
        ('Boek morgen een plaats.', 'Boek'),
        ('Ik wil het eten.', 'eten'),
        ('Na afloop mag je eten.', 'eten'),
        ('Kunnen we deze spullen veilig bergen?', 'bergen'),
        ('Ik wil het vragen.', 'vragen'),
        ('Mag ik je vragen mee te komen?', 'vragen'),
    ):
        actual = terminal.mark_nouns(phrase)
        assert all(color + word not in actual for color in (de, het)), actual


def quiz(room, index, responses):
    save = terminal.fresh()
    save['room'] = room
    save['quizIndex'] = index
    terminal.persist('language', save)
    game = terminal.Game('language')
    display = StringIO()
    with redirect_stdout(display), patch('builtins.input', side_effect=responses) as reader:
        assert game.run('oefen')
    return display.getvalue(), reader.call_args_list[0].args[0], terminal.Game('language').s


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    output, prompt, save = quiz('fd_ca_hall_receiving', 0, ['de ontvangstboek', 'het ontvangsboek', 'Het ontvangstboek!'])
    assert 'receiving log' in prompt
    assert 'controleer de of het' in output
    assert 'Controleer je spelling' in output
    assert output.count('Goed gedaan') == save['correct'] == save['attempted'] == 1

    output, prompt, save = quiz('r13_0_0', 2, ['de douche', 'de douche', 'de douche'])
    assert 'a brief rain shower' in prompt
    assert 'Goed gedaan' not in output and 'Mogelijk antwoord: de bui' in output
    assert save['correct'] == 0 and save['attempted'] == 1

    output, prompt, save = quiz('r2_3_0', 0, ['de bui', 'de douche.'])
    assert 'a shower for washing' in prompt
    assert 'Niet juist' in output and save['correct'] == 1

    output, prompt, save = quiz('r4_0_0', 9, ['de koude', 'de verkoudheid.'])
    assert 'an illness' in prompt
    assert 'Niet juist' in output and save['correct'] == 1

    output, prompt, save = quiz('r22_2_0', 6, ['De uitleg.'])
    assert 'explanation' in prompt and save['correct'] == 1

    state = terminal.fresh()
    state['room'] = 'fd_case_wd_inn'
    terminal.persist('empty', state)
    game = terminal.Game('empty')
    with redirect_stdout(StringIO()), patch('builtins.input', return_value='stop') as reader:
        assert game.run('oefen')
    if reader.called:
        assert reader.call_args_list[0].args[0].startswith('Vervoeg')

    wrong_senses = (
        ('r17_2_0', 1, 'de conducteur', 'orchestra'),
        ('r19_0_0', 0, 'het beleid', 'insurance contract'),
        ('r16_0_0', 6, 'het bericht', 'ending a contract'),
    )
    for room, index, wrong, cue in wrong_senses:
        output, prompt, save = quiz(room, index, [wrong] * 3)
        assert cue in prompt and save['correct'] == 0

    room = 'r17_2_0'
    words = terminal.ROOMS[room]['words']
    assert len(words) == 10
    prompts = {quiz(room, index, ['onbekend'] * 3)[1].split('"')[1]
               for index in range(13) if index % 4 != 3}
    assert prompts == {word['en'] for word in words}

print('PASS: S8 articles, plurals, punctuation, spelling retries, wrong meanings and an equivalent answer')
