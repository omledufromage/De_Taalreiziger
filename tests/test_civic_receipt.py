"""Complete both practice channels and verify the studio’s separate map layer."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import civic_receipt as quest
from taalreiziger.engine import foundation
from taalreiziger.engine import geography
from taalreiziger.engine import journey_planner
from taalreiziger import terminal


def run(game, action, substring):
    with redirect_stdout(StringIO()) as output:
        assert game.run(action), action
    text = output.getvalue()
    assert substring in text, (action, text)
    return text


rooms, legacy = terminal.ROOMS, terminal.LEGACY_AREAS
studio, house = 'fd_wd_modern_studio', 'fd_wd_language_hall'
assert geography.exit_medium(house, 'zuid', studio, legacy, rooms) == 'curated'
assert geography.exit_medium(studio, 'noord', house, legacy, rooms) == 'curated'
physical = geography.reachable('fd_wd_gate', rooms, legacy, foundation.travel_services)
practice = {rid for rid, room in rooms.items() if room.get('learning_context') == 'modern_practice'}
assert len(practice) == 25 and not practice.intersection(physical)
for goal in (quest.ENTRY, 'fd_wd_school_desk', 'housing_book'):
    path = journey_planner.find_route('fd_wd_gate', goal, rooms, legacy, lambda _a, _b: False)
    edge, = (step for step in path if step.curated)
    assert edge.destination == studio and edge.minutes == 0 and edge.price == 0
physical_path = journey_planner.find_route('fd_wd_gate', 'fd_sm_r00', rooms, legacy, lambda _a, _b: False)
assert not any(step.curated for step in physical_path)

entry, channel, status = quest.STAGES
with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for slot, choice, selection, own, other, result, model in (
        ('online', 'oefenportaal f14', quest.PORTAL, quest.PORTAL_REPLIES, quest.COUNTER_REPLIES,
         quest.PORTAL_RECORD, 'bevestigt het portaal'),
        ('counter', 'documentenloket f14', quest.COUNTER, quest.COUNTER_REPLIES, quest.PORTAL_REPLIES,
         quest.COUNTER_RECORD, 'heeft je stuk bij dossier F14 gevoegd'),
    ):
        save = terminal.fresh()
        save['room'] = house
        save['foundation']['purse'] = purse.from_legacy(0)
        terminal.persist(slot, save)
        game = terminal.Game(slot)
        run(game, 'kaart', 'De Belgische oefenstudio [leerdoorgang]')
        before = deepcopy(game.s)
        run(game, 'quest route ' + quest.TITLE, 'Leerdoorgang: zuid')
        assert game.s == before == terminal.load(slot)
        run(game, 'z', 'Hedendaagse oefensituatie')
        assert game.s['worldClock'] == before['worldClock']
        run(game, 'o', 'Het oefenloket voor afspraken')
        run(game, 'o', 'De tafel voor de oefenagenda')
        run(game, 'o', 'Het oefenonthaal van de fictieve gemeente')
        run(game, 'quest neem', entry.TITLE)
        run(game, 'bekijk noor', 'groene regenjas')
        run(game, 'praat noor over haar dossier', 'kenmerk F14')
        run(game, 'quest antwoord aanvulling f14', 'Lees eerst beide bronnen')
        run(game, 'n', 'De agendawand')
        run(game, 'onderzoek de afsprakenlijst', 'een bestaand dossier')
        run(game, 'z', 'Het oefenonthaal')
        run(game, 'quest antwoord aanvraag f14', entry.feedback)
        run(game, 'quest antwoord aanvulling kenmerk f14', entry.result)
        run(game, 'quest inleveren', entry.result)
        run(game, 'o', 'Het oefenloket voor indiening')
        run(game, 'quest neem', channel.TITLE)
        run(game, 'bekijk ilse', 'donkerblauwe badge')
        run(game, 'praat ilse over indienen', 'opladen in het oefenportaal')
        run(game, 'n', 'De leestafel naast het indienloket')
        run(game, 'onderzoek indienwijzer', 'algemene adres')
        game = terminal.Game(slot)
        run(game, 'z', 'Het oefenloket voor indiening')
        run(game, 'quest antwoord e-mail f14', channel.feedback)
        run(game, 'quest antwoord portaal f41', channel.feedback)
        run(game, 'quest antwoord ' + choice, selection)
        run(game, 'quest inleveren', selection)
        run(game, 'o', 'De leestafel voor ontvangstbewijzen')
        run(game, 'quest neem', status.TITLE)
        received = run(game, 'onderzoek ontvangstbewijs', status.updates[selection][0])
        assert all(detail[0] not in received for key, detail in status.updates.items() if key != selection)
        run(game, 'n', 'De documentennis')
        run(game, 'onderzoek de statuswijzer', 'afzonderlijke beslissing')
        run(game, 'z', 'De leestafel voor ontvangstbewijzen')
        run(game, 'quest antwoord ' + other[0], status.wrong_branch_feedback)
        run(game, 'quest antwoord portaal goedgekeurd', status.feedback)
        run(game, 'quest antwoord ' + own[1], result)
        before = deepcopy(game.s)
        with patch('builtins.input', return_value='Mijn oefenbericht.'):
            run(game, 'quest schrijf', model)
        assert terminal.load(slot) == game.s == before
        run(game, 'quest inleveren', result)
        game = terminal.Game(slot)
        run(game, 'quest inleveren', result)
        run(game, 'o', 'Het bord voor afsluitende oefennotities')
        run(game, 'onderzoek de oefennotitie', result)
        run(game, 'z', 'De doorgang naar de schooloefening')
        run(game, 'w', 'Het schoolbericht')
        run(game, 'w', 'De schoolbalie')
        run(game, 'n', 'De Belgische oefenstudio')
        before_exit = deepcopy(game.s['worldClock'])
        run(game, 'n', 'Het Huis van de Taal')
        assert game.s['worldClock'] == before_exit
        assert len(game.s['foundation']['learning_evidence']) == 3
        assert not game.s['foundation']['journeys']
        assert purse.purse_value(game.s['foundation']) == sum(step.reward for step in quest.STAGES)
        print(f'PASS: {slot}, exact fictional acknowledgement, private practice and curated map return')
