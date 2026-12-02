"""Play both valid school schedules, then read the saved public notice."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from taalreiziger.quests import academy_cover as cover
from taalreiziger.engine import journey_planner
from taalreiziger.quests import quest_system
from taalreiziger import terminal


def run(game, command, *needles):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command)
    text = out.getvalue()
    for needle in needles:
        assert needle in text, (command, needle, text)
    return text


def walk(game, destination):
    path = journey_planner.find_route(game.s['room'], destination, terminal.ROOMS, terminal.LEGACY_AREAS,
                                     lambda a, b: quest_system.blocked_entry(game.s, a, b))
    assert path is not None
    for step in path:
        assert step.walking or step.curated
        run(game, step.command)


with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for split in (False, True):
        slot = 'split' if split else 'full'
        terminal.persist(slot, terminal.fresh())
        game = terminal.Game(slot)
        run(game, 'ga leerportaal waterdeep')
        walk(game, cover.SCHOOL)
        run(game, 'west', 'Hedendaagse oefensituatie', 'lesrooster')
        run(game, 'onderzoek het aangepast lesrooster', 'nog niet gepubliceerd')
        for chapter in cover.STAGES:
            walk(game, chapter.START)
            run(game, 'quest neem ' + chapter.KEY, chapter.TITLE)
            run(game, 'quest antwoord ' + chapter.answers[0], 'Lees eerst beide bronnen')
            for source in chapter.sources:
                walk(game, source.room or chapter.START)
                run(game, source.command, source.text)
            walk(game, chapter.START)
            answer = chapter.alternatives[0][0][-1] if split and chapter.alternatives else chapter.answers[0]
            if chapter is cover.STAGES[-1]:
                wrong = cover.FULL_ANSWERS[0] if split else cover.SPLIT_ANSWERS[0]
                run(game, 'quest antwoord ' + wrong, 'Die mededeling hoort bij de andere regeling')
            else:
                run(game, 'quest antwoord dinsdag 16.30-19.00', chapter.feedback)
            run(game, 'quest antwoord ' + answer, 'Gebruik quest inleveren')
            run(game, 'quest inleveren', format(chapter.reward_money, 'cijfer'))
            game = terminal.Game(slot)

        notice = cover.SPLIT_NOTICE if split else cover.FULL_NOTICE
        alternate = cover.FULL_NOTICE if split else cover.SPLIT_NOTICE
        with patch('builtins.input', return_value='Mijn persoonlijke schoolbericht'):
            text = run(game, 'quest schrijf', notice, 'Zelfcheck')
        assert alternate not in text
        walk(game, cover.DESK)
        assert alternate not in run(game, 'onderzoek het aangepast lesrooster', notice)
        assert 'Mijn persoonlijke schoolbericht' not in repr(terminal.load(slot))
        walk(game, 'fd_wd_knowledge_court')
        assert game.s['room'] == 'fd_wd_knowledge_court'

print('PASS: contemporary entrance, both valid rosters, branch-aware publication, drafts stay private and clear return')
