"""Use the same actual land roads for a diplomatic circulation case and its return."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.quests import unsealed_letter as letter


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
        assert game.s['room'] == step.destination


def take(game, stage):
    walk(game, stage.START)
    run(game, 'quest neem ' + stage.TITLE, 'Opdracht aanvaard: ' + stage.TITLE)


def read_sources(game, stage):
    for index, source in enumerate(stage.sources, 1):
        run(game, 'quest route bron ' + str(index), 'Commando bij de bron: ' + source.command)
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    arrival, request, voice, circulation = letter.STAGES
    for publication in ('board', 'workshops'):
        save = terminal.fresh()
        save['room'] = 'fd_sm_r00'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(publication, save)
        game = terminal.Game(publication)
        run(game, 'quest route een brief zonder zegel', 'De toegang tot het studiehuis')
        take(game, arrival)
        run(game, 'quest antwoord plaatselijk overleg eerst toestemming', 'Lees eerst beide bronnen.')
        read_sources(game, arrival)
        run(game, 'quest antwoord ruime verspreiding met oud zegel', 'Lees de kop')
        run(game, 'quest antwoord lokaal overleg eerst toestemming', arrival.result)
        run(game, 'quest inleveren', '19 koperstukken')
        run(game, 'reisplan sundabar', '0 koperstukken', 'silver road naar auvandell')
        take(game, request)
        read_sources(game, request)
        run(game, 'quest antwoord lenen 28', 'na “uiterlijk”')
        run(game, 'quest antwoord Uitlenen uiterlijk de achttiende!', request.result)
        run(game, 'quest inleveren', '22 koperstukken')
        game = terminal.Game(publication)

        take(game, voice)
        run(game, 'praat runa over de verspreiding', 'Ik wacht op bericht van het studiehuis')
        read_sources(game, voice)
        run(game, 'quest antwoord heel sundabar zonder landszegel', 'stadsbreed verzoek')
        run(game, 'quest antwoord werkploeg zonder landszegel', voice.result)
        run(game, 'quest inleveren', '29 koperstukken')
        assert 'fd_av_stop' in game.s['visited'] and 'fd_su_stop' in game.s['visited']

        take(game, circulation)
        read_sources(game, circulation)
        run(game, 'quest antwoord openbare aankondiging steun bevestigd', 'politieke gevolgtrekking')
        answer = ('publiek bericht geen steun toegezegd' if publication == 'board'
                  else 'werkplaatsen aanschrijven geen steun toegezegd')
        expected = letter.PUBLIC if publication == 'board' else letter.FORWARD
        run(game, 'quest antwoord ' + answer, expected)
        with patch('builtins.input', return_value='Zelf opgestelde begeleidende zinnen'):
            run(game, 'quest schrijf', 'Silverymoon heeft geen steun toegezegd',
                'Je tekst blijft buiten je opgeslagen spel')
        walk(game, letter.BOARD)
        run(game, 'onderzoek de leenvraag', 'nog niet')
        walk(game, circulation.START)
        run(game, 'quest inleveren', '38 koperstukken')
        run(game, 'quest inleveren')
        game = terminal.Game(publication)
        walk(game, letter.BOARD)
        run(game, 'bekijk leenvraag', 'Silverymoon heeft geen steun toegezegd' if publication == 'board'
            else 'bevat deze leenvraag niet')
        walk(game, letter.POST)
        run(game, 'praat ibe over de doorgestuurde brief', 'openbaar gemaakt' if publication == 'board'
            else 'rechtstreeks bij het ontvangstloket')
        walk(game, letter.EXCHANGE)
        game = terminal.Game(publication)
        run(game, 'praat runa over de verspreiding', 'Op het programmabord' if publication == 'board'
            else 'De werkplaatsen hebben onze brief gekregen')
        assert not game.s['foundation']['journeys']
        assert purse.purse_value(game.s['foundation']) == 19 + 22 + 29 + 38
        assert 'Zelf opgestelde begeleidende zinnen' not in str(game.s)
        assert [entry['task'] for entry in game.s['foundation']['learning_evidence']] == [stage.KEY for stage in letter.STAGES]
        assert all(entry['attempts'] == 2 for entry in game.s['foundation']['learning_evidence'])

print('PASS: Silverymoon–Sundabar evidence and no-fare return, named depositary, calibrated publishing and two saved results.')
