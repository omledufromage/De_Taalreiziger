"""Reusable sentence work checks only the requested fragment and stays off saves."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.language import language_practice
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def act(game, command, *replies):
    with redirect_stdout(StringIO()) as output, patch('builtins.input', side_effect=replies):
        assert game.run(command)
    return output.getvalue()


mistakes = {
    'doos': 'dat', 'pakket': 'deze', 'afgeven': 'het', 'ophalen': 'hem', 'doorgeven': 'moest af geven',
    'ons': 'onze', 'onze': 'ons', 'uw': 'u', 'afspraak': 'dat', 'bericht': 'die',
    'aanmelden': 'je', 'elkaar': 'zich', 'niemand': 'iemand', 'erop': 'er op',
    'nemen': 'neemde', 'zeggen': 'zegt', 'worden': 'wordde',
    'vergeten': 'gevergeten', 'laten': 'laat',
}
assert mistakes.keys() == language_practice.EXERCISES.keys()

with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder)/'saves', BACKUPS=Path(folder)/'saves/backups',
):
    terminal.persist('taal', terminal.fresh())
    game = terminal.Game('taal')
    original = deepcopy(game.s)
    file = terminal.SAVES/'taal.json'
    original_bytes = file.read_bytes()

    menu = act(game, 'oefen taal')
    assert menu.count('  oefen taal ') == 19
    assert 'Kies een oefening' in act(game, 'oefen taal onbekend')
    assert 'voorbeeld —' not in act(game, 'oefen taal doos', '').lower()
    quit_text = act(game, 'oefen taal doos', EOFError)
    assert 'Dit past' not in quit_text
    assert 'Voorbeeld — Dit pakket' in act(game, 'oefen taal pakket', 'voorbeeld')
    for key, exercise in language_practice.EXERCISES.items():
        assert exercise.quest in quest_system.LOCAL_QUESTS
        for answer in exercise.answers:
            feedback = act(game, f'oefen taal {key}', mistakes[key], '?', answer)
            assert feedback.count('Dit past in de zin.') == 1, (key, feedback)
            assert feedback.count('Die invulling staat niet bij') == 1, (key, feedback)
            assert feedback.count(exercise.hint) == 2, (key, feedback)
            assert exercise.sentence.format('…') in feedback, (key, feedback)
    assert 'ons lokaal, onze zaal' in act(game, 'handboek voornaamwoorden')
    assert 'nam' in act(game, 'woordenboek nemen')
    assert 'nemen' in act(game, 'vertaal nam')
    assert 'zei / zegde' in act(game, 'woordenboek zegde')
    assert 'willen' in act(game, 'vertaal wou')
    assert 'afgegeven' in act(game, 'woordenboek geef af')
    assert game.s == original and file.read_bytes() == original_bytes

    threshold = quest_system.LOCAL_QUESTS['northern_everyday:threshold']
    game.s['room'] = threshold.START
    assert 'Opdracht aanvaard' in act(game, 'quest neem ' + threshold.TITLE)
    assert 'oefen taal opdracht' in act(game, 'quest lees')
    context = act(game, 'oefen taal opdracht')
    assert context.count('  oefen taal ') == 5 and 'oefen taal nemen' not in context
    assert 'counter for handing over deliveries' in act(game, 'vertaal uitwisselingsloket')
    assert 'onze' not in context

print('PASS: 19 production exercises, model/cancel/hints, valid alternatives, wrong forms, dictionary variants, quest context and save privacy.')
