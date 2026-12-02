"""Branching evidence and hand-ins through the real terminal quest interface."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import crate_inquiry as crate
from taalreiziger.engine import journey_planner
from taalreiziger import terminal


def command(game, action, contains=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    assert contains in out.getvalue(), (action, out.getvalue())
    return out.getvalue()


def walk(game, dest):
    plan = journey_planner.find_route(game.s['room'], dest, terminal.ROOMS,
                                      terminal.LEGACY_AREAS, lambda _a, _b: False)
    for action in plan:
        assert action.walking
        command(game, action.command)
    assert game.s['room'] == dest


def inspect(game, key):
    source = crate.SOURCES[key]
    walk(game, source.room)
    command(game, source.command, source.text)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for lead, ending, denied in (('mensen', 'balie', 'bewaren'), ('register', 'bewaren', 'balie')):
        save = terminal.fresh()
        save['room'] = 'fd_wd_ext04'
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(lead, save)
        game = terminal.Game(lead)
        walk(game, crate.DESK)
        command(game, 'newbie off')
        look = command(game, 'kijk', 'bericht uit triboar')
        assert 'quest aanbod' not in look and 'Nieuwe opdracht' not in look
        clue = command(game, crate.SOURCES['klacht'].command, crate.SOURCES['klacht'].text)
        assert 'quest neem ' + crate.STAGES[0].TITLE in clue
        assert game.s['acceptedQuests'] == []
        assert 'crate_inquiry' not in game.s['foundation']
        command(game, 'quest neem ' + crate.STAGES[0].TITLE, 'Opdracht aanvaard')
        command(game, 'quest antwoord 2', 'Bekijk eerst')
        for key in ('klacht', 'omslag', 'index'):
            inspect(game, key)
        walk(game, crate.DESK)
        command(game, 'quest antwoord l44', 'Vergelijk ook')
        command(game, 'quest antwoord L42', 'Leilon krijgt')
        command(game, 'quest inleveren', 'Volgende hoofdstuk')
        command(game, 'quest inleveren')
        assert purse.purse_value(game.s['foundation']) == 18
        walk(game, crate.LEILON)
        command(game, 'quest neem', crate.STAGES[1].TITLE)
        inspect(game, 'loket')
        command(game, 'quest antwoord 3', 'Volg minstens')
        command(game, 'quest spoor ' + lead)
        chosen = crate.LEADS[lead]
        other = next(v for k, v in crate.LEADS.items() if k != lead)
        blocked = crate.SOURCES[other[0]]
        walk(game, blocked.room)
        command(game, blocked.command, 'Open dit spoor eerst')
        assert not set(other) & set(crate.dossier(game.s)['sources'])
        for key in chosen:
            inspect(game, key)
        game = terminal.Game(lead)
        journal = command(game, 'quest journaal', crate.SOURCES[chosen[1]].note)
        assert crate.SOURCES[other[1]].note not in journal
        walk(game, crate.LEILON)
        command(game, 'quest antwoord 2', 'klaarstaan')
        command(game, 'quest antwoord klaar en vertrokken', 'twee verschillende handelingen')
        command(game, 'quest inleveren', 'Volgende hoofdstuk')
        assert purse.purse_value(game.s['foundation']) == 42

        walk(game, crate.DEPOT)
        command(game, 'quest neem', crate.STAGES[2].TITLE)
        command(game, 'quest voorbeeld', 'eerst af')
        for key in ('ontvangst', 'zegel', 'claim'):
            inspect(game, key)
        walk(game, crate.DEPOT)
        command(game, 'quest keuze ' + ending, 'Leg eerst vast')
        command(game, 'quest antwoord 3', 'intact zegel')
        command(game, 'quest antwoord 1', 'inhoud blijft onbevestigd')
        command(game, 'quest keuze ' + denied, 'ontbreekt')
        command(game, 'quest inleveren', 'Bevestig je keuze')
        assert purse.purse_value(game.s['foundation']) == 42
        command(game, 'quest keuze ' + ending, 'Voorgestelde afhandeling')
        game = terminal.Game(lead)
        result = crate.OUTCOMES[ending][2]
        command(game, 'quest inleveren', result)
        command(game, 'quest voorbeeld', 'Zelfcheck')
        command(game, 'onderzoek eindbericht', result)
        command(game, 'quest inleveren', result)
        evidence = game.s['foundation']['learning_evidence']
        assert [x['task'] for x in evidence] == [stage.KEY for stage in crate.STAGES]
        assert [x['attempts'] for x in evidence] == [2, 2, 2]
        assert purse.purse_value(game.s['foundation']) == 76
        assert not game.s['foundation']['journeys']
        print(f'PASS: {lead} evidence, {ending} ending, saved journal, no duplicate payout')

    # The alternate lead is recoverable after the middle handoff.
    game = terminal.Game('mensen')
    walk(game, crate.LEILON)
    command(game, 'quest spoor register', 'overdrachtstafel')
    inspect(game, 'bewaarregel')
    assert 'bewaarregel' in crate.dossier(terminal.Game('mensen').s)['sources']
    print('PASS: an alternate Leilon document remains available after hand-in')
