"""Exercise each earned benefit in gameplay beyond its original quest."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import echo  # noqa: E402
import echo_switch; echo_switch.apply(echo)  # these checks read the terse lines (default `uit`); TAALREIZIGER_TEST_ECHO=volledig runs them with the echo on, see tests/echo_switch.py
from taalreiziger.engine import campaign_rewards
from taalreiziger.quests import coastal_dispatch
from taalreiziger.engine import foundation
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger.engine import reward_perks as perks
from taalreiziger import terminal
from taalreiziger.engine.world_clock import advance_clock, clock_minutes


def command(game, text, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(text)
    output = out.getvalue()
    for fragment in fragments:
        assert fragment in output, (text, fragment, output)
    return output


def start(slot, room, *earned, coins=300):
    data = terminal.fresh()
    data['room'] = room
    data['foundation']['purse'] = purse.from_legacy(coins)
    for key in earned:
        data['foundation'][key] = {'complete': True}
    terminal.persist(slot, data)
    return terminal.Game(slot)


def walk(game, destination):
    path = journey_planner.find_route(
        game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert all(step.walking for step in path)
    for step in path:
        command(game, step.command)


assert set(perks.PERKS) == set(campaign_rewards.REWARD_QUESTS)

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    # Players with a finished West72 housing arc receive the new pack automatically.
    g = start('pack', 'fd_wd_market', perks.TRAVEL_PACK)
    assert g.s['foundation']['has_bag']
    command(g, 'onderzoek rugzak', '0/24 plaatsen')
    f = g.s['foundation']
    f['bag'] = ['appel'] * 12  # Existing contents must survive upgrading.
    f['goods']['brood'] = 13
    g.save()
    for _ in range(12):
        command(g, 'leg brood in rugzak', 'Je stopt')
    command(g, 'leg brood in rugzak', 'vol (24 plaatsen)')
    g = terminal.Game('pack')
    assert g.s['foundation']['bag'] == ['appel'] * 12 + ['brood'] * 12
    command(g, 'haal brood uit rugzak', 'Je haalt')
    command(g, 'onderzoek rugzak', '23/24 plaatsen')
    # A bag does not go into a bag: the reizigersrugzak is not packable (nothing moves).
    assert not foundation.packable(g.s, 'travel_backpack') and foundation.packable(g.s, 'brood')
    before_pack = deepcopy(g.s['foundation']['bag'])
    command(g, 'leg reizigersrugzak in rugzak')
    assert g.s['foundation']['bag'] == before_pack and g.s['foundation']['has_bag']
    g = start('regular-pack', 'fd_wd_market')
    command(g, 'koop rugzak', '80 koperstukken')
    command(g, 'onderzoek rugzak', '0/12 plaatsen')

    # Personal fare is consistent across quotes, planner, departure, intermediate save and receipt.
    g = start('pass', 'fd_wd_stop', perks.CARAVAN_PASS, coins=60)
    command(g, 'verzameling routekaart', 'De karavaanpas', 'De nagekeken routekaart')
    command(g, 'routes', 'Neverwinter: gewone — 30 koper / 48 uur', 'Neverwinter: snelle — 70 koper / 24 uur')
    before = deepcopy(g.s)
    steps = journey_planner.find_route(
        'fd_wd_stop', 'fd_nw_stop', terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda _a, _b: False, fastest=True, save=g.s,
    )
    assert steps[0].price == 70 and g.s == before
    before_clock = clock_minutes(g.s['worldClock'])
    command(g, 'reis neverwinter gewone verken', 'Betaald: 30 koperstukken')
    g = terminal.Game('pass')
    command(g, 'verder', 'Betaald: 30 koperstukken')
    assert purse.purse_value(g.s['foundation']) == 30
    assert clock_minutes(g.s['worldClock']) == before_clock + 48 * 60
    assert g.s['foundation']['journeys'][-1]['price'] == 30
    command(g, 'reis waterdeep gewone', 'Betaald: 30 koperstukken')
    assert purse.purse_value(g.s['foundation']) == 0
    assert all(
        price > 0
        for station in foundation.STOPS
        for _, _, _, price, _ in foundation.travel_services(station, save=g.s)
    )

    # Prices quoted match what is charged. Selling goods cannot mint copper.
    g = start('trade', 'fd_bg_r04', perks.SHOP_CARD)
    menu = command(g, 'prijzen', 'handelaarskaart')
    assert 'het brood 6 ks' in ' '.join(menu.split())
    assert 'het zeildoek 10 ks' in ' '.join(menu.split())
    before = purse.purse_value(g.s['foundation'])
    command(g, 'koop brood', '6 koperstukken')
    command(g, 'verkoop brood', '3 koperstukken')
    assert purse.purse_value(g.s['foundation']) == before - 3
    for item in foundation.SHOP.values():
        assert item['buyback'] < perks.shop_price(g.s, item) < item['price']
    g.s['room'] = foundation.KITCHEN_COUNTER
    command(g, 'koop groentesoep', '3 koperstukken')
    normal_menu = command(start('ordinary', 'fd_bg_r04'), 'prijzen', 'op voorraad')
    assert 'het brood 8 ks' in ' '.join(normal_menu.split())

    # The same boots calculate actual movement and the planner’s estimate, both ways.
    g = start('boots', 'fd_fe_stop', perks.MOUNTAIN_BOOTS, coins=0)
    prior = deepcopy(g.s)
    route = command(g, 'reisplan sundabar', '0 koperstukken, 66 uur en 0 minuten')
    assert 'handelsweg naar sundabar' in route and g.s == prior
    command(g, 'kaart', '[te voet · 3 uur 36 min]')
    before_clock = clock_minutes(g.s['worldClock'])
    walk(g, 'fd_su_stop')
    assert clock_minutes(g.s['worldClock']) - before_clock == 66 * 60
    walk(g, 'fd_fe_stop')
    assert clock_minutes(g.s['worldClock']) - before_clock == 132 * 60
    assert purse.purse_value(g.s['foundation']) == 0

    # The existing quest still requires its original source facts, journey and recipient.
    for seal in (False, True):
        owned = (perks.CLERKS_SEAL,) if seal else ()
        g = start(f'parcel{seal}', 'fd_wd_stop', *owned)
        command(g, 'quest neem ' + quest_system.CONTRACT_ID, 'Opdracht aanvaard')
        command(g, 'quest verleng', 'Bevestig eerst')
        command(g, 'quest antwoord gewone 30 2', 'Herlees de offertes')
        command(g, 'quest antwoord gewone 40 2')
        if seal:
            command(g, 'quest lees', 'quest verleng')
            command(g, 'quest verleng', '24 uur extra')
            g = terminal.Game(f'parcel{seal}')
            command(g, 'quest verleng', 'al uitstel')
        else:
            command(g, 'quest verleng', 'griffierszegel nodig')
        advance_clock(g.s, 25 * 60)
        command(g, 'reis neverwinter gewone', 'Betaald: 40')
        walk(g, 'fd_nw_guild')
        if seal:
            command(g, 'quest inleveren', 'Beloning: 11 zilverstukken')
            before = purse.purse_value(g.s['foundation'])
            command(g, 'quest inleveren', 'afgerond')
            assert purse.purse_value(g.s['foundation']) == before
        else:
            command(g, 'quest inleveren', 'termijn is verstreken')

    # The coastal dispatch uses its own deadline, never a rewritten approval time.
    g = start('dispatch', coastal_dispatch.START, perks.CLERKS_SEAL, perks.CARAVAN_PASS)
    command(g, 'quest neem ' + coastal_dispatch.KEY, 'maximaal 50')
    command(g, 'quest antwoord boot 38 36', 'Nele geeft')
    saved_approval = coastal_dispatch.state(g.s)['approved_at']
    advance_clock(g.s, 40 * 60 + 1)
    command(g, 'quest verleng', 'zolang de bevestigde bezorgtermijn nog loopt')
    command(g, 'quest antwoord boot 38 36', 'Nele geeft')
    new_approval = coastal_dispatch.state(g.s)['approved_at']
    assert new_approval > saved_approval
    command(g, 'quest verleng', '24 uur extra')
    assert coastal_dispatch.state(g.s)['approved_at'] == new_approval
    advance_clock(g.s, 8 * 60)
    walk(g, coastal_dispatch.PIER)
    command(g, 'reis neverwinter boot', 'Betaald: 38')
    walk(g, coastal_dispatch.SUBMIT)
    command(g, 'quest inleveren', 'Beloning: 85')

print('PASS: long-arc rewards grant larger pack, actual discounts, faster mountain routes and bounded deadline extensions')
