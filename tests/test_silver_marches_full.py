"""Fresh characters reach all three endings without edited campaign progress."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import journey_planner
from taalreiziger.story import marches_coast as coast
from taalreiziger.story import marches_aftercare as aftercare
from taalreiziger.story import marches_authority as city_authority
from taalreiziger.story import marches_council as council
from taalreiziger.story import marches_felbarr as felbarr
from taalreiziger.story import marches_ride as ride
from taalreiziger.story import marches_south as south
from taalreiziger.quests import quest_system
from taalreiziger.story import silver_marches
from taalreiziger import terminal


def act(game, command, *expected):
    with redirect_stdout(StringIO()) as output:
        assert game.run(command), command
    message = output.getvalue()
    for fragment in expected:
        assert fragment in message, (command, fragment, message)
    return message


def walk(game, target):
    route = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert route is not None
    for step in route:
        assert step.walking
        act(game, step.command)
    assert game.s['room'] == target


def resolve(game, stage, answer):
    walk(game, stage.START)
    act(game, 'quest neem ' + stage.KEY, stage.TITLE)
    for source in stage.available_sources(game.s):
        walk(game, source.room or stage.START)
        act(game, source.command, source.text)
    walk(game, stage.START)
    if stage.KEY == council.DECISION:
        before = purse.purse_value(game.s['foundation'])
        if not council.can_renew(game.s):
            act(game, 'quest antwoord liga reizigers', 'niet met een nieuwe Liga ingestemd')
            assert purse.purse_value(game.s['foundation']) == before
        act(game, 'quest antwoord pact mijn', stage.feedback)
    act(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
    if physical := stage.required_action:
        act(game, 'quest inleveren', 'Voer eerst de afgesproken handeling uit')
        act(game, 'quest spoor', physical.command)
        walk(game, physical.room)
        act(game, 'kijk', physical.command)
        act(game, physical.command, physical.done)
        walk(game, stage.START)
    if stage.KEY == council.DECISION:
        assert set(council.stations(game.s)) <= {south.COURT}
    act(game, 'quest inleveren', format(stage.reward_money, 'cijfer'))


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    for tag, alternative, offer, final, expected, where in (
        ('liga', 'pauze', 'proef liga later', 'liga reizigers', council.RENEWED, council.ALL_STATIONS),
        ('pact', 'luisteren', 'onderdak liga later', 'pact reizigers', council.LIMITED,
         council.BASE_STATIONS | council.PACT_STATIONS),
        ('later', 'ontmoeten', 'proef liga later', 'pact reizigers', council.LIMITED,
         council.BASE_STATIONS | council.PACT_STATIONS),
        ('lokaal', 'ontmoeten', 'onderdak liga later', 'lokaal reizigers', council.LOCAL, council.BASE_STATIONS),
    ):
        terminal.persist(tag, terminal.fresh())
        game = terminal.Game(tag)
        act(game, 'ga leerportaal waterdeep')
        assert 'Jelle' not in act(game, 'atlas toestand', 'De oude Liga is uiteengevallen')
        assert 'nog niet verdiend' in act(game, 'verzameling opvangkaart')
        answers = {
            felbarr.TERMS: offer,
            felbarr.CLOSURE: 'overleefd ' + alternative,
            council.DECISION: final,
        }
        if tag == 'pact':
            for stage in south.STAGES:
                resolve(game, stage, stage.answers[0])
            game = terminal.Game(tag)
        for stage in silver_marches.STAGES:
            if tag == 'later' and stage.KEY == felbarr.CLOSURE:
                act(game, 'quest spoor', 'Hoofdstuk 15/16', 'quest spoor mara')
                act(game, 'quest spoor mara route', 'Optioneel', 'Neverwinter')
                continue
            resolve(game, stage, answers.get(stage.KEY, next(iter(stage.answers))))
            game = terminal.Game(tag)
        if tag == 'later':
            assert not quest_system.done(game.s, felbarr.CLOSURE)
            act(game, 'quest spoor', 'Afgerond', 'Mara’s gesprek blijft beschikbaar')
            assert 'laatste jaren' not in act(game, 'verzameling opvangkaart')
            resolve(game, silver_marches.PRIVATE_CHAPTER, answers[felbarr.CLOSURE])
            act(game, 'quest spoor mara', 'Je hebt Mara gesproken')
        assert council.outcome(game.s) == expected
        if tag == 'pact':
            where = where | council.SOUTH_STATION
        assert council.stations(game.s) == where
        record = game.s['foundation'][council.DECISION]
        assert record['outcome_code'] == council.HISTORICAL_OUTCOMES[expected]
        edited = deepcopy(game.s)
        edited['foundation'][council.DECISION]['result'] = 'Editorial wording changed.'
        assert council.outcome(edited) == expected
        assert council.stations(edited) == where
        legacy = deepcopy(game.s)
        del legacy['foundation'][council.DECISION]['outcome_code']
        assert council.stations(legacy) == where

        snapshot = {
            council.RENEWED: 'zelfstandige partner',
            council.LIMITED: 'hulp bij aankomst',
            council.LOCAL: 'Elke plaats regelt hulp zelf',
        }[expected]
        public_table = act(game, 'atlas toestand', snapshot)
        assert 'Jelle' not in public_table and 'Mara' not in public_table
        collection = act(game, 'verzameling opvangkaart', expected, 'lege fles')
        assert 'Jelle' not in collection and 'Juna' not in collection
        assert ('Tess' in collection) == (tag == 'pact')
        act(game, 'verzameling route opvangkaart 99', 'staat niet op je kaart')
        for index, room in enumerate(where, 1):
            act(game, f'verzameling route opvangkaart {index}', game.room_name(room))
        if tag == 'later':
            walk(game, 'fd_ev_r00')
            act(game, 'routes', 'verzameling rit opvangkaart')
            act(game, 'verzameling rit opvangkaart', 'Silverymoon', '38 uur, 0 koperstukken')
            coins = purse.purse_value(game.s['foundation'])
            act(game, 'verzameling rit opvangkaart silverymoon', 'Betaald: 0 koperstukken')
            assert game.s['room'] == 'fd_sm_r00'
            assert purse.purse_value(game.s['foundation']) == coins
            assert game.s['foundation']['journeys'][-1]['kind'] == 'opvangrit'
            game = terminal.Game(tag)
            assert ride.AVAILABLE_AT in game.s['foundation']
            act(game, 'verzameling rit opvangkaart everlund', '168 speluren')
        walk(game, south.COURT)
        if south.COURT in where:
            act(game, 'kijk', 'kruik drinkwater')
            act(game, 'vul fles', 'Je vult je lege fles')
            assert game.s['wilderness']['water'] == 1
            game.s['wilderness']['thirst'] = 40      # PT1-6: no drinking at 0% thirst
            act(game, 'drink water')
        else:
            act(game, 'vul fles', 'geen water')
            assert game.s['wilderness']['water'] == 0
        walk(game, coast.WATERDEEP)
        for room in council.ALL_STATIONS:
            walk(game, room)
            if room in where:
                act(game, 'kijk', 'drinkwater klaar')
                act(game, 'vul fles', 'Je vult je lege fles')
                assert game.s['wilderness']['water'] == 1
                act(game, 'vul fles', 'nog gevuld')
                game.s['wilderness']['thirst'] = 40
                act(game, 'drink water')
                assert game.s['wilderness']['water'] == 0
            else:
                act(game, 'vul fles', 'geen water')
        walk(game, council.MARKET)
        act(game, 'kijk', expected)
        for room, response in aftercare.RESPONSES.items():
            walk(game, room)
            selected = {council.RENEWED: response.renewed, council.LIMITED: response.limited, council.LOCAL: response.local}[expected]
            assert 'Jelle' not in act(game, 'kijk', response.command)
            assert 'Jelle' not in act(game, response.command, selected)

        walk(game, city_authority.GARDEN)
        act(game, 'bekijk methrammar', 'halfelf')
        act(game, city_authority.TAERN, 'spreekt Taern voor onze stad')
        selected = {council.RENEWED: 'elk sein', council.LIMITED: 'beslist Sundabar zelf', council.LOCAL: 'onze eigen route'}[expected]
        act(game, city_authority.ROAD, selected)

        walk(game, felbarr.MARA_PATH)
        if alternative == 'ontmoeten':
            act(game, aftercare.MARA_VISIT, 'of een bezoek haar uitkomt')
            assert game.s['foundation'][aftercare.VISIT] == 'gevraagd'
            walk(game, felbarr.NURSE_ROOM)
            act(game, aftercare.HILDE, 'net na de middag')
            game = terminal.Game(tag)
            act(game, aftercare.HILDE, 'net na de middag')
            walk(game, felbarr.MARA_PATH)
            act(game, aftercare.MARA_VISIT, 'Dan ga ik er zelf heen')
            act(game, aftercare.MARA_VISIT, 'Ik ga er zelf heen')
            assert game.s['foundation'][aftercare.VISIT] == 'gepland'
            walk(game, felbarr.NURSE_ROOM)
            act(game, aftercare.HILDE, 'wat ze wilde weten')
            game = terminal.Game(tag)
            act(game, 'kijk', 'Twee gebruikte kopjes')
            assert game.s['foundation'][aftercare.VISIT] == 'afgerond'
        else:
            act(game, aftercare.MARA_VISIT, 'als Mara zelf vraagt')
            assert aftercare.VISIT not in game.s['foundation']
        assert len(game.s['foundation']['learning_evidence']) == len(silver_marches.STAGES) + (2 if tag == 'pact' else 0)
        assert purse.purse_value(game.s['foundation']) == (
            300 + sum(stage.reward for stage in silver_marches.STAGES) + (41 if tag == 'pact' else 0)
        )

print('PASS: all three full fresh-character paths, the optional southern contribution, location-specific water, public replies and the private visit after reload')
