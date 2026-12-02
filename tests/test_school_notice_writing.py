"""Verify the school notice writing flow and revised role-play models."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal


def command(game, *lines):
    with redirect_stdout(StringIO()) as output:
        for line in lines:
            assert game.run(line), line
        return output.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    initial = terminal.fresh()
    initial['room'] = 'fd_wd_school_desk'
    initial['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('parent', initial)
    game = terminal.Game('parent')

    source = command(game, 'oost', 'quest neem')
    assert 'deze fictieve school' in source and 'vóór 09.00 uur' in source
    assert 'Ga naar de schoolbalie' in command(game, 'quest schrijf')
    assert 'Beantwoord eerst' in command(game, 'west', 'quest voorbeeld')
    command(game, 'oost')
    assert '2. Het secretariaat' in command(game, 'quest keuzes')
    assert 'Nog niet juist' in command(game, 'quest antwoord 1')
    unknown = command(game, 'quest antwoord Ik moet het secretariaat niet verwittigen.')
    assert 'niet automatisch beoordelen' in unknown
    assert 'Nog niet juist' not in unknown and '2. Het secretariaat' in unknown
    assert game.s['foundation']['institution_tasks']['schoolbericht']['stage'] == 1
    assert 'Dat klopt' in command(game, 'quest antwoord U moet het secretariaat verwittigen.')
    assert 'Dat klopt' in command(game, 'quest antwoord de naam van het kind en zijn klas')
    assert 'schrijf' in command(game, 'quest antwoord Nee, ik moet eerst contact opnemen met de directie.')
    assert 'geen open vraag' in command(game, 'quest keuzes')
    assert 'Beste medewerker' not in command(game, 'quest lees')
    command(game, 'west')

    example = command(game, 'quest voorbeeld')
    assert 'Mila uit klas 2B is vandaag ziek' in example and 'Schrijfoefening [A2]' in example
    assert 'Zelfcheck' in example and 'bestemd voor het secretariaat' in example
    with patch('builtins.input', return_value='  '):
        assert 'Voorbeeld:' not in command(game, 'quest schrijf')
    state = game.s['foundation']['institution_tasks']['schoolbericht']
    assert 'writing_attempts' not in state

    with patch('builtins.input', return_value='Oefentekst met mijn eigen woorden.') as prompt:
        response = command(game, 'schrijf')
    prompt.assert_called_once()
    print('> schrijf')
    print(response.strip())
    assert response.index('Schrijf als ouder') < response.index('Voorbeeld:')
    assert 'bewaart of beoordeelt je tekst niet' in response
    saved = terminal.load('parent')
    assert 'Oefentekst' not in repr(saved)
    assert saved['foundation']['institution_tasks']['schoolbericht']['writing_attempts'] == 1
    assert saved['foundation']['learning_evidence'] == []
    assert purse.purse_value(saved['foundation']) == 0

    game = terminal.Game('parent')
    assert 'de melding is geregistreerd' in command(game, 'quest inleveren')
    assert 'geen tweede betaling' in command(game, 'quest inleveren')
    assert 'Zelfcheck' in command(game, 'quest voorbeeld')
    evidence, = game.s['foundation']['learning_evidence']
    assert evidence['attempts'] == 5 and purse.purse_value(game.s['foundation']) == 25
    assert game.s['foundation']['institution_tasks']['schoolbericht']['writing_attempts'] == 1

    role_plays = (
        ('1', ('dit is Elias', 'Vorige week', 'Als hij eerst even mag kijken', 'Hij ging al naar de kinderopvang')),
        ('5', ('een reservebroek', 'in het voorste vak', 'Nee, dat ben ik vergeten', 'zodra hij zijn reservekleren')),
        ('11', ('Ja, het gaat beter', 'gisteren koorts', 'Ik heb het nog niet gemeld', 'of ik zijn terugkeer vooraf')),
        ('4', ('nog niet', 'zelf op het potje', 'na de lunch ook', 'een opstapje'),),
        ('6', ('drinkbus en een appel', 'het zijvak', 'stukjes peer', 'een rustigere plek'),),
        ('7', ('soms doet hij een dutje', 'meestal een halfuur', 'rustig uitrusten', 'wordt hij stiller'),),
        ('8', ('Chinees en Portugees', 'begrijpt hij al korte vragen', 'papa Portugees', 'nieuwe spelletjes'),),
        ('9', ('graag met Amir', 'een toren gebouwd', 'om de beurt', 'eerst met één kind'),),
        ('14', ('ik heb het gelezen', 'hoe laat', 'onder welke rubriek', 'geen melding gekregen'),),
        ('17', ('Ja, hij blijft vandaag', 'kwart over vijf', 'donderdag in plaats van dinsdag', 'pas op vrijdag')),
    )
    for menu_index, models in role_plays:
        for level, model in zip(('A1', 'A2', 'B1', 'B2'), models, strict=True):
            with patch('builtins.input', side_effect=[menu_index, level, '']):
                output = command(game, 'school')
            assert 'Je bekijkt een voorbeeld' in output and model.casefold() in output.casefold(), output
            assert 'Zelfcheck' in output
    assert game.s['schoolProgress'] == {}

    terminal.persist('choices', initial)
    game = terminal.Game('choices')
    command(game, 'oost', 'quest neem')
    assert 'Dat klopt' in command(game, 'quest antwoord 2')
    assert 'Dat klopt' in command(game, 'quest antwoord 3')
    assert 'schrijf' in command(game, 'quest antwoord 1')

print('PASS: Dutch answer variants, numbered fallback, draft privacy, one payout and 40 revised role-plays')
