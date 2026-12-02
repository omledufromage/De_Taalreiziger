"""Portable records and practical follow-ups for the longest authored arcs."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.records import objects
from taalreiziger.terminal_colors import spoken_line

from taalreiziger.quests import exhibition_loan
from taalreiziger.quests import felbarr_memorial
from taalreiziger.quests import housing_quest
from taalreiziger.quests import routebook_quest
from taalreiziger.engine import reward_perks
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.quests import witness_quest
from taalreiziger.story import silver_marches
from taalreiziger.story import marches_council
from taalreiziger.story import marches_ride


@dataclass(frozen=True)
class Keepsake:
    title: str
    chain: object
    use: str
    room: str
    topic: str = ''
    reply: str = ''

    @property
    def quest(self):
        return self.chain.STAGES[-1].KEY


REWARDS = {
    'opvangkaart': Keepsake(
        objects.item('opvangkaart')['nl'], silver_marches, CONTENT.text('rewards_opvangkaart'),
        marches_council.inland.REFUGE,
    ),
    'griffiersbewijs': Keepsake(
        objects.item('griffiersbewijs')['nl'], witness_quest,
        CONTENT.text('rewards_griffiersbewijs'),
        'witness_sm_desk', 'praat esra over het griffiersbewijs',
        CONTENT.text('rewards_griffiersbewijs_2'),
    ),
    'onderhoudsmap': Keepsake(
        objects.item('onderhoudsmap')['nl'], housing_quest, CONTENT.text('rewards_onderhoudsmap'),
        'housing_finish', 'onderzoek het opvolgkaartje',
        CONTENT.text('rewards_onderhoudsmap_2'),
    ),
    'routekaart': Keepsake(
        objects.item('routekaart')['nl'], routebook_quest, CONTENT.text('rewards_routekaart'),
        'routebook_ca_notice',
    ),
    'bruikleenfiche': Keepsake(
        objects.item('bruikleenfiche')['nl'], exhibition_loan,
        CONTENT.text('rewards_bruikleenfiche'),
        exhibition_loan.DISPLAY, 'onderzoek de afgestempelde bruikleenfiche',
        CONTENT.text('rewards_bruikleenfiche_2'),
    ),
    'steenafdruk': Keepsake(
        objects.item('steenafdruk')['nl'], felbarr_memorial,
        CONTENT.text('rewards_steenafdruk'),
        felbarr_memorial.FEL_MEMORIAL,
    ),
}

REWARD_QUESTS = {reward.quest: reward for reward in REWARDS.values()}


def result(save, stage):
    return stage.outcome_text(save['foundation'].get(stage.KEY, {}))


def owned(save, reward):
    return reward_perks.earned(save, reward.quest)


def show_list(save):
    print(CONTENT.text('show_list_print_3'))
    for code, reward in REWARDS.items():
        if owned(save, reward):
            item, benefit = reward_perks.PERKS[reward.quest]
            print(CONTENT.text('show_list_print', item=capitalize_first(item), benefit=benefit, code=code))
        else:
            print(CONTENT.text('show_list_print_2', TITLE=reward.chain.TITLE))
    print(CONTENT.text('show_list_print_4'))


def archive_text(save, code, reward):
    stage = reward.chain.STAGES[-1]
    final = result(save, stage)
    if code == 'opvangkaart':
        return marches_council.archive_text(save)
    if code == 'griffiersbewijs':
        if final == witness_quest.PUBLIC_END:
            return (CONTENT.text('archive_text_return_4'))
        return (CONTENT.text('archive_text_return_2'))
    if code == 'onderhoudsmap':
        appointment = result(save, housing_quest.STAGES[2])
        return (CONTENT.text('archive_text_return', appointment=appointment, final=final))
    if code == 'routekaart':
        field = routebook_quest.field_state(save).get('route')
        if field in routebook_quest.CORRECTIONS:
            return f'{routebook_quest.CORRECTIONS[field]} {routebook_quest.CHECK_OTHER_ROUTE}'
        return CONTENT.text('archive_text_return_3')
    if code == 'bruikleenfiche':
        caption = result(save, exhibition_loan.STAGES[-2])
        return f'{caption}\n{final}'
    if final == felbarr_memorial.JOINT:
        return felbarr_memorial.JOINT_INSCRIPTION
    return felbarr_memorial.ATTRIBUTED_INSCRIPTION


def read(game, action):
    """Consult earned pieces. The route card leads to the actual chosen field site."""
    if action == marches_ride.RIDE or action.startswith(marches_ride.RIDE + ' '):
        return marches_ride.handle(game, action.removeprefix(marches_ride.RIDE).strip())
    route = action.startswith('route ')
    code = action.removeprefix('route ')
    station = ''
    if route and code.startswith('opvangkaart '):
        code, _, station = code.partition(' ')
    reward = REWARDS.get(code)
    if reward is None:
        print(CONTENT.text('read_print_4'))
        return True
    if not owned(game.s, reward):
        print(CONTENT.text('read_print_9_message', TITLE=reward.chain.TITLE))
        return True
    if route:
        destination = reward.room
        if station:
            places = {str(i): room for i, room in enumerate(marches_council.stations(game.s), 1)}
            if station not in places:
                print(CONTENT.text('read_print_10'))
                return True
            destination = places[station]
        if code == 'routekaart':
            field = routebook_quest.field_state(game.s).get('route')
            if field in routebook_quest.FIELD:
                destination = routebook_quest.FIELD[field][1].room
        print(CONTENT.text('read_print_8_message', value=game.room_name(destination)))
        game.plan_route(destination, avoid_stairs=code == 'opvangkaart')
        return True
    item, benefit = reward_perks.PERKS[reward.quest]
    print(CONTENT.text('read_print', item=capitalize_first(item), benefit=benefit))
    print(capitalize_first(reward.title))
    print(reward.use)
    print(archive_text(game.s, code, reward))
    if reward.topic:
        print(CONTENT.text('read_print_2', value=game.room_name(reward.room), topic=reward.topic))
    if code == 'steenafdruk':
        print(CONTENT.text('read_print_5'))
    if code == 'opvangkaart':
        marches_ride.show(game.s)
        print(CONTENT.text('read_print_6'))
    else:
        print(CONTENT.text('read_print_3', code=code))
    return True


def observe(game, command):
    for code, reward in REWARDS.items():
        if reward.topic and command == reward.topic and game.s['room'] == reward.room and owned(game.s, reward):
            print(spoken_line(reward.reply) if reward.topic.startswith('praat ') else reward.reply)
            print(archive_text(game.s, code, reward))
            return True
    return False
