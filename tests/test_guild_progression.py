"""Play each craft and commission with rank, recognition and evidence gates."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import guild_work
from taalreiziger.engine import journey_planner
from taalreiziger.engine import journey_progress
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.professions import JOBS


def run(game, command, *expected):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for line in expected:
        assert line in output, (command, line, output)
    return output


def walk(game, target):
    plan = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert plan is not None
    for step in plan:
        assert step.walking
        run(game, step.command)
    assert game.s['room'] == target


def prove_success(game, stage):
    money = purse.purse_value(game.s['foundation'])
    xp = game.s['foundation']['profession_xp'][stage.profession]
    verb = 'maak ' if stage.craft else 'quest antwoord '
    if stage.KEY not in game.s['acceptedQuests']:
        run(game, 'quest neem ' + stage.KEY, 'Opdracht aanvaard')
    run(game, verb + stage.answers[0], 'Lees eerst beide bronnen')
    run(game, 'quest inleveren', 'Geef eerst')
    run(game, 'quest route bron', stage.sources[0].command, stage.sources[1].command)
    for source in stage.sources:
        walk(game, source.room or stage.START)
        run(game, source.command, source.text)
    walk(game, stage.START)
    run(game, verb + 'onzin', stage.feedback)
    assert purse.purse_value(game.s['foundation']) == money
    if stage.craft:
        run(game, 'quest antwoord ' + stage.answers[0], 'Typ maak voor het recept')
        run(game, 'maak', stage.prompt)
        run(game, 'quest stop', 'Geen opdracht meer gevolgd.')
    run(game, verb + stage.answers[-1], 'Gebruik quest inleveren')
    if stage.craft:
        run(game, 'quest volg ' + stage.TITLE, 'Je volgt:')
    game = terminal.Game(game.slot)
    assert stage.craft not in guild_work.crafts(game.s) if stage.craft else True
    run(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))
    assert purse.purse_value(game.s['foundation']) == money + stage.reward
    assert game.s['foundation']['profession_xp'][stage.profession] == xp + 1
    assert game.s['foundation']['learning_evidence'][-1]['task'] == stage.KEY
    run(game, 'onderzoek ' + stage.outcome_fixture, stage.result)
    run(game, 'quest inleveren', stage.result)
    assert purse.purse_value(game.s['foundation']) == money + stage.reward
    return terminal.Game(game.slot)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for role, track in guild_work.TRACKS.items():
        entry, craft, commission = track.STAGES
        save = terminal.fresh()
        save['room'] = 'fd_wd_guild'
        terminal.persist(role, save)
        game = terminal.Game(role)
        run(game, 'beroep ' + role, 'betaalde opleiding')
        for job in JOBS[role][:2]:
            run(game, 'werk', job['text'])
            run(game, 'werk antwoord ' + job['answers'][0], 'Correct begrepen')
        walk(game, entry.START)
        run(game, 'loopbaan vakwerk', f'Je hebt 2/{entry.rank} XP')
        assert entry.KEY not in quest_system.available(game)
        walk(game, 'fd_wd_guild')
        run(game, 'werk', JOBS[role][2]['text'])
        run(game, 'werk antwoord ' + JOBS[role][2]['answers'][0], 'Correct begrepen')
        walk(game, entry.START)
        run(game, 'loopbaan vakwerk route', entry.TITLE)
        game = prove_success(game, entry)
        walk(game, craft.START)
        assert craft.KEY not in quest_system.available(game)
        run(game, 'loopbaan vakwerk', '4/8 XP')
        game.s['foundation']['profession_xp'][role] = 8  # Additional regular quest XP.
        game.save()
        game = prove_success(game, craft)
        run(game, 'inventaris', craft.craft)
        run(game, 'onderzoek ' + craft.craft, craft.result)
        walk(game, commission.START)
        run(game, 'loopbaan vakwerk', 'beroepserkenning nodig')
        assert commission.KEY not in quest_system.available(game)

        career_track = journey_progress.TRACKS[role]
        for key in career_track.assignments:
            quest_system.LOCAL_QUESTS[key].state(game.s)['complete'] = True
        assert commission.KEY not in quest_system.available(game)
        career_track.arc.STAGES[-1].state(game.s)['complete'] = True
        assert journey_progress.recognized(game.s, role)
        run(game, 'personage', f'erkend {role}')
        assert commission.KEY in quest_system.available(game)
        # A qualified worker can read and retain the commission across a trade switch.
        run(game, 'quest neem ' + commission.KEY)
        other_role = next(other for other in guild_work.TRACKS if other != role)
        game.s['foundation']['profession'] = other_role
        run(game, 'quest inleveren', f'Werk eerst als gekwalificeerd {role}')
        run(game, 'inventaris', craft.craft)
        game.s['foundation']['profession'] = role
        game = prove_success(game, commission)
        run(game, 'loopbaan vakwerk', commission.TITLE + ' — afgerond')
        assert len(guild_work.crafts(game.s)) == 1

print('PASS: all nine assignments, rank and recognition gates, source-specific answers, crafts, retained access and single rewards')
