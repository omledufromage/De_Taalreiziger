"""Can a penniless learner complete all five regional lines and negotiate both terms?"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.quests import medium_quests as medium
from taalreiziger import terminal


def command(game, action, fragment=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert fragment in out.getvalue(), (action, out.getvalue())
    return out.getvalue()


def walk(game, dest):
    route = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
                                       terminal.LEGACY_AREAS, lambda a, b: False)
    assert route is not None
    for step in route:
        assert step.walking
        command(game, step.command)
    assert game.s['room'] == dest


def play(game, stage, proposal='tegoed', take_alternate=False):
    walk(game, stage.START)
    command(game, 'quest neem', stage.TITLE)
    command(game, 'quest inleveren', 'Geef eerst')
    before = purse.purse_value(game.s['foundation'])
    if isinstance(stage, medium.Mediation):
        command(game, 'quest voorstel ' + proposal, 'Lees eerst')
    else:
        command(game, 'quest antwoord ' + stage.answers[0], 'Lees eerst')
    for source in stage.sources:
        walk(game, source.room or stage.START)
        command(game, source.command, source.text)
    walk(game, stage.START)
    if isinstance(stage, medium.Mediation):
        command(game, 'quest reactie', 'eerst een voorstel')
        command(game, 'quest antwoord ' + stage.answers[0], 'Doe eerst')
        counter, right = stage.counteroffers[proposal]
        command(game, 'quest voorstel ' + proposal, counter)
        game = terminal.Game(game.slot)
        command(game, 'quest reactie', counter)
        mismatch = 'week acht' if proposal == 'terugbetaling' else 'morgen acht'
        command(game, 'quest antwoord ' + mismatch, 'ander voorstel')
        expected = stage.result if proposal == 'terugbetaling' else stage.alternatives[0][1]
    elif isinstance(stage, medium.WitnessInterview):
        lead = 'kenmerk' if take_alternate else 'richting'
        wrong_lead = 'richting' if take_alternate else 'kenmerk'
        command(game, 'quest vraag nummer', 'niet gelezen')
        command(game, 'quest antwoord ' + stage.answers[0], 'Stel eerst')
        _, reply, source, answers = stage.trails[lead]
        command(game, 'quest vraag ' + lead, reply)
        wrong_source = stage.trails[wrong_lead][2]
        walk(game, wrong_source.room)
        command(game, wrong_source.command, 'ander spoor')
        walk(game, source.room)
        command(game, source.command, source.text)
        game = terminal.Game(game.slot)
        walk(game, stage.START)
        command(game, 'quest antwoord ' + stage.trails[wrong_lead][3][0], 'andere spoor')
        right = answers[0]
        expected = stage.alternatives[0][1] if take_alternate else stage.result
    else:
        command(game, 'quest antwoord onjuist', stage.feedback)
        right = stage.answers[0]
        expected = stage.result
        if stage.alternatives and take_alternate:
            choices, expected = stage.alternatives[0]
            right = choices[0]
    command(game, 'quest antwoord ' + right, expected)
    assert purse.purse_value(game.s['foundation']) == before
    game = terminal.Game(game.slot)
    command(game, 'quest inleveren', expected)
    command(game, 'onderzoek besluitbriefje', expected)
    game = terminal.Game(game.slot)
    command(game, 'quest inleveren', expected)
    assert purse.purse_value(game.s['foundation']) == before + stage.reward
    assert game.s['foundation']['learning_evidence'][-1]['result'] == expected
    return game


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_wd_gate'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('long', save)
    game = terminal.Game('long')
    for arc in medium.ARCS:
        command(game, 'quest reeks', arc.TITLE)
        walk(game, arc.STAGES[-1].START)
        command(game, 'quest neem', 'Rond eerst')
        for stage in arc.STAGES:
            game = play(game, stage, take_alternate=True)
    assert len(game.s['foundation']['learning_evidence']) == 15
    assert not game.s['foundation']['journeys']
    walk(game, medium.PORT.STAGES[-1].START)
    assert 'acht koper' not in command(game, 'onderzoek besluitbriefje', 'openbare bord')
    command(game, 'onderzoek de privébrief', 'acht koper tegoed')

    terminal.persist('refund', save)
    game = terminal.Game('refund')
    for stage in medium.PORT.STAGES:
        game = play(game, stage, proposal='terugbetaling')
    command(game, 'onderzoek de privébrief', 'terugbetaling morgen')
    assert any('terugbetaling morgen' in evidence['result']
               for evidence in game.s['foundation']['learning_evidence'])
    terminal.persist('direction', save)
    game = terminal.Game('direction')
    for stage in medium.DESCRIPTIONS.STAGES:
        game = play(game, stage)
    assert any('lage weg leidt naar Yartar' in item['result']
               for item in game.s['foundation']['learning_evidence'])
print('PASS: five medium arcs, both negotiated terms, both witness trails, separate public/private records, alternate passage and save/reload')
