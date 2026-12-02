"""Exercise both choices in the existing Gray Harbor and temple rooms."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import harbor_second_charge as charge
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *snippets):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(command)
    for snippet in snippets:
        assert snippet in output.getvalue(), (command, snippet, output.getvalue())
    return output.getvalue()


def walk(game, destination):
    route = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert route is not None and all(step.walking for step in route)
    for step in route:
        run(game, step.command)
    assert game.s['room'] == destination


def take(game, stage):
    walk(game, stage.START)
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    assert game.s['trackedQuest'] == stage.KEY


def read_both(game, stage):
    for source in stage.sources:
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    authority, pressure, distribution = charge.STAGES
    existing = {charge.TOLL, charge.ARCHIVE, charge.COMPLAINTS, charge.TEMPLE, charge.PIER, charge.COURT}
    assert existing == {stage.START for stage in charge.STAGES} | {
        source.room for stage in charge.STAGES for source in stage.sources if source.room
    }
    for branch in ('public', 'private'):
        save = terminal.fresh()
        save['room'] = 'fd_df_stop'
        terminal.persist(branch, save)
        game = terminal.Game(branch)
        run(game, "reis baldur's gate gewone", '90 koperstukken')
        walk(game, charge.TEMPLE)
        run(game, 'bekijk allandra grey', 'Waterkoninginnenhuis')
        run(game, 'quest aanbod', 'Op slot: Een gift met een voorwaarde? [B2]')
        run(game, 'quest route de tweede heffing', 'De wachtruimte bij de tol')
        take(game, authority)
        run(game, 'onderzoek het tariefbericht', 'geen afzonderlijke tariefcorrectie')
        run(game, 'quest route bron 2', 'onderzoek het reglement van de haven')
        run(game, authority.sources[0].command, 'Met dank aan Allandra Grey')
        run(game, 'quest antwoord havenloket geen tweede heffing', 'Lees eerst beide bronnen')
        read_both(game, authority)
        run(game, 'quest antwoord briefjeshouder tweede heffing', 'Zoek in het reglement')
        run(game, 'quest antwoord Het officiële loket geen tweede heffing!', 'het officiële tarief')
        run(game, 'quest inleveren', '18 koperstukken')

        take(game, pressure)
        read_both(game, pressure)
        run(game, 'quest antwoord verplicht achteraan', 'Welke regel over een gift')
        run(game, 'quest antwoord vrijwillige gift achteraan', 'Liv kon de spreker niet herkennen.')
        game = terminal.Game(branch)
        run(game, 'quest inleveren', '26 koperstukken')

        take(game, distribution)
        run(game, 'praat selma over het heffingsdossier', 'nog niet afgehandeld')
        read_both(game, distribution)
        run(game, 'quest antwoord openbare correctie herkomst bewezen', 'geen uitsluitsel')
        decision = ('openbare tariefcorrectie herkomst onbekend' if branch == 'public'
                    else 'vertrouwelijk onderzoek herkomst onbevestigd')
        expected = charge.PUBLIC if branch == 'public' else charge.PRIVATE
        run(game, 'quest antwoord ' + decision, expected)
        model = 'geen tweede havenheffing' if branch == 'public' else 'Wilt u nagaan'
        with patch('builtins.input', return_value='Een volledig eigen antwoord'):
            run(game, 'quest schrijf', model, 'Je tekst blijft buiten je opgeslagen spel')
        run(game, 'praat selma over het heffingsdossier', 'nog niet afgehandeld')
        run(game, 'quest inleveren', '36 koperstukken')
        game = terminal.Game(branch)
        run(game, 'praat selma over het heffingsdossier',
            'De correctie hangt bij de tol' if branch == 'public' else 'Het onderzoek is geopend')
        walk(game, charge.TOLL)
        run(game, 'bekijk tariefbericht', 'Tariefbericht: na betaling' if branch == 'public'
            else 'geen afzonderlijke tariefcorrectie')
        assert 'Een volledig eigen antwoord' not in str(game.s)
        evidence = game.s['foundation']['learning_evidence']
        assert [entry['task'] for entry in evidence] == [stage.KEY for stage in charge.STAGES]
        assert [entry['attempts'] for entry in evidence] == [2, 2, 2]
        assert purse.purse_value(game.s['foundation']) == 300 - 90 + 18 + 26 + 36

print('PASS: both Baldur’s Gate dispositions, authoritative evidence, access, writing and reload.')
