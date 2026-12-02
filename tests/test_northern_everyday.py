"""Play three practical northern quests without a fare or a prior storyline."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import northern_everyday
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *snippets):
    output = StringIO()
    with redirect_stdout(output):
        assert game.run(command)
    for snippet in snippets:
        assert snippet in output.getvalue(), (command, snippet, output.getvalue())


def walk(game, destination):
    route = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert route and all(step.walking for step in route)
    for step in route:
        run(game, step.command)
        assert game.s['room'] == step.destination


answers = (
    ('3 oven', 'Twee bekers bij de oven!', 'bij de oven'),
    ('ontvangstloket binnenpoort', 'Het uitwisselingsloket via de bezoekersstrook.', 'Geef de doos af'),
    ('a 1', 'Proef B drie centimeter.', 'omdat de letters'),
)
with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    save = terminal.fresh()
    save['room'] = 'fd_sm_r00'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('northern', save)
    game = terminal.Game('northern')
    for stage, (wrong, right, model) in zip(northern_everyday.STAGES, answers, strict=True):
        assert quest_system.missing_prerequisite(game.s, stage.KEY) is None
        run(game, 'quest route ' + stage.TITLE, stage.location)
        walk(game, stage.START)
        run(game, 'quest neem ' + stage.TITLE, stage.TITLE)
        if stage.KEY == 'northern_everyday:threshold':
            run(game, 'quest lees', 'achter de oude muur nog dicht')
        run(game, 'quest antwoord ' + right, 'Lees eerst beide bronnen')
        run(game, stage.sources[0].command, stage.sources[0].text)
        run(game, 'quest route bron 2', 'Commando bij de bron: ' + stage.sources[1].command)
        walk(game, stage.sources[1].room)
        run(game, stage.sources[1].command, stage.sources[1].text)
        walk(game, stage.START)
        run(game, 'quest antwoord ' + wrong, stage.feedback)
        run(game, 'quest antwoord ' + right, stage.result)
        with patch('builtins.input', return_value='Mijn korte eigen zin'):
            run(game, 'quest schrijf', model, 'Je tekst blijft buiten je opgeslagen spel')
        run(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))
        run(game, 'quest inleveren')
        game = terminal.Game('northern')
        run(game, 'bekijk ' + stage.outcome_fixture, stage.result)
    assert 'Mijn korte eigen zin' not in str(game.s)
    assert not game.s['foundation']['journeys']
    assert purse.purse_value(game.s['foundation']) == 28
    evidence = game.s['foundation']['learning_evidence']
    assert [entry['task'] for entry in evidence] == [stage.KEY for stage in northern_everyday.STAGES]
    assert all(entry['attempts'] == 2 for entry in evidence)

print('PASS: independent A1–A2 exercises, exact source routes, alternative answers and one-time outcomes.')
