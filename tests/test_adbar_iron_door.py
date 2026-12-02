"""Run both iron-door outcomes through old rooms, and verify saved consequences."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import adbar_iron_door as quest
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
                                       terminal.LEGACY_AREAS,
                                       lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert route is not None and all(step.walking for step in route)
    for step in route:
        run(game, step.command)
    assert game.s['room'] == destination


def take(game, stage):
    walk(game, stage.START)
    run(game, 'quest neem ' + stage.KEY, stage.TITLE)
    assert game.s['trackedQuest'] == stage.KEY


def sources(game, stage):
    for source in stage.sources:
        walk(game, source.room or stage.START)
        output = run(game, source.command, source.text)
    walk(game, stage.START)
    return output


with TemporaryDirectory() as temp, patch.multiple(
    terminal, SAVES=Path(temp), BACKUPS=Path(temp) / 'backups'
):
    known = {quest.FOUNDRY, quest.ARCHIVE, quest.REPAIRS, quest.PASSAGE, quest.RECEPTION, quest.HALL}
    assert set(stage.START for stage in quest.STAGES) | {
        source.room for stage in quest.STAGES for source in stage.sources if source.room
    } == known
    assert terminal.ROOMS[quest.INSPECTION]['npc'] == 'Drorn Waranvil'
    for branch in ('closed', 'guided'):
        state = terminal.fresh()
        state['room'] = 'fd_sm_r00'
        terminal.persist(branch, state)
        game = terminal.Game(branch)
        run(game, 'quest route ' + quest.TITLE, 'Het dienstloket bij de gieterij')
        run(game, 'reis citadel adbar gewone', '78 koperstukken')
        walk(game, quest.ARCHIVE)
        run(game, 'quest aanbod', 'Op slot: Een afschrift voor het loket [B2]')
        shift, witness, notice, archive = quest.STAGES
        take(game, shift)
        run(game, 'quest route bron 2', 'onderzoek het ploegregister')
        run(game, 'quest schrijf', 'Bekijk eerst de bronnen')
        run(game, 'quest antwoord avond drie tikken', 'Lees eerst beide bronnen.')
        sources(game, shift)
        run(game, 'quest antwoord ochtend drie tikken', 'Zoek de lege regel')
        run(game, 'quest antwoord Avondploeg drie keer tikken!', 'Gebruik quest inleveren')
        run(game, 'quest woorden', 'het verslag ontbreekt')
        with patch('builtins.input', return_value='Een eigen tekst'):
            run(game, 'quest schrijf', 'Voorbeeld', 'Je tekst blijft buiten je opgeslagen spel')
        game = terminal.Game(branch)
        run(game, 'quest inleveren', '18 koperstukken')
        assert 'Een eigen tekst' not in str(game.s)
        take(game, witness)
        sources(game, witness)
        run(game, 'quest antwoord buur afgesproken teken', 'rechtstreeks')
        run(game, 'quest antwoord elke oorzaak onzeker', 'De oorzaak blijft onbekend.')
        run(game, 'quest inleveren', '26 koperstukken')
        take(game, notice)
        sources(game, notice)
        run(game, 'quest antwoord gesloten peilgalerij', 'Welke deur heeft Brina bevestigd?')
        decision = 'sluiting gewone ingang' if branch == 'closed' else 'begeleide toegang gewone ingang'
        published = quest.CLOSED if branch == 'closed' else quest.GUIDED
        run(game, 'quest antwoord ' + decision, published)
        run(game, 'onderzoek het tijdelijk bericht', notice.goal)
        run(game, 'quest inleveren', published)
        game = terminal.Game(branch)
        run(game, 'bekijk tijdelijk bericht', published)
        take(game, archive)
        run(game, 'quest route bron 2', 'de doorgang met waarschuwingen')
        actual = sources(game, archive)
        assert published in actual
        run(game, 'quest antwoord tijdelijke sluiting ook aan het loket', 'Lees de verspreidingsregel')
        wrong = 'begeleide toegang' if branch == 'closed' else 'tijdelijke sluiting'
        right = 'tijdelijke sluiting' if branch == 'closed' else 'toegang onder begeleiding'
        run(game, f'quest antwoord {wrong} alleen in het archief', 'Controleer bij het bord')
        run(game, 'quest inleveren', 'Geef eerst een antwoord')
        run(game, f'quest antwoord {right} alleen in het archief', 'Gebruik quest inleveren')
        run(game, 'quest inleveren', '32 koperstukken')
        run(game, 'quest inleveren')
        game = terminal.Game(branch)
        walk(game, quest.RECEPTION)
        run(game, 'praat brina over het afschrift', 'Ik heb het afschrift ontvangen',
            'verwijs iedereen' if branch == 'closed' else 'Wie is opgeroepen')
        evidence = game.s['foundation']['learning_evidence']
        assert [entry['task'] for entry in evidence] == [stage.KEY for stage in quest.STAGES]
        assert [entry['attempts'] for entry in evidence] == [2, 2, 2, 3]
        assert purse.purse_value(game.s['foundation']) == 300 - 78 + 18 + 26 + 28 + 32
        assert all(quest_system.done(game.s, stage.KEY) for stage in quest.STAGES)

print('PASS: Adbar evidence and privacy decisions, both posted branches, existing rooms, payment and reload.')
