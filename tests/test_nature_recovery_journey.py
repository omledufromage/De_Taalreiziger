"""S4: one saved journey from Daggerford conservation to Neverwinter repairs."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import quest_system
from taalreiziger.quests import rebuilding_yard
from taalreiziger import terminal


def command(game, action, phrase=None, room=None):
    out = StringIO()
    with redirect_stdout(out):
        assert game.run(action)
    result = out.getvalue()
    if phrase:
        assert phrase in result, (action, result)
        print('> ' + action)
        print(next(line for line in result.splitlines() if phrase in line))
    if room:
        assert game.s['room'] == room, (action, result)


def coins(game):
    return purse.purse_value(game.s['foundation'])


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    state = terminal.fresh()
    state['room'] = 'fd_df_stop'
    terminal.persist('nature', state)
    game = terminal.Game('nature')
    starting_coins = coins(game)

    command(game, 'west', room='fd_df_gate')
    command(game, 'west', room='fd_df_inn')
    command(game, 'ga onderzoek kruid', room='fd_case_df_start')
    command(game, 'quest neem', 'Een zeldzame plant voor de genezer [A2]')
    command(game, 'quest antwoord wit', 'Lees eerst beide documenten')
    command(game, 'ga spoor kruid 1', room='fd_case_df_wood')
    command(game, 'onderzoek het natuurbord', 'Pluk hier GEEN bloemen')
    command(game, 'praat Noor over bescherming', 'Getuigenverklaring genoteerd (1/2)')
    command(game, 'neem stek', 'Vraag alleen na volledige controle')
    command(game, 'ga spreekkamer', room='fd_case_df_start')
    command(game, 'ga spoor kruid 2', room='fd_case_df_garden')
    command(game, 'onderzoek het teeltregister', 'gekweekte stekken mogen')
    command(game, 'praat Bram over toestemming', 'Getuigenverklaring genoteerd (2/2)')
    command(game, 'neem stek', 'Vraag alleen na volledige controle')
    assert not game.s['foundation']['narrative_cases']['kruid'].get('sample')
    command(game, 'quest antwoord geel', 'Dit antwoord volgt niet uit de bronnen')
    command(game, 'quest antwoord Witte!')
    command(game, 'quest antwoord Nee, dat mag niet.')
    command(game, 'quest antwoord uit bak A', 'Drie feiten gecontroleerd')
    command(game, 'quest conclusie wilde plant natuurbord', 'klopt nog niet')
    command(game, 'quest conclusie gekweekte stek teeltregister', 'Onderbouwde keuze genoteerd')
    command(game, 'neem stek', 'Bram geeft met toestemming één gekweekte stek')
    command(game, 'neem stek', 'Je bewaart de gekweekte stek al')
    game = terminal.Game('nature')
    assert game.s['foundation']['narrative_cases']['kruid']['sample']
    command(game, 'ga spreekkamer', room='fd_case_df_start')
    command(game, 'quest inleveren', 'Beloning: 34 koperstukken')
    command(game, 'quest inleveren')
    assert coins(game) == starting_coins + 34
    assert quest_system.done(game.s, 'case:kruid')
    command(game, 'ga herberg', room='fd_df_inn')
    command(game, 'oost', room='fd_df_gate')
    command(game, 'oost', room='fd_df_stop')

    command(game, 'reisplan Neverwinter', 'ga handelsweg naar waterdeep')
    command(game, 'reis Waterdeep gewone', 'Betaald: 35 koperstukken', 'fd_wd_stop')
    command(game, 'oost', room='fd_wd_quay')
    command(game, 'zuid', room='fd_wd_ext00')
    command(game, 'reis Neverwinter boot', 'Betaald: 38 koperstukken', 'fd_nw_ext01')
    game = terminal.Game('nature')
    assert game.s['room'] == 'fd_nw_ext01'
    conservation = game.s['foundation']['narrative_cases']['kruid']
    assert conservation['sample_delivered'] and not conservation['sample']
    command(game, 'west', room='fd_nw_ext00')
    command(game, 'noord', room='fd_nw_guild')

    command(game, 'ga onderzoek overstroming', room='fd_case_nw_start')
    command(game, 'quest neem', 'Herstel na de storm [B1]')
    command(game, 'ga spoor overstroming 1', room='fd_case_nw_bridge')
    command(game, 'onderzoek het veiligheidsbericht', 'Niemand mag oversteken')
    command(game, 'ga over de brug', 'Die uitgang bestaat hier niet', 'fd_case_nw_bridge')
    command(game, 'praat Tessa over veiligheid', 'Getuigenverklaring genoteerd (1/2)')
    command(game, 'ga coördinatiepunt', room='fd_case_nw_start')
    command(game, 'ga spoor overstroming 2', room='fd_case_nw_shelter')
    command(game, 'onderzoek het hulpverleningsbericht', 'dringend drinkwater en dekens')
    command(game, 'praat Jens over hulp', 'Getuigenverklaring genoteerd (2/2)')
    command(game, 'quest antwoord ja', 'Dit antwoord volgt niet uit de bronnen')
    command(game, 'quest antwoord niet oversteken')
    command(game, 'quest antwoord via de hoge weg')
    command(game, 'quest antwoord dekens en drinkwater', 'Drie feiten gecontroleerd')
    command(game, 'quest conclusie brug veiligheidsbericht', 'klopt nog niet')
    command(game, 'quest conclusie hoge weg veiligheidsbericht', 'Onderbouwde keuze genoteerd')
    command(game, 'ga coördinatiepunt', room='fd_case_nw_start')
    command(game, 'quest inleveren', 'Evi stuurt het team langs de hoge weg')
    command(game, 'quest inleveren')
    assert coins(game) == starting_coins + 34 - 35 - 38 + 44
    command(game, 'ga noordelijke werkpost', room='fd_nw_guild')

    command(game, 'zuid', room='fd_nw_ext00')
    command(game, 'oost', room='fd_nw_ext01')
    command(game, 'oost', room='fd_nw_ext02')
    command(game, 'oost', room='fd_nw_ext03')
    command(game, 'zuid', room=rebuilding_yard.START)
    command(game, 'quest neem', rebuilding_yard.TITLE)
    command(game, 'oost', room=rebuilding_yard.STORE)
    command(game, 'onderzoek de voorraadkaart', 'drie droge planken')
    command(game, 'oost', room='fd_nw_joiners_bench')
    command(game, 'zuid', room='fd_nw_rebuild_noticeboard')
    command(game, 'oost', room=rebuilding_yard.REQUESTS)
    command(game, 'onderzoek de bewonersbrief', 'Een doek houdt de voorraad voorlopig droog')
    command(game, 'oost', room='fd_nw_upper_path')
    command(game, 'noord', room=rebuilding_yard.SCHEDULE)
    command(game, 'onderzoek het werkrooster', 'één ploeg')
    for _ in range(4):
        command(game, 'west')
    assert game.s['room'] == rebuilding_yard.START
    command(game, 'quest kies luik drie voorraad', 'Bekijk hoeveel droge planken')
    command(game, 'quest kies luik twee voorraad', 'Voorstel:')
    command(game, 'quest inleveren', 'Werkbon bevestigd')
    game = terminal.Game('nature')
    command(game, 'onderzoek de werkbon', 'Het luik staat vandaag op het rooster')
    assert coins(game) == starting_coins + 34 - 35 - 38 + 44 + 25
    assert quest_system.done(game.s, 'case:kruid')
    assert quest_system.done(game.s, 'case:overstroming')
    assert quest_system.done(game.s, rebuilding_yard.KEY)
    assert [entry['task'] for entry in game.s['foundation']['learning_evidence']] == [
        'case_kruid', 'case_overstroming', rebuilding_yard.KEY,
    ]

print('PASS: S4 conservation, ferry crossing, flood warnings and saved repair priorities')
