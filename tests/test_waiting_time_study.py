"""Verify both research notices and the underlying measurement distinction."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from statistics import mean, median
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.quests import waiting_time_study as quest


def run(game, command, expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    result = output.getvalue()
    assert expected in result, (command, result)
    return result


read, calculate, check, publish = quest.STAGES
sample = [4, 5, 5, 6, 20]
assert median(sample) == 5 and mean(sample) == 8
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, answer, published in (
        ('median', 'mediaan 5 uitschieter 20', quest.TYPICAL),
        ('both', 'mediaan 5 gemiddelde 8 uitschieter 20', quest.BOTH),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_wd_study'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest route ' + quest.TITLE, read.TITLE)
        run(game, 'z', 'Het onderzoeksbord')
        run(game, 'onderzoek onderzoeksbord', 'nog geen samenvatting')
        run(game, 'w', 'De rapportredactie')
        run(game, 'quest neem', 'Op slot')
        run(game, 'n', 'De controlekamer')
        run(game, 'n', 'De rekentafel')
        run(game, 'o', 'Het onderzoeksontvangstpunt')
        run(game, 'quest neem', '[A2]')
        run(game, 'bekijk imel', 'roomkleurige mouw')
        run(game, 'praat imel over de telling', 'vijf wachttijden')
        run(game, 'quest antwoord twintig minuten', 'Lees eerst')
        run(game, 'o', 'De meettafel')
        run(game, 'onderzoek het meetlint', 'in gelijke delen')
        run(game, 'w', 'Het onderzoeksontvangstpunt')
        run(game, 'quest antwoord 20 minuten', 'Lees eerst')
        run(game, 'z', 'Het Onderzoeksatelier')
        run(game, 'onderzoek de meetlijst', '4, 5, 5, 6 en 20')
        run(game, 'n', 'Het onderzoeksontvangstpunt')
        run(game, 'quest antwoord 10 uur', read.feedback)
        run(game, 'quest antwoord twintig minuten', read.result)
        run(game, 'quest inleveren', read.result)
        run(game, 'w', 'De rekentafel')
        run(game, 'quest neem', '[B1]')
        run(game, 'onderzoek sorteerblad', 'De som is 40 minuten')
        run(game, 'n', 'De kaartenkast')
        run(game, 'onderzoek rekenkaart', 'de derde waarde')
        run(game, 'z', 'De rekentafel')
        run(game, 'quest antwoord mediaan 8 gemiddelde 5', calculate.feedback)
        run(game, 'quest antwoord mediaan vijf gemiddelde acht', calculate.result)
        run(game, 'quest inleveren', calculate.result)
        run(game, 'z', 'De controlekamer')
        run(game, 'quest neem', '[B2]')
        run(game, 'onderzoek telnotitie', 'Misschien een fout')
        run(game, 'w', 'De gespreksnis')
        run(game, 'bekijk lea', 'koperen spelden')
        run(game, 'praat lea over de controle', 'Op beide staat twintig minuten')
        game = terminal.Game(slot)
        run(game, 'o', 'De controlekamer')
        run(game, 'quest antwoord 20 schrappen schrijffout', check.feedback)
        run(game, 'quest antwoord verplaatsing bewezen', check.feedback)
        run(game, 'quest antwoord twintig behouden oorzaak onbekend', check.result)
        run(game, 'quest inleveren', check.result)
        run(game, 'z', 'De rapportredactie')
        run(game, 'quest neem', '[C1]')
        run(game, 'praat edo over het bord', 'De waarde van twintig minuten blijft')
        run(game, 'z', 'De leestafel')
        run(game, 'onderzoek publicatiewijzer', 'de vijf onderzochte bezoekers')
        run(game, 'n', 'De rapportredactie')
        run(game, 'quest antwoord mediaan 5', publish.feedback)
        run(game, 'quest antwoord ' + answer, published)
        saved = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn voorlopige toelichting.'):
            run(game, 'quest schrijf', published)
        assert game.s == terminal.load(slot) == saved
        run(game, 'quest inleveren', published)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', published)
        run(game, 'o', 'Het onderzoeksbord')
        run(game, 'onderzoek het onderzoeksbord', published)
        run(game, 'o', 'De notitiestand')
        run(game, 'onderzoek notitieboek', 'De oorspronkelijke vijf tijden')
        run(game, 'w', 'Het onderzoeksbord')
        run(game, 'n', 'Het Onderzoeksatelier')
        run(game, 'oefen vervolg', 'wachttijd')
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in quest.STAGES)
        assert len(game.s['foundation']['learning_evidence']) == 4
        print(f'PASS: {slot}, duration and unit, verified measurement, scoped summary and local evidence')
