"""Check first exposure, retry, delayed variants and separate records."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.language import followup_practice as practice
from taalreiziger.quests import market_allocation
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, text):
    with redirect_stdout(StringIO()) as stream:
        assert game.run(command), command
    result = stream.getvalue()
    assert text in result, (command, result)
    return result


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = market_allocation.DOCK
    terminal.persist('practice', save)
    game = terminal.Game('practice')
    original = deepcopy(game.s)
    run(game, 'oefen vervolg', 'Rond eerst een passende opdracht af')
    run(game, 'oefen vervolg levering', 'nog niet beschikbaar')
    assert game.s == terminal.load('practice') == original
    run(game, 'quest neem', 'Wat mag naar de markt?')
    run(game, 'z', 'Het kantoor voor zeetransport')
    run(game, 'onderzoek ontvangstbon', 'Gelost: twaalf')
    run(game, 'n', 'Het ontvangstloket voor papier')
    run(game, 'o', 'De droogtafel')
    run(game, 'onderzoek controlekaart', 'vier vellen')
    run(game, 'w', 'Het ontvangstloket')
    run(game, 'quest antwoord 8 vrij 4 apart', 'Acht vellen zijn vrijgegeven')
    run(game, 'oefen vervolg', 'Rond eerst een passende opdracht af')
    run(game, 'quest inleveren', 'Je krijgt 12')
    menu = run(game, 'oefen vervolg', 'oefen vervolg levering')
    assert 'oefen vervolg bericht' not in menu
    original = deepcopy(game.s)
    for response in ('', '4'):
        with patch('builtins.input', return_value=response):
            run(game, 'oefen vervolg levering', 'twaalf stoelen')
        assert game.s == terminal.load('practice') == original
    with patch('builtins.input', side_effect=EOFError):
        run(game, 'oefen vervolg levering', 'twaalf stoelen')
    assert game.s == original
    with patch('builtins.input', return_value='1'):
        run(game, 'oefen vervolg levering', 'Drie gaan eerst naar de werkplaats')
    assert game.s['followup_practice']['levering']['0'] == {'attempts': 1}
    game = terminal.Game('practice')
    with patch('builtins.input', return_value='2'):
        run(game, 'oefen vervolg levering', 'Juist.')
    assert game.s['followup_practice']['levering']['0']['attempts'] == 2
    with patch('builtins.input', side_effect=AssertionError('second form offered early')):
        run(game, 'oefen vervolg levering', 'vanaf de volgende speldag')
    run(game, 'wacht 12', 'De tijd verstrijkt')
    run(game, 'wacht 12', 'De tijd verstrijkt')
    game = terminal.Game('practice')
    with patch('builtins.input', return_value='1'):
        second = run(game, 'oefen vervolg levering', 'vijftien hesjes')
        assert 'Juist.' in second
    evidence = deepcopy(game.s['followup_practice'])
    assert evidence['levering']['1']['attempts'] == 1
    assert evidence['levering']['1']['done_day'] > evidence['levering']['0']['done_day']
    run(game, 'oefen vervolg levering', 'beide situaties afgerond')
    assert game.s['foundation'] == original['foundation']
    assert game.s['correct'] == original['correct']
    assert game.s['attempted'] == original['attempted']
    assert terminal.load('practice')['followup_practice'] == evidence

    # Verify each authored prompt is linked to a real completed quest and
    # both context variants run through the same terminal command.
    for key, topic in practice.TOPICS.items():
        assert topic.quest in quest_system.LOCAL_QUESTS
        save = terminal.fresh()
        save['foundation'][topic.quest] = {'complete': True}
        terminal.persist(key, save)
        game = terminal.Game(key)
        for index, exercise in enumerate(topic.exercises, 1):
            assert len(set(exercise.choices)) == 3 and 1 <= exercise.correct <= 3
            with patch('builtins.input', return_value=str(exercise.correct)):
                run(game, f'oefen vervolg {key}', f'situatie {index}')
            run(game, 'wacht 12', 'De tijd verstrijkt')
            run(game, 'wacht 12', 'De tijd verstrijkt')
        assert not game.s['foundation']['learning_evidence']

print(f'PASS: {len(practice.TOPICS)} completed-quest links, two situations each, cancellation, retry, delay and separate evidence')
