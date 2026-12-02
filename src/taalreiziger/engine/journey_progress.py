"""Career recommendations earned by completing existing Dutch assignments."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from copy import deepcopy
from dataclasses import dataclass

from taalreiziger.quests import exhibition_loan
from taalreiziger.quests import felbarr_memorial
from taalreiziger.quests import routebook_quest


@dataclass(frozen=True)
class Track:
    assignments: tuple[str, str]
    arc: object
    recommendation: str


TRACKS = {
    'koerier': Track(
        ('work:waterdeep_courier', 'stable_hire:return'), routebook_quest,
        CONTENT.text('tracks_koerier'),
    ),
    'handelaar': Track(
        ('market_allocation:plan', 'trade:baldurs_gate'), exhibition_loan,
        CONTENT.text('tracks_handelaar'),
    ),
    'geleerde': Track(
        ('research:waterdeep_counts', 'archive:silverymoon'), felbarr_memorial,
        CONTENT.text('tracks_geleerde'),
    ),
}


def recognized(save, profession):
    from taalreiziger.quests import quest_system

    foundation = save['foundation']
    if profession not in foundation['career']['qualified']:
        return False
    snapshot = {**save, 'foundation': deepcopy(foundation)}
    track = TRACKS[profession]
    return all(quest_system.done(snapshot, quest)
               for quest in (*track.assignments, track.arc.STAGES[-1].KEY))


def route_status(game):
    from taalreiziger.quests import quest_system

    foundation = deepcopy(game.s['foundation'])
    save = {**game.s, 'foundation': foundation}
    profession = foundation['profession']
    track = TRACKS[profession]
    pending = [quest for quest in track.assignments if not quest_system.done(save, quest)]
    finished = quest_system.done(save, track.arc.STAGES[-1].KEY)
    qualified = profession in foundation['career']['qualified']
    return profession, track, pending, finished, qualified


def summary(game):
    profession, track, pending, finished, qualified = route_status(game)
    if not game.s['foundation']['career']['started']:
        return CONTENT.text('summary_return_2')
    if not qualified:
        stage = 'opleiding afronden'
    elif pending:
        stage = f'{len(track.assignments) - len(pending)}/{len(track.assignments)} praktijkopdrachten'
    elif not finished:
        stage = f'aanbevolen voor {track.arc.TITLE}'
    else:
        stage = f'erkend {profession}'
    return CONTENT.text('summary_return', profession=profession, stage=stage)


def handle(game, action, lookup):
    from taalreiziger.quests import quest_system

    if action in {'vakwerk', 'vakwerk route'}:
        from taalreiziger.quests import guild_work
        return guild_work.show(game, action, lookup)
    profession, track, pending, finished, qualified = route_status(game)
    if action == 'aanbeveling':
        if qualified and not pending:
            print(CONTENT.text('handle_print_9_message', profession=profession))
            print(track.recommendation)
        else:
            print(CONTENT.text('handle_print_6'))
        return True
    if action == 'route':
        if not qualified:
            from taalreiziger.engine import foundation
            if game.s['room'] in foundation.GUILDS:
                print(CONTENT.text('handle_print_10'))
            else:
                game.plan_workpost()
        elif pending:
            # Routes for a partially finished chain begin at its first unfinished chapter.
            chapter = next((chain for chain in quest_system.CHAINS
                            if any(stage.KEY == pending[0] for stage in chain.STAGES)), None)
            if chapter:
                quest_system.show_quest_route(game, lookup, chapter.TITLE)
            else:
                quest_system.show_quest_route(game, lookup, quest_system.title(pending[0], lookup))
        elif finished:
            print(CONTENT.text('handle_print', profession=profession))
        else:
            quest_system.show_quest_route(game, lookup, track.arc.TITLE)
        return True
    if action:
        print(CONTENT.text('handle_print_4'))
        return True
    print(summary(game))
    print(CONTENT.text('handle_print_7_message', value=CONTENT.text('handle_print_11') if qualified else CONTENT.text('handle_print_12')))
    for quest in track.assignments:
        room = quest_system.quest_destination(quest, lookup)
        print(CONTENT.text('handle_print_18_message', value=CONTENT.text('handle_print_19') if quest in pending else CONTENT.text('handle_print_20'), value_2=quest_system.label(quest, lookup), value_3=game.room_region(room)))
    print(CONTENT.text('handle_print_14_message', value=CONTENT.text('handle_print_15') if finished else CONTENT.text('handle_print_16'), TITLE=track.arc.TITLE))
    print(CONTENT.text('handle_print_2'))
    print(CONTENT.text('handle_print_3'))
    return True
