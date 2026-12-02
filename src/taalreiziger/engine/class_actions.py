"""Optional, fact-checked class actions attached to existing quests."""
from taalreiziger.engine import purse
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.language.answer_quality import normalize

LABELS = {
    'ontdekkingsreiziger': CONTENT.text('labels_ontdekkingsreiziger'),
    'onderzoeker': CONTENT.text('labels_onderzoeker'),
    'onderhandelaar': CONTENT.text('labels_onderhandelaar'),
    'bemiddelaar': CONTENT.text('labels_bemiddelaar'),
    'ambachtsmens': CONTENT.text('labels_ambachtsmens'),
}
ALIASES = {'geleerde': 'onderzoeker', 'handelaar': 'onderhandelaar'}
# Status IDs stored in saves under 'class_actions'. Saves already hold these exact words, so they
# stay in code as IDs; the player sees the content label from STATUS_LABELS.
OLD_PREPARATION_READ = 'oude voorbereiding gelezen'
SOURCES_READ = 'bronnen gelezen'
COMPARED = 'vergeleken'
PERFORMED = 'uitgevoerd'
PREPARED = 'voorbereid'
# The three IDs above are the status words saves hold; the player sees the content label.
STATUS_LABELS = {
    OLD_PREPARATION_READ: CONTENT.text('handle'),
    SOURCES_READ: CONTENT.text('handle_2'),
    COMPARED: CONTENT.text('status_compared'),
    PERFORMED: CONTENT.text('status_performed'),
    PREPARED: CONTENT.text('status_prepared'),
}
CONTEXT_HINTS = {
    'onderzoeker': 'research:waterdeep_counts',
    'bemiddelaar': 'work:waterdeep_courier',
}


@dataclass(frozen=True)
class Action:
    key: str
    role: str
    quest: str
    room: str
    level: str
    sources: tuple[str, str]
    question: str
    answers: tuple[tuple[str, ...], tuple[str, ...]]
    hint: str
    writing: str
    model: str
    transfer: str
    result: str
    reward: int = 0


