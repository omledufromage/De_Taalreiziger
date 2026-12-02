"""Verify both Lower City assignments, the lens, stock and resale."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger.quests import awning_market as market
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    output = out.getvalue()
    for item in fragments:
        assert item in output, (command, item, output)
    return output


def walk(game, target):
    plan = journey_planner.find_route(game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert plan is not None
    for step in plan:
        assert step.walking
        run(game, step.command)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for cotton in (True, False):
        slot = 'cotton' if cotton else 'canvas'
        save = terminal.fresh()
        save['room'] = 'fd_bg_r02'
        save['foundation']['purse'] = purse.from_legacy(0)
        if cotton:
            save['foundation']['silverymoon_archive'] = {'complete': True}
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'noord', 'afspraakkaart')
        run(game, 'oost')
        run(game, 'prijzen', 'wacht op een toewijzing')
        run(game, 'koop zeildoek', 'wacht op een toewijzing')
        run(game, 'verkoop zeildoek', 'wacht op een toewijzing')
        run(game, 'west')
        assert game.s['room'] == market.DESK

        for stage in market.STAGES:
            walk(game, stage.START)
            run(game, 'quest neem ' + stage.KEY, stage.TITLE)
            response = (stage.alternatives[0][0][0] if stage is market.STAGES[-1] and not cotton else stage.answers[-1])
            run(game, 'quest antwoord ' + response, 'Lees eerst beide bronnen')
            for src in stage.sources:
                walk(game, src.room or stage.START)
                if src.command == market.RULE_COMMAND and cotton:
                    run(game, 'gebruik lens', 'doorgestreept', market.RULE_TEXT, 'Bron genoteerd')
                else:
                    run(game, src.command, src.text)
            walk(game, stage.START)
            run(game, 'quest antwoord allebei 90', stage.feedback)
            run(game, 'quest antwoord ' + response, 'Gebruik quest inleveren')
            run(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))
            if stage is market.STAGES[1] and cotton:
                assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['lens']
            game = terminal.Game(slot)

        ware = 'katoenen doek' if cotton else 'zeildoek'
        alternative = 'zeildoek' if cotton else 'katoenen doek'
        price = foundation.SHOP[ware]['price']
        buyback = foundation.SHOP[ware]['buyback']
        walk(game, market.STALL)
        assert alternative not in run(game, 'prijzen', ware, str(price) + '\xa0ks', 'op voorraad')
        run(game, 'koop ' + alternative, 'staat niet op de prijslijst')
        before = purse.purse_value(game.s['foundation'])
        available = foundation.SHOP[ware]['stock']
        for _ in range(available):
            run(game, 'koop ' + ware, 'voor ' + str(price) + ' koperstukken')
        run(game, 'koop ' + ware, 'Uitverkocht voor vandaag')
        game = terminal.Game(slot)
        run(game, 'koop ' + ware, 'Uitverkocht voor vandaag')
        assert purse.purse_value(game.s['foundation']) == before - available * price
        run(game, 'verkoop ' + ware, 'Je ontvangt ' + str(buyback))
        run(game, 'koop ' + ware, 'Uitverkocht voor vandaag')
        walk(game, foundation.HARBOR_MARKET)
        run(game, 'prijzen', f'{available} op voorraad')
        walk(game, market.STALL)
        run(game, 'wacht 12')
        run(game, 'wacht 12')
        run(game, 'koop ' + ware, 'Gekocht')

print('PASS: both stall outcomes, public access, old and new text, prices, bounded stock and isolated inventories')
