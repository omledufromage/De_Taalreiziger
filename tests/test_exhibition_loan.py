"""Use both exhibition forms and verify the full three-settlement journey."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import exhibition_loan as quest
from taalreiziger.engine import journey_planner
from taalreiziger import terminal


def run(game, command, expected=''):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    text = output.getvalue()
    assert expected in text, (command, text)
    return text


def walk(game, room):
    steps = journey_planner.find_route(game.s['room'], room, terminal.ROOMS,
                                      terminal.LEGACY_AREAS, lambda _a, _b: False)
    assert steps is not None
    for step in steps:
        assert step.walking
        run(game, step.command)
    assert game.s['room'] == room


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, decision, permitted, wrong_choice, public, return_plan in (
        ('origineel', 'origineel achter glas', quest.ORIGINAL, quest.COPY,
         quest.ORIGINAL_DISPLAY, quest.ORIGINAL_END),
        ('afdruk', 'afdruk werktafel zonder naam', quest.COPY, quest.ORIGINAL,
         quest.COPY_DISPLAY, quest.COPY_END),
    ):
        save = terminal.fresh()
        save['room'] = 'fd_nw_market'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'quest reeks leilon', quest.TITLE)
        run(game, 'quest route ' + quest.TITLE, quest.STAGES[0].TITLE)
        run(game, 'verzameling bruikleenfiche', 'nog niet verdiend')
        walk(game, quest.CAMPAIGN_BOARD)
        run(game, 'onderzoek tentoonstellingsbord', 'nog niet vrijgegeven')
        walk(game, quest.WRAPUP)
        run(game, 'quest neem', 'Op slot')
        walk(game, quest.MAIL)
        run(game, 'onderzoek bodelijst', 'nog geen afhaling')
        run(game, 'n', 'Het loket voor tijdelijke huisvesting')
        paid = 0

        for stage in quest.STAGES:
            if slot == 'afdruk' and stage.KEY == 'exhibition_loan:packing':
                walk(game, 'fd_ll_stop')
                balance = purse.purse_value(game.s['foundation'])
                journey = run(game, 'reis waterdeep gewone', 'Betaald')
                assert game.s['room'] == 'fd_wd_stop'
                paid = balance - purse.purse_value(game.s['foundation'])
                assert paid == 25
                print('> reis waterdeep gewone\n' + journey.splitlines()[0])

            walk(game, stage.START)
            run(game, 'quest neem', stage.TITLE)
            run(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
            run(game, 'quest inleveren', 'Geef eerst een antwoord')

            for source in stage.sources:
                walk(game, source.room or stage.START)
                observed = run(game, source.command, source.text)
                if isinstance(stage, quest.LoanDependent) and source.room == '':
                    assert stage.updates[permitted][0] in observed
                    assert stage.updates[wrong_choice][0] not in observed
            game = terminal.Game(slot)
            walk(game, stage.START)
            result, answer = stage.result, stage.answers[0]

            if stage.KEY == 'exhibition_loan:permission':
                answer, result = decision, permitted
                run(game, 'quest antwoord origineel werktafel', stage.feedback)
                walk(game, quest.MODEL_RACK)
                run(game, 'onderzoek oefenpatroon', 'dezelfde bocht')
                walk(game, stage.START)
            elif isinstance(stage, quest.LoanDependent):
                answer = stage.updates[permitted][1][1]
                run(game, 'quest antwoord ' + stage.updates[wrong_choice][1][0], stage.wrong_branch_feedback)
                if permitted == quest.COPY:
                    result = stage.alternatives[0][1]
            elif stage.KEY == 'exhibition_loan:intake':
                run(game, 'quest antwoord gereedschap toestemming', stage.feedback)
            else:
                run(game, 'quest antwoord schenking eigenaar atelier', stage.feedback)

            run(game, 'quest antwoord ' + answer, result)
            snapshot = deepcopy(game.s)
            model = stage.writing.model
            if isinstance(model, tuple):
                model = model[permitted == quest.COPY]
            with patch('builtins.input', return_value='Mijn versie voor het atelier.'):
                run(game, 'quest schrijf', model)
            assert game.s == snapshot == terminal.load(slot)
            if slot == 'afdruk' and stage.KEY == 'exhibition_loan:caption':
                completed = run(game, 'quest inleveren', result)
                print('> quest inleveren\n' + completed.splitlines()[0])
            else:
                paid_out = run(game, 'quest inleveren', result)
                if stage is quest.STAGES[-1]:
                    assert 'bijzondere beloning: de handelaarskaart' in paid_out.lower() and '\nBijzondere beloning: ' in '\n' + paid_out
            game = terminal.Game(slot)
            run(game, 'quest inleveren', result)
            run(game, 'onderzoek ' + stage.outcome_fixture, result)

            if stage.KEY == 'exhibition_loan:packing':
                walk(game, quest.CARRIER_BAY)
                run(game, 'onderzoek de platte kist', 'voorbeeldkist')
                run(game, 'o', 'De proefdrukplank')
                run(game, 'n', 'De procedurekast')
                run(game, 'w', 'Het verpakkingsloket')

        portable = run(game, 'verzameling bruikleenfiche', return_plan)
        assert (quest.COPY_END if permitted == quest.ORIGINAL else quest.ORIGINAL_END) not in portable
        walk(game, quest.DISPLAY)
        run(game, 'onderzoek de afgestempelde bruikleenfiche', return_plan)
        walk(game, quest.CAMPAIGN_BOARD)
        publication = run(game, 'onderzoek tentoonstellingsbord', public)
        if permitted == quest.COPY:
            assert 'Dena' not in publication and 'Werkplaats aan het Voorplein' not in publication
        walk(game, quest.MAIL)
        waiting = run(game, 'onderzoek bodelijst', return_plan)
        assert (quest.COPY_END if permitted == quest.ORIGINAL else quest.ORIGINAL_END) not in waiting
        evidence = game.s['foundation']['learning_evidence']
        assert [row['task'] for row in evidence] == [stage.KEY for stage in quest.STAGES]
        assert purse.purse_value(game.s['foundation']) == sum(stage.reward for stage in quest.STAGES) - paid
        assert len(game.s['foundation']['journeys']) == (1 if paid else 0)
        print(f'PASS: {slot}, three settlements, consent-specific packing, caption and pickup')