ACTIONS = (
    Action('omweg', 'ontdekkingsreiziger', 'repair:neverwinter', 'fd_nw_ext09', 'A2',
           (CONTENT.text('actions_1_9'),
            CONTENT.text('actions_1_2_2')),
           CONTENT.text('actions_1_3'),
           (CONTENT.answers('actions_1'), CONTENT.answers('actions_1_2')),
           CONTENT.text('actions_1_4'),
           CONTENT.text('actions_1_5'),
           CONTENT.text('actions_1_6'),
           CONTENT.text('actions_1_7'),
           CONTENT.text('actions_1_8')),
    Action('aanlegplaats', 'ontdekkingsreiziger', 'dispatch:coastal', 'fd_wd_ext01', 'B1',
           (CONTENT.text('actions_2_1_2'),
            CONTENT.text('actions_2_8')),
           CONTENT.text('actions_2_2'),
           (CONTENT.answers('actions_2_1'), CONTENT.answers('actions_2')),
           CONTENT.text('actions_2_3'),
           CONTENT.text('actions_2_4'),
           CONTENT.text('actions_2_5'),
           CONTENT.text('actions_2_6'),
           CONTENT.text('actions_2_7'), economy_amount('quests', 'class_action.aanlegplaats', 'reward')),
    Action('tijdstip', 'onderzoeker', 'case:verdwijning', 'fd_case_wd_watch', 'B1',
           (CONTENT.text('actions_3_1_2'),
            CONTENT.text('actions_3_2_2')),
           CONTENT.text('actions_3'),
           (CONTENT.answers('actions_3_1'), CONTENT.answers('actions_3_2')),
           CONTENT.text('actions_3_3'),
           CONTENT.text('actions_3_4'),
           CONTENT.text('actions_3_5'),
           CONTENT.text('actions_3_6'),
           CONTENT.text('actions_3_7')),
    Action('kopie', 'onderzoeker', 'civic:delivery_correction', 'fd_wd_receiving_office', 'B2',
           (CONTENT.text('actions_4_1_2'),
            CONTENT.text('actions_4_2_2')),
           CONTENT.text('actions_4'),
           (CONTENT.answers('actions_4_1'), CONTENT.answers('actions_4_2')),
           CONTENT.text('actions_4_3'),
           CONTENT.text('actions_4_4'),
           CONTENT.text('actions_4_5'),
           CONTENT.text('actions_4_6'),
           CONTENT.text('actions_4_7'), economy_amount('quests', 'class_action.kopie', 'reward')),
    Action('voorwaarden', 'onderhandelaar', 'gray_harbor:handling', 'fd_bg_ledger_office', 'B1',
           (CONTENT.text('actions_5_1_2'),
            CONTENT.text('actions_5_2_2')),
           CONTENT.text('actions_5'),
           (CONTENT.answers('actions_5_1'), CONTENT.answers('actions_5_2')),
           CONTENT.text('actions_5_3'),
           CONTENT.text('actions_5_4'),
           CONTENT.text('actions_5_5'),
           CONTENT.text('actions_5_6'),
           CONTENT.text('actions_5_7')),
    Action('wachttijd', 'onderhandelaar', 'dock_cart:dispatch', 'fd_wd_cart_desk', 'B1',
           (CONTENT.text('actions_6_1_2'),
            CONTENT.text('actions_6_2_2')),
           CONTENT.text('actions_6'),
           (CONTENT.answers('actions_6_1'), CONTENT.answers('actions_6_2')),
           CONTENT.text('actions_6_3'),
           CONTENT.text('actions_6_4'),
           CONTENT.text('actions_6_5'),
           CONTENT.text('actions_6_6'),
           CONTENT.text('actions_6_7'), economy_amount('quests', 'class_action.wachttijd', 'reward')),
    Action('rust', 'bemiddelaar', 'southbank_music:loan', 'fd_sm_music_desk', 'A2',
           (CONTENT.text('actions_7_1_2'),
            CONTENT.text('actions_7_2_2')),
           CONTENT.text('actions_7'),
           (CONTENT.answers('actions_7_1'), CONTENT.answers('actions_7_2')),
           CONTENT.text('actions_7_3'),
           CONTENT.text('actions_7_4'),
           CONTENT.text('actions_7_5'),
           CONTENT.text('actions_7_6'),
           CONTENT.text('actions_7_7')),
    Action('toegang', 'bemiddelaar', 'repair:neverwinter', 'fd_nw_ext08', 'B1',
           (CONTENT.text('actions_8_1_2'),
            CONTENT.text('actions_8_2_2')),
           CONTENT.text('actions_8'),
           (CONTENT.answers('actions_8_1'), CONTENT.answers('actions_8_2')),
           CONTENT.text('actions_8_3'),
           CONTENT.text('actions_8_4'),
           CONTENT.text('actions_8_5'),
           CONTENT.text('actions_8_6'),
           CONTENT.text('actions_8_7'), economy_amount('quests', 'class_action.toegang', 'reward')),
    Action('controle', 'ambachtsmens', 'workshop:reopen', 'fd_nw_loan_workroom', 'B1',
           (CONTENT.text('actions_9_1_2'),
            CONTENT.text('actions_9_2_2')),
           CONTENT.text('actions_9'),
           (CONTENT.answers('actions_9_1'), CONTENT.answers('actions_9_2')),
           CONTENT.text('actions_9_3'),
           CONTENT.text('actions_9_4'),
           CONTENT.text('actions_9_5'),
           CONTENT.text('actions_9_6'),
           CONTENT.text('actions_9_7')),
    Action('viool', 'ambachtsmens', 'southbank_music:return', 'fd_sm_music_workshop', 'B1',
           (CONTENT.text('actions_10_1_2'),
            CONTENT.text('actions_10_2_2')),
           CONTENT.text('actions_10'),
           (CONTENT.answers('actions_10_1'), CONTENT.answers('actions_10_2')),
           CONTENT.text('actions_10_3'),
           CONTENT.text('actions_10_4'),
           CONTENT.text('actions_10_5'),
           CONTENT.text('actions_10_6'),
           CONTENT.text('actions_10_7'), economy_amount('quests', 'class_action.viool', 'reward')),
)


def done(save, quest):
    from taalreiziger.quests.quest_system import done as quest_done
    return quest_done(save, quest)


def available(save, roles):
    accepted = save.get('acceptedQuests', ())
    return [a for a in ACTIONS if a.role in roles and a.room == save['room']
            and a.quest in accepted and not done(save, a.quest)]


def finish(save):
    """Settle prepared effects at the same save as the base quest hand-in."""
    records = save.get('class_actions', {})
    messages = []
    for action in ACTIONS:
        if records.get(action.key) not in {PREPARED, 'oude voorbereiding gelezen', COMPARED} or not done(save, action.quest):
            continue
        compared = records[action.key] == COMPARED
        records[action.key] = PERFORMED
        purse.receive(save['foundation'], action.reward)
        save['foundation']['learning_evidence'].append({
            'task': 'klasse:' + action.key, 'related_quest': action.quest,
            'result': (CONTENT.feedback('finish_result') if compared
                       else CONTENT.feedback('finish_result_2')),
            'assessment_limits': CONTENT.text('finish_assessment_limits'),
        })
        messages.append(action.result + (CONTENT.text('finish', reward=action.reward) if action.reward else ''))
    return messages


