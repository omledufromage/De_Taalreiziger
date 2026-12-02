"""Qualify in each trade and reach its commission without editing progress or XP."""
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
from taalreiziger.quests import archive_editing
from taalreiziger.quests import courier_round
from taalreiziger.quests import exhibition_loan
from taalreiziger.quests import felbarr_memorial
from taalreiziger.quests import guild_work
from taalreiziger.quests import harbor_order
from taalreiziger.engine import journey_planner
from taalreiziger.engine import journey_progress
from taalreiziger.quests import market_allocation
from taalreiziger.quests import museum_counts
from taalreiziger.quests import quest_system
from taalreiziger.quests import routebook_quest
from taalreiziger.quests import stable_hire
from taalreiziger import terminal
from taalreiziger.quests import workshop_chain
from taalreiziger.engine.professions import GUILD_BOARD, JOBS


def act(game, command, expected=''):
    with redirect_stdout(StringIO()) as out:
        assert game.run(command), command
    assert expected in out.getvalue(), (command, expected, out.getvalue())


def walk(game, target):
    legs = journey_planner.find_route(
        game.s['room'], target, terminal.ROOMS, terminal.LEGACY_AREAS,
        lambda a, b: quest_system.blocked_entry(game.s, a, b), save=game.s,
    )
    assert legs is not None
    for leg in legs:
        assert leg.walking and leg.price == 0
        act(game, leg.command)
        assert game.s['room'] == leg.destination


def start(game, key, room):
    walk(game, room)
    act(game, 'quest neem ' + key, 'Opdracht aanvaard')


def hand_in(game, key):
    act(game, 'quest inleveren')
    assert quest_system.done(game.s, key), key


def play_stage(game, stage, answer=None, *, before_answer=None):
    start(game, stage.KEY, stage.START)
    for source in stage.sources:
        walk(game, source.room or stage.START)
        act(game, source.command, source.text)
    walk(game, stage.START)
    if before_answer:
        before_answer(game)
    act(game, ('quest maak ' if getattr(stage, 'craft', '') else 'quest antwoord ') + (answer or stage.answers[0]),
        'Gebruik quest inleveren')
    hand_in(game, stage.KEY)


def play_courier(game):
    start(game, courier_round.KEY, courier_round.START)
    act(game, 'quest kies brief', 'geeft je de zending')
    walk(game, courier_round.DESK)
    act(game, 'praat lotte over bezorging', 'Gesloten post')
    act(game, 'quest bezorg persoonlijk')
    walk(game, courier_round.START)
    hand_in(game, courier_round.KEY)
    for chapter in stable_hire.STAGES:
        play_stage(game, chapter)

    def confirm_coastal_field(game):
        field = routebook_quest.FIELD['kust'][1]
        act(game, 'quest spoor kust', field.location)
        walk(game, field.room)
        act(game, field.command, field.text)
        walk(game, 'routebook_wd_field')

    for chapter in routebook_quest.STAGES:
        play_stage(game, chapter, before_answer=confirm_coastal_field if isinstance(chapter, routebook_quest.FieldChapter) else None)


def play_merchant(game):
    for chapter in market_allocation.STAGES:
        play_stage(game, chapter)
    start(game, harbor_order.KEY, harbor_order.START)
    walk(game, harbor_order.QUAY)
    act(game, 'onderzoek het bestelbriefje')
    walk(game, 'fd_bg_r04')
    act(game, 'onderzoek de prijslijst')
    walk(game, harbor_order.START)
    act(game, 'quest bestel balie 2 katoenen doeken 12', 'neemt je raming over')
    walk(game, 'fd_bg_r04')
    act(game, 'koop katoenen doek', 'Gekocht')
    act(game, 'koop katoenen doek', 'Gekocht')
    walk(game, harbor_order.QUAY)
    hand_in(game, harbor_order.KEY)

    # One additional merchant experience point from existing ordinary craft work.
    play_stage(game, workshop_chain.STAGES[0])
    for chapter in exhibition_loan.STAGES:
        answer = None
        if isinstance(chapter, exhibition_loan.LoanDependent):
            answer = chapter.updates[exhibition_loan.ORIGINAL][1][0]
        play_stage(game, chapter, answer)


def play_scholar(game):
    start(game, museum_counts.KEY, museum_counts.START)
    act(game, 'onderzoek de grafiek', '80 bezoeken')
    walk(game, museum_counts.GALLERY)
    act(game, 'praat ivo over telling', 'tellen opnieuw mee')
    walk(game, museum_counts.START)
    act(game, 'quest duid bezoeken twintig', 'Voorstel')
    hand_in(game, museum_counts.KEY)
    start(game, archive_editing.KEY, archive_editing.START)
    for room, (_, fixture, text) in archive_editing.SOURCES.items():
        walk(game, room)
        act(game, 'onderzoek ' + fixture, text)
    walk(game, archive_editing.START)
    act(game, 'quest redigeer kaart verslag juli')
    hand_in(game, archive_editing.KEY)
    for chapter in felbarr_memorial.STAGES:
        play_stage(game, chapter)


WALKTHROUGHS = {'koerier': play_courier, 'handelaar': play_merchant, 'geleerde': play_scholar}

with TemporaryDirectory() as tmp, patch.multiple(
    terminal, SAVES=Path(tmp), BACKUPS=Path(tmp) / 'backups',
):
    for role, play in WALKTHROUGHS.items():
        terminal.persist(role, terminal.fresh())
        game = terminal.Game(role)
        act(game, 'ga leerportaal waterdeep')
        walk(game, 'fd_wd_guild')
        act(game, 'beroep ' + role, 'betaalde opleiding')
        for exercise in JOBS[role]:
            act(game, 'werk', exercise['text'])
            act(game, 'werk antwoord ' + exercise['answers'][0], 'Correct begrepen')
        assert game.s['foundation']['profession_xp'][role] == 3
        assert role in game.s['foundation']['career']['qualified']
        first, advanced = GUILD_BOARD[role]
        act(game, 'werk kies', first['title'])
        act(game, 'werk kies ' + first['id'], '25 koperstukken')
        act(game, 'werk antwoord ' + first['answers'][0], '25 koperstukken')
        starter, craft, commission = guild_work.TRACKS[role].STAGES
        play_stage(game, starter)
        play(game)
        assert journey_progress.recognized(game.s, role), role
        assert game.s['foundation']['profession_xp'][role] >= 8
        game = terminal.Game(role)
        act(game, 'personage', 'erkend ' + role)
        play_stage(game, craft)
        act(game, 'inventaris', craft.craft)
        play_stage(game, commission)
        game = terminal.Game(role)
        act(game, 'loopbaan vakwerk', commission.TITLE + ' — afgerond')
        assert len(game.s['foundation']['journeys']) == 0
        assert purse.purse_value(game.s['foundation']) >= 300
        walk(game, 'fd_wd_guild')
        act(game, 'werk kies ' + advanced['id'], '30 koperstukken')
        act(game, 'werk antwoord ' + advanced['answers'][0], '30 koperstukken')
        print(f'PASS fresh {role}: paid training, two ranked shifts, earned XP and recognition, craft, commission and reload')
