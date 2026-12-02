"""A time-sensitive dispatch using the live Waterdeep–Neverwinter services."""
from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount, money as economy_money

CONTENT = load_content(__name__)

import re
from taalreiziger.engine import purse

from taalreiziger.engine import foundation
from taalreiziger.engine import reward_perks
from taalreiziger.engine.world_clock import clean_clock

KEY = 'dispatch:coastal'
LEVEL = CONTENT.level
TITLE = CONTENT.title
START = 'fd_wd_ext01'
PIER = 'fd_wd_ext00'
LANDING = 'fd_nw_ext01'
SUBMIT = 'fd_nw_ext04'
BRIEFS = {
    'depot': {'hours': 40, 'budget': economy_amount('other', 'coastal_dispatch.depot.budget', 'amount'), 'reward': economy_amount('quests', 'coastal_dispatch.depot.reward', 'reward'), 'reward_money': economy_money('quests', 'coastal_dispatch.depot.reward', 'reward'),
              'need': CONTENT.text('briefs_depot_need'),
              'outcome': CONTENT.text('briefs_depot_outcome')},
    'omleiding': {'hours': 30, 'budget': economy_amount('other', 'coastal_dispatch.omleiding.budget', 'amount'), 'reward': economy_amount('quests', 'coastal_dispatch.omleiding.reward', 'reward'), 'reward_money': economy_money('quests', 'coastal_dispatch.omleiding.reward', 'reward'),
                  'need': CONTENT.text('briefs_omleiding_need'),
                  'outcome': CONTENT.text('briefs_omleiding_outcome')},
}


def state(s):
    return foundation.initialize(s).setdefault('coastal_dispatch', {})


def minutes(clock):
    value = clean_clock(clock)
    return 1440 * value['day'] + value['minute']


def offers():
    return [service for stop in (PIER, 'fd_wd_stop')
            for service in foundation.travel_services(stop)
            if foundation.destination_name(service[0]) == 'Neverwinter']


def read_notice(brief):
    print(CONTENT.text('read_notice_print', TITLE=TITLE))
    print(CONTENT.text('read_notice_print_2', value=brief['need'], value_2=brief['hours'], value_3=brief['budget']))
    for _, kind, medium, fare, hours in offers():
        label = 'boot' if medium == 'coastal' else CONTENT.text('read_notice_label', kind=kind)
        print(CONTENT.text('read_notice_print_3', label=label, fare=fare, hours=hours))
    print(CONTENT.text('read_notice_print_4'))
    print(CONTENT.text('read_notice_print_5'))


def delivery_due(task, brief):
    approved = task.get('approved_at')
    if approved is None:
        return None
    extra = reward_perks.EXTENSION_HOURS if task.get('extension_used') else 0
    return approved + (brief['hours'] + extra) * 60


def perform(g, action):
    s = g.s
    f = foundation.initialize(s)
    task = state(s)
    loc = s['room']
    if task.get('complete'):
        print(CONTENT.text('perform_print_5'))
        return True
    if action.startswith('kies '):
        selected = action.split(' ', 1)[1]
        if loc != START or selected not in BRIEFS:
            print(CONTENT.text('perform_print_6'))
            return True
        if selected != task.get('brief', 'depot'):
            task.pop('approved_at', None)
            task.pop('extension_used', None)
            task.pop('route', None)
        task['brief'] = selected
        action = 'lees'
    brief = BRIEFS[task.get('brief', 'depot')]
    if action == 'verleng':
        reward_perks.extend_delivery(g, task, delivery_due(task, brief))
        return True
    if action in {'start', 'lees'}:
        if loc != START and not task.get('read'):
            print(CONTENT.text('perform_print_7'))
            return True
        task['read'] = True
        g.save()
        read_notice(brief)
        if task.get('approved_at') is not None:
            print(CONTENT.text('perform_print_8'))
            reward_perks.show_delivery_due(s, task, delivery_due(task, brief))
        return True
    if action.startswith('antwoord '):
        if loc != START or not task.get('read'):
            print(CONTENT.text('perform_print_9'))
            return True
        words = action[9:].strip(' .!?').split()
        task['attempts'] = task.get('attempts', 0) + 1
        parsed = re.fullmatch(CONTENT.text('perform_parsed'), ' '.join(words))
        valid = {(kind, str(fare), str(hours)): destination
                 for destination, kind, _, fare, hours in offers()
                 if fare <= brief['budget'] and hours < brief['hours']}
        choice = parsed.groups() if parsed else ()
        if choice and choice[0] == 'kustboot':
            choice = ('boot', *choice[1:])
        if choice not in valid:
            print(CONTENT.text('perform_print_2', value=brief['budget'], value_2=brief['hours']))
        else:
            task['approved_at'] = minutes(s.get('worldClock'))
            task.pop('extension_used', None)
            kind = choice[0]
            origin = PIER if kind == 'boot' else 'fd_wd_stop'
            task['route'] = [origin, valid[choice], kind]
            departure = 'aanlegsteiger' if kind == 'boot' else 'karavaanhalte'
            print(CONTENT.text('perform_print_3', departure=departure, kind=kind))
        g.save()
        return True
    if action == 'inleveren':
        if loc != SUBMIT:
            print(CONTENT.text('perform_print_10'))
            return True
        approved = task.get('approved_at')
        now = minutes(s.get('worldClock'))
        if approved is None or not any(
            [journey.get('from'), journey.get('to'), journey.get('kind')] == task.get('route')
            and journey.get('arrival_clock')
            and minutes(journey['arrival_clock']) - journey['hours'] * 60 >= approved
            for journey in f['journeys']
        ):
            print(CONTENT.text('perform_print_11'))
            return True
        if now > delivery_due(task, brief):
            print(CONTENT.text('perform_print_12'))
            return True
        task['complete'] = True
        purse.receive(f, brief['reward_money'])
        f['learning_evidence'].append({
            'task': KEY, 'brief': task.get('brief', 'depot'), 'skill': CONTENT.text('perform_skill'),
            'result': CONTENT.feedback('perform_result'), 'attempts': task['attempts'],
            'assessment_limits': CONTENT.text('perform_assessment_limits'),
        })
        g.save()
        print(CONTENT.text('perform_print', value=brief['outcome'], value_2=brief['reward_money']))
        return True
    print(CONTENT.text('perform_print_4'))
    return True
