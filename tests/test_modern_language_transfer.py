"""Exercise West28's parcel follow-up and school self-review in the terminal."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import parcel_practice as parcel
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
    initial['room'] = 'fd_wd_knowledge_court'
    initial['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('learner', initial)
    game = terminal.Game('learner')
    assert 'aankomstuur' in command(game, 'z', 'quest neem')
    assert 'Rond eerst' in command(game, 'quest vervolg')
    command(game, 'onderzoek folderkast', 'z', 'onderzoek informatiebord', 'n')
    assert 'Geef je aankomstuur' in command(game, 'quest plan vrijdag 17:00')
    assert 'Dat lukt' in command(game, 'quest plan vrijdag 17:45')
    assert 'Alles in orde' in command(game, 'z', 'quest vraag afhalen P42 mijn e-id')
    assert 'quest vervolg' in command(game, 'n', 'quest inleveren')
    assert 'Lees eerst' in command(game, 'quest vervolg antwoord 2 3')
    assert 'Maak eerst' in command(game, 'quest vervolg voorbeeld')
    source = command(game, 'quest vervolg')
    assert all(fragment in source for fragment in ('16 uur', '16.20 uur', 'vóór 15 uur', 'uitstel', '<actie> <reden>'))
    assert 'Zou ik mijn pakje' not in source

    game = terminal.Game('learner')
    evidence = game.s['foundation']['learning_evidence']
    assert [entry['task'] for entry in evidence] == [parcel.KEY]
    assert 'Rond eerst' in command(game, 'z', 'quest vervolg antwoord 2 3')
    command(game, 'n')
    assert 'met twee nummers' in command(game, 'quest vervolg antwoord 2 9')
    wrong_action = command(game, 'quest vervolg antwoord 1 3')
    assert 'Vergelijk je aankomsttijd' in wrong_action and 'Let op' not in wrong_action
    wrong_reason = command(game, 'quest vervolg antwoord 2 1')
    assert 'Wacht op onze bevestiging' in wrong_reason and 'Vergelijk je aankomsttijd' not in wrong_reason
    assert len(evidence) == 1
    assert 'Maak eerst' in command(game, 'quest vervolg voorbeeld')

    game = terminal.Game('learner')
    assert 'Je mailt vóór 15 uur' in command(game, 'quest vervolg antwoord 2 3')
    assert 'Schrijf voor jezelf' in command(game, 'quest vervolg')
    assert 'Zou ik mijn pakje woensdag mogen afhalen?' in command(game, 'quest vervolg voorbeeld')
    assert 'al geregistreerd' in command(game, 'quest vervolg antwoord 2 3')
    saved = terminal.load('learner')
    assert purse.purse_value(saved['foundation']) == 0
    main, followup = saved['foundation']['learning_evidence']
    assert main['task'] == parcel.KEY and main['attempts'] == 3
    assert followup['task'] == parcel.KEY + ':gewijzigde-openingsuren'
    assert followup['attempts'] == 3
    assert 'Vrij schrijven blijft zelfcheck' in followup['assessment_limits']

    prior_evidence = list(saved['foundation']['learning_evidence'])
    with patch('builtins.input', side_effect=['1', 'A1', '   ']):
        review = command(game, 'school')
    assert 'Je bekijkt een voorbeeld' in review and 'Zelfcheck' in review
    assert game.s['schoolProgress'] == {}
    school_cases = (
        ('A1', 'Ik.', 'Ik kom haar vandaag ophalen', 'wie je kind ophaalt'),
        ('A2', 'Haar papa, om vier uur.', 'Haar papa komt haar om vier uur', 'wie er komt en hoe laat'),
        ('B1', 'Vandaag komt haar oma.', 'aan het secretariaat doorgeven', 'wie er vandaag komt'),
        ('B2', 'omdat ' * 11, 'Moeten we daarvoor vooraf toestemming geven', 'wanneer het alternatief geldt'),
    )
    for level, answer, example, criterion in school_cases:
        with patch('builtins.input', side_effect=['2', level, answer]):
            review = command(game, 'school')
        assert 'Het spel bewaart je tekst niet' in review
        assert 'Zelfcheck' in review and 'beleefde toon' in review
        assert 'Voorbeeld' in review and 'at least' not in review
        assert example in review and criterion in review
    saved = terminal.load('learner')
    for level, *_ in school_cases:
        assert saved['schoolProgress']['school_1_' + level] == {'attempts': 1, 'selfReviewNeeded': True}
    assert saved['foundation']['learning_evidence'] == prior_evidence

print('PASS: changed-hours follow-up, distinct feedback, save/reload, and ungraded school self-review')
