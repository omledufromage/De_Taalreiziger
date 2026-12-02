"""Use the four West74 items through ordinary terminal commands."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import magic_items as magic
from taalreiziger.quests import quest_system
from taalreiziger import terminal
from taalreiziger.engine.world_clock import advance_clock


def run(game, command, *expect):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    text = out.getvalue()
    for fragment in expect:
        assert fragment in text, (command, fragment, text)
    return text


def save_at(slot, room, foundation=None):
    save = terminal.fresh()
    save['room'] = room
    save['foundation'].update(foundation or {})
    terminal.persist(slot, save)
    return terminal.Game(slot)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    assert set(magic.AWARDS) <= quest_system.all_ids(terminal.ROOMS)
    locked = save_at('fresh', 'fd_wd_ext04')
    run(locked, 'gebruik mantel', 'nog niet')
    run(locked, 'draag ring', 'nog niet')

    game = save_at('ring', 'fd_case_ls_start', {'narrative_cases': {'verdwijning': {'complete': True}}})
    run(game, 'quest neem case:vrijspraak')
    run(game, 'draag de ring', 'Je draagt de ring')
    game = terminal.Game('ring')
    run(game, 'ga spoor vrijspraak 1')
    assert magic.CHIME not in run(game, 'praat aaf over de aankomst', 'kwamen we om halfdrie')
    run(game, 'onderzoek het passagiersregister')
    run(game, 'praat aaf over gegeven', 'Getuigenverklaring')
    run(game, 'ga onderzoeksloket')
    run(game, 'ga spoor vrijspraak 2')
    run(game, 'praat fer over de kade', magic.WATCH_LIE, magic.CHIME)
    run(game, 'praat fer over zijn waarneming', 'lees beide documenten')
    run(game, 'onderzoek het incidentverslag')
    run(game, 'praat fer over zijn waarneming', 'ik zag Daan helemaal niet')
    assert not game.s['foundation']['learning_evidence']
    run(game, 'quest antwoord 14:00', 'stel beide getuigen')
    run(game, 'praat fer over tijd', 'Getuigenverklaring genoteerd (2/2)')
    run(game, 'quest antwoord 14:00')
    run(game, 'quest antwoord 14:10-14:20')
    run(game, 'quest antwoord niet verenigbaar', 'Drie feiten gecontroleerd')
    run(game, 'quest conclusie alibi passagiersregister', 'Onderbouwde keuze')
    run(game, 'ga onderzoeksloket')
    run(game, 'quest inleveren', '46 koperstukken')
    run(game, 'doe ring af')
    run(game, 'ga spoor vrijspraak 2')
    assert magic.CHIME not in run(game, 'praat fer over de kade', magic.WATCH_LIE)

    game = save_at('cloak', 'fd_wd_ext04', {'delivery_correction': {'complete': True},
                                           'dock_permit:sequence': {'complete': True}})
    run(game, 'gebruik mantel', 'Neem eerst')
    run(game, 'quest neem dock_permit:lobby')
    assert magic.CLOAK_END not in run(game, 'draag mantel')
    before = game.s['room']
    run(game, 'gebruik de mantel', magic.CLOAK_END, 'Bron genoteerd')
    assert game.s['room'] == before
    assert not any('invisib' in key for key in game.s['foundation'])
    assert 'Bron genoteerd' not in run(game, 'gebruik mantel', magic.CLOAK_END)
    assert not game.s['foundation']['learning_evidence']
    run(game, 'quest antwoord voorwaardelijk overleg', 'Lees eerst beide bronnen')
    run(game, 'oost')
    assert magic.CLOAK_END not in run(game, 'gebruik mantel')
    run(game, 'onderzoek de notitie van jalester', 'niet bekrachtigd')
    run(game, 'west')
    game = terminal.Game('cloak')
    run(game, 'quest antwoord voorwaardelijk goedkeuring', 'Welk woord')
    run(game, 'quest antwoord voorwaardelijk overleg', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '31 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['mantel']

    game = save_at('lens', 'witness_yt_desk', {'silverymoon_archive': {'complete': True},
                                              'witness:missed': {'complete': True}})
    run(game, 'quest neem witness:copies')
    run(game, 'onderzoek het verzendboek', '231')
    run(game, 'oost')
    run(game, 'gebruik lens', 'De zaal komt vrij', 'Haar verklaring', 'Bron genoteerd')
    game = terminal.Game('lens')
    run(game, 'quest journaal', 'De zaal komt vrij')
    run(game, 'west')
    run(game, 'quest antwoord zaal verklaring', 'Lees eerst alle bronnen')
    run(game, 'noord')
    run(game, 'onderzoek de ontvangstbevestiging', 'Everlund')
    run(game, 'zuid')
    run(game, 'quest antwoord verklaring zaal', 'Een nummer hoort bij een zaal')
    run(game, 'quest antwoord zaal verklaring', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '22 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['lens']

    game = save_at('amulet', magic.PORTER_ROOM, {'narrative_cases': {'karavaan': {'complete': True}},
                                               'adbar_iron_door:shift': {'complete': True}})
    run(game, 'quest neem adbar_iron_door:witness')
    run(game, 'praat de bode over het gerucht', 'Ga eerst naar de eetzaal')
    run(game, 'onderzoek het advies van drorn', 'drie tikken')
    run(game, 'zuid')
    game.s['worldClock']['minute'] = 19 * 60
    run(game, 'gebruik amulet', 'blijft koud')
    run(game, 'wacht 12')
    run(game, 'gebruik amulet', 'wordt warm', 'ten noorden')
    run(game, 'noord')
    game = terminal.Game('amulet')
    run(game, 'praat de bode over het gerucht', 'Volgens mijn buur', 'Bron genoteerd')
    run(game, 'quest antwoord elke afgesproken teken', 'rechtstreeks')
    run(game, 'quest antwoord elke oorzaak onbekend', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '26 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['amulet']

print('PASS: earned clues, deliberately false and mistaken statements, bounded cloak, scheduled porter and persisted alternate text')
