"""Exercise a chain from the terminal, including both prerequisite boundaries."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger import terminal
from taalreiziger.quests import workshop_chain as chain
from taalreiziger.quests import quest_system

first, second, third = chain.STAGES
assert all(stage.KEY in quest_system.all_ids(terminal.ROOMS) for stage in chain.STAGES)
assert quest_system.PREREQUISITES[second.KEY] == first.KEY
assert quest_system.PREREQUISITES[third.KEY] == second.KEY


def run(game, *lines):
    out = StringIO()
    with redirect_stdout(out):
        for cmd in lines:
            assert game.run(cmd)
    return out.getvalue()


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    save = terminal.fresh()
    save['room'] = 'fd_nw_ext04'
    save['foundation']['purse'] = purse.from_legacy(0)
    terminal.persist('chain', save)
    g = terminal.Game('chain')

    index = run(g, 'quest reeks')
    assert all(label in index for label in ['Neverwinter', chain.TITLE, '[A1]', '[A2]', '[B1]'])
    run(g, 'noord', 'oost', 'noord')
    assert g.s['room'] == third.START
    assert second.TITLE in run(g, 'quest aanbod')
    assert third.KEY not in quest_system.available(g)
    run(g, 'quest neem 1')
    assert not g.s['acceptedQuests']
    run(g, 'zuid')
    assert first.TITLE in run(g, 'quest neem ' + second.KEY)
    assert second.KEY not in g.s['acceptedQuests']
    run(g, 'west')
    assert 'Elin' in run(g, 'bekijk elin')

    for index, (stage, wrong, right, move) in enumerate((
        (first, '3', 'ik wil hamer 2 lenen', 'oost'),
        (second, 'donderdag 9', 'woensdag om 15 uur', 'noord'),
        (third, 'a controle', 'b omdat bank a nog wiebelt', None),
    )):
        assert g.s['room'] == stage.START
        assert stage.TITLE in run(g, 'quest neem')
        assert 'Lees eerst beide bronnen' in run(g, 'quest antwoord ' + right)
        run(g, *(src.command for src in stage.sources))
        assert stage.feedback in run(g, 'quest antwoord ' + wrong)
        assert 'Geef eerst' in run(g, 'quest inleveren')
        assert stage.result in run(g, 'quest antwoord ' + right)
        assert stage.result not in run(g, 'onderzoek werkbericht')
        g = terminal.Game('chain')
        assert not quest_system.done(g.s, stage.KEY)
        if move:
            run(g, move)
            assert 'Op slot' in run(g, 'quest aanbod')
            run(g, ('west' if move == 'oost' else 'zuid'))
        run(g, 'quest inleveren', 'quest inleveren')
        g = terminal.Game('chain')
        assert stage.result in run(g, 'onderzoek werkbericht')
        assert quest_system.done(g.s, stage.KEY)
        if move:
            run(g, move)
            assert chain.STAGES[index + 1].KEY in quest_system.available(g)

    assert purse.purse_value(g.s['foundation']) == sum(stage.reward for stage in chain.STAGES)
    assert run(g, 'quest reeks').split('Citadel Adbar')[0].count('afgerond') == 3
    assert [e['task'] for e in g.s['foundation']['learning_evidence']] == [s.KEY for s in chain.STAGES]

print('PASS: A1–A2–B1 chain discovery, prerequisites, evidence, retries, persistence and single payouts')