def handle(game, command, roles, lookup):
    name, _, args = command.partition(' ')
    if name != 'klasse':
        return False
    records = game.s.get('class_actions', {})
    if args == 'balans':
        from taalreiziger.quests.quest_system import title
        for role, display in LABELS.items():
            entries = [a for a in ACTIONS if a.role == role]
            print(CONTENT.text('handle_print_2', display=display, value=len({a.quest for a in entries})))
            for action in entries:
                effect = CONTENT.text('handle_effect', reward=action.reward) if action.reward else CONTENT.text('handle_effect_2')
                print(CONTENT.text('handle_print_7', value=title(action.quest, lookup), level=action.level, effect=effect))
            if role in CONTEXT_HINTS:
                print(CONTENT.text('handle_print_8', value=title(CONTEXT_HINTS[role], lookup)))
        return True
    if args == 'uitkomsten':
        completed = [a.result for a in ACTIONS if records.get(a.key) == PERFORMED]
        print(CONTENT.text('handle_print_19').join(completed) if completed else CONTENT.text('handle_print_12'))
        return True
    choices = available(game.s, roles)
    mode, _, practice_key = args.partition(' ')
    if mode in {'oefen', 'voorbeeld'}:
        practice = next((a for a in ACTIONS if a.key == practice_key
                         and (a in choices or records.get(a.key) == PERFORMED)), None)
        if practice is None or records.get(practice_key) not in {COMPARED, PERFORMED}:
            print(CONTENT.text('handle_print_13'))
        elif mode == 'oefen':
            print(practice.writing)
            print(CONTENT.text('handle_print_9', key=practice.key))
        else:
            print(CONTENT.text('handle_print_20_message', model=practice.model))
        return True
    if not args:
        if not choices:
            print(CONTENT.text('handle_print_14'))
        for action in choices:
            print(CONTENT.text('handle_print_3', key=action.key, level=action.level, value=LABELS[action.role], value_4=STATUS_LABELS.get(records.get(action.key), records.get(action.key, CONTENT.text('available')))))
        print(CONTENT.text('handle_print_10'))
        return True
    key, _, answer = args.partition(' ')
    action = next((entry for entry in choices if entry.key == key), None)
    if action is None:
        print(CONTENT.text('handle_print_11'))
        return True
    if not answer:
        if records.get(key) not in {COMPARED, 'bronnen gelezen', 'oude voorbereiding gelezen'}:
            game.s.setdefault('class_actions', {})[key] = (
                OLD_PREPARATION_READ if records.get(key) == PREPARED else SOURCES_READ
            )
            game.save()
        for index, source in enumerate(action.sources, 1):
            print(CONTENT.text('handle_print_4', index=index, source=source))
        print(action.question + CONTENT.text('handle_print_5', key=key))
        return True
    if records.get(key) not in {'bronnen gelezen', COMPARED, 'oude voorbereiding gelezen'}:
        print(CONTENT.text('handle_print_17_message', key=key))
        return True
    parts = answer.split('|')
    if len(parts) != 2 or not all(part.strip() for part in parts):
        print(CONTENT.text('handle_print', key=key))
    elif all(normalize(part) in {normalize(text) for text in variants}
             for part, variants in zip(parts, action.answers)):
        game.s['class_actions'][key] = COMPARED
        game.save()
        print(CONTENT.text('handle_print_16'))
        print(CONTENT.text('handle_print_6', key=key))
    else:
        print(CONTENT.text('handle_print_21_message', hint=action.hint, key=key))
    return True


def observe(game, command):
    """Reflect completed work in the local inspection."""
    if not command.startswith(('onderzoek ', 'bekijk ')):
        return False
    target = normalize(command.partition(' ')[2]).removeprefix('de ').removeprefix('het ')
    records = game.s.get('class_actions', {})
    fixtures = {
        ('fd_sm_music_return', 'terugbrengkaart'): 'viool',
        ('fd_sm_music_stock', 'viool c'): 'viool',
        ('fd_wd_cart_desk', 'verhuurbon'): 'wachttijd',
        ('fd_wd_receiving_office', 'magazijnbord'): 'kopie',
        ('fd_wd_ext01', 'routeaanwijzing'): 'aanlegplaats',
        ('fd_nw_ext08', 'portaal'): 'toegang',
    }
    key = fixtures.get((game.s['room'], target))
    if records.get(key) != PERFORMED:
        return False
    if key == 'wachttijd':
        from taalreiziger.quests import dock_cart
        print(dock_cart.PLANS[dock_cart.state(game.s)['issued']][2])
    print(next(a.result for a in ACTIONS if a.key == key))
    return True
