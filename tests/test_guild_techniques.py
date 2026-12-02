"""Use each learned craft in a separate, playable activity."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.engine import purse
from taalreiziger.quests import guild_techniques as skill
from taalreiziger.engine import magic_items
from taalreiziger.quests import routebook_quest
from taalreiziger import terminal
from taalreiziger.quests import witness_quest


def run(game, action, *fragments):
    with redirect_stdout(StringIO()) as out:
        assert game.run(action), action
    text = out.getvalue()
    for fragment in fragments:
        assert fragment in text, (action, fragment, text)
    return text


def start(name, room, earned=None):
    save = terminal.fresh()
    save['room'] = room
    save['foundation'].update(earned or {})
    terminal.persist(name, save)
    return terminal.Game(name)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    game = start('courier', skill.CASE_ROOM, {'routebook:field': {'complete': True}})
    run(game, 'gebruik verzendkoker', 'Maak eerst')
    game.s['foundation'][skill.COURIER] = {'complete': True}
    run(game, 'gebruik verzendkoker', 'bij Een korte tekst')
    run(game, 'quest neem routebook:copying', 'Opdracht aanvaard')
    run(game, 'gebruik verzendkoker', skill.DRY_COPY, 'Bron genoteerd')
    assert 'Bron genoteerd' not in run(game, 'gebruik verzendkoker')
    game = terminal.Game('courier')
    run(game, 'quest journaal', skill.DRY_COPY)
    run(game, 'quest antwoord proef verspreid', 'Lees eerst alle bronnen')
    run(game, 'onderzoek de zetinstructie')
    run(game, 'oost')
    run(game, 'onderzoek de proefdruk')
    run(game, 'west')
    run(game, 'quest antwoord proef verspreid', 'Gebruik quest inleveren')
    run(game, 'quest inleveren', '27 koperstukken')
    assert game.s['foundation']['learning_evidence'][-1]['hulpmiddelen'] == ['verzendkoker']

    game = start('merchant', 'fd_wd_market', {skill.MERCHANT: {'complete': True}})
    run(game, 'maak reispakket 2 water 1 brood', 'voorraad blijft zoals hij was')
    run(game, 'maak reispakket', 'twee porties drinkwater en één brood')
    run(game, 'koop water', '2 koperstukken')
    run(game, 'koop water', '2 koperstukken')
    run(game, 'koop brood', '8 koperstukken')
    before = purse.purse_value(game.s['foundation'])
    run(game, 'maak reispakket 2 water 2 brood', 'gebruikt twee porties')
    assert game.s['wilderness']['water'] == 2 and game.s['foundation']['goods']['brood'] == 1
    run(game, 'maak reispakket twee water één brood', 'eigen voorraad')
    run(game, 'maak reispakket 2 water 1 brood', 'al een reispakket')
    game = terminal.Game('merchant')
    run(game, 'inventaris', 'één klaar reispakket')
    assert game.s['wilderness']['water'] == 0 and game.s['foundation']['goods']['brood'] == 0
    assert 'water' not in game.s['foundation']['goods']
    game.s['wilderness'].update(hunger=70, thirst=90)
    run(game, 'noord')
    run(game, 'gebruik reispakket', 'Je eet het brood')
    assert game.s['wilderness']['hunger'] == 35 and game.s['wilderness']['thirst'] == 10
    assert purse.purse_value(game.s['foundation']) == before
    run(game, 'gebruik reispakket', 'geen reispakket')

    game = start('scholar', 'witness_yt_desk', {
        skill.SCHOLAR: {'complete': True},
        'witness:missed': {'complete': True},
        'silverymoon_archive': {'complete': True},
    })
    run(game, 'quest neem witness:copies', 'Opdracht aanvaard')
    run(game, 'notities', 'notitieboek is leeg')
    run(game, 'noteer bron 2', 'Lees de bron ter plaatse')
    run(game, 'oost')
    run(game, 'gebruik lens', 'Bron genoteerd')
    row = game.s['foundation']['witness:copies']
    # Simulate the exact key layout used in West74–80 saves.
    row['magic_sources'] = row.pop('alternative_sources')
    game.save()
    game = terminal.Game('scholar')
    run(game, 'west')
    run(game, 'noteer bron 2', 'Afschrift bewaard')
    run(game, 'noteer bron 2', 'staat al')
    run(game, 'notities', witness_quest.STAGES[1].TITLE)
    assert not game.s['foundation']['learning_evidence']
    game = terminal.Game('scholar')
    run(game, 'notities 1', magic_items.LENS_SCENE.text)
    run(game, 'wis notitie 1', 'Je wist')
    run(game, 'notities', 'notitieboek is leeg')

    field = routebook_quest.STAGES[1]
    for route, (_, source, _) in routebook_quest.FIELD.items():
        game = start(route, field.START, {
            skill.SCHOLAR: {'complete': True},
            routebook_quest.STAGES[0].KEY: {'complete': True},
        })
        run(game, 'quest neem ' + field.KEY, 'Opdracht aanvaard')
        run(game, 'noteer bron 3', 'Kies een bronnummer')
        run(game, 'onderzoek het veldformulier')
        run(game, 'oost')
        run(game, 'onderzoek de tweesprongkaart')
        run(game, 'west')
        run(game, 'quest spoor ' + route, source.command)
        run(game, 'quest route bron', '3. ' + source.command)
        run(game, 'noteer bron 3', 'Lees de bron ter plaatse')
        game.s['room'] = source.room
        run(game, source.command, source.text)
        run(game, 'noteer bron 3', 'Afschrift bewaard')
        assert not field.state(game.s).get('checked')
        game = terminal.Game(route)
        run(game, 'notities 1', source.text)

print('PASS: portable craft uses, legacy alternate sources, routebook notes for either branch and persistence')
