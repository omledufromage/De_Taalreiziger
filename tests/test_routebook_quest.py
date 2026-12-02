"""Exercise both actual surveys and the two publication dispositions."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import routebook_quest as q
from taalreiziger import terminal


def run(game, action, contains=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    text = out.getvalue()
    assert contains in text, (action, text)
    return text


def walk(game, dest):
    route = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: False)
    assert route is not None
    for step in route:
        assert step.walking
        run(game, step.command)
    assert game.s['room'] == dest


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for index, (route, public_choice, recipient) in enumerate(product(
        ('kust', 'binnenland'), ('plaatselijke correctie', 'voorlopige waarschuwing'),
        ('publiek waarschuwing', 'depot voorwaarden'),
    )):
        started = perf_counter()
        slot = f'routebook{index}'
        save = terminal.fresh()
        save['room'] = 'fd_wd_gate'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        other_route = 'kust' if route == 'binnenland' else 'binnenland'
        doc = q.FIELD[route][1]
        other_doc = q.FIELD[other_route][1]
        for stage in q.STAGES:
            walk(game, stage.START)
            run(game, 'quest neem', stage.TITLE)
            run(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
            first_word = stage.writing.vocabulary[0][0]
            snapshot = deepcopy(game.s)
            run(game, 'quest woorden', first_word)
            with patch('builtins.input', side_effect=AssertionError('draft opened before evidence')):
                run(game, 'quest schrijf', 'Bekijk eerst de bronnen')
            assert game.s == snapshot
            run(game, 'quest inleveren', 'Geef eerst')
            for source in stage.sources:
                walk(game, source.room or stage.START)
                run(game, source.command, source.text)
            walk(game, stage.START)
            answer = stage.answers[0]
            result = stage.result
            draft_example = None
            if isinstance(stage, q.FieldChapter):
                run(game, 'quest antwoord ' + answer, 'waarneming ter plaatse')
                run(game, 'quest spoor ' + route, doc.location)
                game = terminal.Game(slot)
                before = deepcopy(game.s)
                run(game, 'quest journaal', doc.location)
                run(game, 'quest route', doc.location)
                listed = run(game, 'quest route bron', doc.command)
                assert other_doc.command not in listed
                run(game, f'quest route bron {len(stage.sources) + 1}', doc.location)
                run(game, 'quest route bron 0', 'Die bron staat niet in de lijst')
                assert game.s == before
                walk(game, other_doc.room)
                run(game, other_doc.command, 'andere spoor')
                walk(game, doc.room)
                run(game, 'quest route ' + q.TITLE, 'Typ ' + doc.command)
                run(game, doc.command, doc.text)
                game = terminal.Game(slot)
                journal = run(game, 'quest journaal', doc.text)
                assert other_doc.text not in journal
                run(game, 'quest route', stage.location)
                walk(game, stage.START)
                run(game, 'quest spoor ' + other_route, 'huidige veldspoor')
                run(game, 'quest antwoord ' + q.FIELD[other_route][2][0], 'andere spoor')
                draft_example = q.CORRECTIONS[route]
                answer = q.FIELD[route][2][0]
                if route == 'binnenland':
                    result = stage.alternatives[0][1]
            elif isinstance(stage, q.PublishChapter):
                answer = public_choice
                result = q.SPECIFIC if answer == 'plaatselijke correctie' else q.CAUTION
                run(game, 'quest antwoord alle routes open', stage.feedback)
                draft_example = q.CORRECTIONS[route] if result == q.SPECIFIC else 'Controleer vóór vertrek'
            elif stage.KEY == 'routebook:audience':
                run(game, 'quest antwoord publiek onbevestigde route', stage.feedback)
                answer = recipient
                if recipient == 'depot voorwaarden':
                    result = stage.alternatives[0][1]
                    draft_example = q.CORRECTIONS[route]
                else:
                    draft_example = 'Hebt u onderweg afschrift 19 gekregen?'
            else:
                run(game, 'quest antwoord onjuist', stage.feedback)
            run(game, 'quest antwoord ' + answer, result)
            game = terminal.Game(slot)
            snapshot = deepcopy(game.s)
            with patch('builtins.input', return_value=''):
                assert 'Voorbeeld' not in run(game, 'quest schrijf', stage.writing.prompt)
            with patch('builtins.input', return_value='Een privéconcept voor mijn tekst.'):
                model = run(game, 'quest schrijf', 'Zelfcheck')
                assert 'Een privéconcept' not in model
                assert (draft_example or 'Voorbeeld') in model
                assert q.CORRECTIONS[other_route] not in model
            assert game.s == snapshot
            assert terminal.load(slot) == snapshot
            paid_out = run(game, 'quest inleveren', result)
            if stage is q.STAGES[-1]:
                assert 'bijzondere beloning: de karavaanpas' in paid_out.lower() and '\nBijzondere beloning: ' in '\n' + paid_out
            game = terminal.Game(slot)
            balance = purse.purse_value(game.s['foundation'])
            run(game, 'quest inleveren', result)
            assert purse.purse_value(game.s['foundation']) == balance
            run(game, 'onderzoek ' + stage.outcome_fixture, result)

        card = run(game, 'verzameling routekaart', q.CORRECTIONS[route])
        assert q.CORRECTIONS[other_route] not in card
        run(game, 'verzameling route routekaart', game.room_name(doc.room))
        outcome = run(game, 'onderzoek uitgavebericht', result)
        if public_choice == 'plaatselijke correctie':
            assert q.correction(game.s) in outcome
            assert q.FIELD[other_route][0] not in outcome
        else:
            assert 'Bevestigde route:' not in outcome
        assert len(game.s['foundation']['learning_evidence']) == 6
        assert not game.s['foundation']['journeys']
        assert purse.purse_value(game.s['foundation']) == sum(s.reward for s in q.STAGES)
        elapsed = perf_counter() - started
        print(f'PASS: {route}, {recipient}, {public_choice}; saved case and private drafts ({elapsed:.2f} s scripted)')
