"""Check class coverage and complete an optional repair and negotiated hand-in."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.engine import advancement
from taalreiziger.engine import class_actions
from taalreiziger.quests import dock_cart
from taalreiziger.quests import quest_system
from taalreiziger.quests import silverymoon_music
from taalreiziger import terminal


def command(game, *commands):
    out = StringIO()
    with redirect_stdout(out):
        for entry in commands:
            assert game.run(entry)
    return out.getvalue()


def start(room, role, quest, slot):
    save = terminal.fresh()
    save['room'] = room
    save['profile']['specialisation'] = role
    save['acceptedQuests'] = [quest] if quest else []
    save['trackedQuest'] = quest
    terminal.persist(slot, save)
    return terminal.Game(slot)


with TemporaryDirectory() as folder, patch.multiple(
    terminal, SAVES=Path(folder), BACKUPS=Path(folder) / 'backups',
):
    assert len({entry.quest for entry in class_actions.ACTIONS}) == 9
    assert len({entry.key for entry in class_actions.ACTIONS}) == 10
    for role in class_actions.LABELS:
        actions = [a for a in class_actions.ACTIONS if a.role == role]
        assert len({a.quest for a in actions}) == 2
        assert sorted(a.reward for a in actions) == [0, 8]
    for a in class_actions.ACTIONS:
        assert a.quest in quest_system.all_ids(terminal.ROOMS), a.quest
        game = start(a.room, a.role, a.quest, 'preview')
        assert a.key in command(game, 'kijk', 'klasse')
        choice, reason = a.answers
        assert 'Lees eerst' in command(game, f'klasse {a.key} {choice[0]} | {reason[0]}')
        assert 'Onderbouw eerst' in command(game, f'klasse voorbeeld {a.key}')
        assert all(source in command(game, f'klasse {a.key}') for source in a.sources)
        assert 'Geef twee delen' in command(game, f'klasse {a.key} {choice[0]}')
        assert a.hint in command(game, f'klasse {a.key} {choice[0]} | onbekend antwoord')
        assert a.hint in command(game, f'klasse {a.key} {reason[0]} | {choice[0]}')
        assert 'Voorstel genoteerd' in command(game, f'klasse {a.key} {choice[-1]} | {reason[-1]}')
        assert a.writing in command(game, f'klasse oefen {a.key}')
        assert a.model in command(game, f'klasse voorbeeld {a.key}')
        assert purse.purse_value(game.s['foundation']) == 300
        assert game.s['class_actions'][a.key] == 'vergeleken'
        assert not game.s['foundation']['learning_evidence']

    game = start(dock_cart.START, 'geleerde', None, 'dock')
    assert advancement.active_classes(game.s) == ['onderzoeker']
    assert '5' not in command(game, 'specialisatie').splitlines()[1]
    assert 'niet beschikbaar' in command(game, 'klasse wachttijd')
    game.s['profile']['specialisation'] = 'handelaar'
    assert advancement.active_classes(game.s) == ['onderhandelaar']
    assert 'niet beschikbaar' in command(game, 'klasse wachttijd')
    assert 'Je klasse kan hier iets toevoegen' in command(game, 'quest neem')
    command(game, 'klasse wachttijd', 'klasse wachttijd 10 minuten wachten zonder toeslag | voor vertrek op de bon')
    command(game, 'oost', 'onderzoek werkbrief', 'west', 'zuid', 'onderzoek offertes', 'noord')
    command(game, 'quest voorstel bezorgen 17 half twaalf')
    assert 'Extra beloning: 8' in command(game, 'quest inleveren')
    game = terminal.Game('dock')
    assert 'zonder toeslag' in command(game, 'onderzoek de verhuurbon')
    assert 'Extra beloning' not in command(game, 'quest inleveren')
    assert purse.purse_value(game.s['foundation']) == 300 + dock_cart.REWARD + 8
    assert command(game, 'klasse balans').count('2 opdrachten.') == 5

    loan, repair = silverymoon_music.STAGES
    game = start(repair.START, 'bemiddelaar', None, 'violin')
    loan.state(game.s)['complete'] = True
    quest_system.LOCAL_QUESTS[advancement.BROOCH].state(game.s)['complete'] = True
    command(game, 'speld ambachtsmens', 'quest neem ' + repair.TITLE, 'praat nela over de snaar', 'zuid')
    assert 'viool' in command(game, 'klasse')
    command(game, 'onderzoek werkplaatsafspraken', 'klasse viool', 'klasse viool stemknop vervangen | de snaar is heel en de knop draait terug', 'noord')
    command(game, 'quest antwoord werkplaats losse stemknop')
    assert 'Extra beloning: 8' in command(game, 'quest inleveren')
    assert 'terug in het uitleenrek' in command(game, 'onderzoek de terugbrengkaart')
    assert purse.purse_value(game.s['foundation']) == 300 + repair.reward + 8
    game = terminal.Game('violin')
    assert 'Voorbeeld voor zelfcontrole' in command(game, 'klasse voorbeeld viool')
    evidence = [i for i in game.s['foundation']['learning_evidence'] if i['task'] == 'klasse:viool']
    assert len(evidence) == 1 and 'twee bronnen' in evidence[0]['result']

    # An already prepared West26 action still resolves, with evidence labelled accordingly.
    game = start(dock_cart.START, 'onderhandelaar', dock_cart.KEY, 'old-dock')
    game.s['class_actions'] = {'wachttijd': 'voorbereid'}
    command(game, 'klasse wachttijd', 'oost', 'onderzoek werkbrief', 'west', 'zuid', 'onderzoek offertes', 'noord')
    command(game, 'quest voorstel bezorgen 17 half twaalf', 'quest inleveren')
    evidence = [i for i in game.s['foundation']['learning_evidence'] if i['task'] == 'klasse:wachttijd']
    assert len(evidence) == 1 and 'eerdere versie' in evidence[0]['result']

print('PASS: ten options, each interpretation, minimum scope, receipt and violin effects, dual class compatibility and one-time awards')
