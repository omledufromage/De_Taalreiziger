"""Career benefits and quest mementos in existing rooms."""
from taalreiziger.engine import purse
from taalreiziger.engine import money as money_format

from taalreiziger.content_loader import load_content
from taalreiziger.records.economy import amount as economy_amount

CONTENT = load_content(__name__)

from taalreiziger.records import objects
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.terminal_colors import dialogue
from taalreiziger.engine.class_actions import ACTIONS, ALIASES, LABELS
from taalreiziger.engine.professions import SPECIALISATIONS

SWITCH_FEE = economy_amount('other', 'advancement.switch_fee', 'amount')
BROOCH = 'gray_harbor:message'
COINS = {
    'case:verdwijning': (objects.item('map_coin')['nl'], CONTENT.text('coins_case_verdwijning_2')),
    'adbar:report': (objects.item('gate_coin')['nl'], CONTENT.text('coins_adbar_report_2')),
    'southbank_music:return': (objects.item('violin_coin')['nl'], CONTENT.text('coins_southbank_music_return_2')),
    'workshop:reopen': (objects.item('workshop_coin')['nl'], CONTENT.text('coins_workshop_reopen_2')),
}
RUMORS = {
    'fd_wd_quay': ('mara', CONTENT.text('rumors_fd_wd_quay_2'), 'case:verdwijning'),
    'fd_bg_r00': ('marn', CONTENT.text('rumors_fd_bg_r00_2'), BROOCH),
    'fd_ca_r00': ('doran', CONTENT.text('rumors_fd_ca_r00_2'), 'adbar:report'),
    'fd_sm_r00': ('mira', CONTENT.text('rumors_fd_sm_r00_2'), 'southbank_music:return'),
    'fd_nw_stop': ('daan', CONTENT.text('rumors_fd_nw_stop_2'), 'workshop:reopen'),
}


def has_reward(save, quest):
    from taalreiziger.quests.quest_system import done

    return done(save, quest)


def active_classes(save):
    profile = save['profile']
    primary = profile.get('specialisation', 'ontdekkingsreiziger')
    secondary = profile.get('secondary_specialisation')
    primary = ALIASES.get(primary, primary)
    secondary = ALIASES.get(secondary, secondary)
    classes = [primary] if primary in LABELS else ['ontdekkingsreiziger']
    if secondary in LABELS and secondary not in classes and has_reward(save, BROOCH):
        classes.append(secondary)
    return classes


def specialization(game, action):
    save = game.s
    f, p = save['foundation'], save['profile']
    roles = active_classes(save)
    current = roles[0]
    if not action:
        print(CONTENT.text('specialization_print_12_message', value=CONTENT.text('specialization_print_14').join(roles)))
        for role in roles:
            count = sum(a.role == role and save.get('class_actions', {}).get(a.key) == 'uitgevoerd' for a in ACTIONS)
            print(CONTENT.text('specialization_print_2', value=LABELS[role], count=count))
        print(CONTENT.text('specialization_print_5'))
        if p.get('specialisation_changed'):
            print(CONTENT.text('specialization_print_paid', SWITCH_FEE=SWITCH_FEE))
        else:
            print(CONTENT.text('specialization_print', SWITCH_FEE=SWITCH_FEE))
        return True
    if action == 'premie':
        print(CONTENT.text('specialization_print_6'))
        return True
    confirmed = action.startswith('wissel ')
    choice = action.removeprefix('wissel ')
    choice = ALIASES.get(choice, choice)
    if choice not in SPECIALISATIONS:
        print(CONTENT.text('specialization_print_13_message', value=CONTENT.text('specialization_print_15').join(SPECIALISATIONS)))
        return True
    if choice == current:
        print(CONTENT.text('specialization_print_7'))
        return True
    if p.get('specialisation_changed'):
        if not confirmed:
            print(CONTENT.text('specialization_print_3', SWITCH_FEE=SWITCH_FEE, choice=choice))
            return True
        if purse.purse_value(f) < SWITCH_FEE:
            print(CONTENT.text('specialization_print_4', SWITCH_FEE=SWITCH_FEE))
            return True
        money_format.announce_change(purse.pay(f, SWITCH_FEE))
    p['specialisation_changed'] = True
    p['specialisation'] = choice
    if ALIASES.get(p.get('secondary_specialisation'), p.get('secondary_specialisation')) == choice:
        p.pop('secondary_specialisation')
    game.save()
    print(CONTENT.text('specialization_print_11_message', choice=choice))
    return True


def collection(game, action):
    save = game.s
    owned = has_reward(save, BROOCH)
    if not action:
        count = sum(has_reward(save, quest) for quest in COINS)
        print(CONTENT.text('collection_print', count=count, value=len(COINS)))
        for quest, (name, clue) in COINS.items():
            print(CONTENT.text('collection_print_2', value=capitalize_first(name) if has_reward(save, quest) else CONTENT.text('reward_not_found'), clue=clue))
        print(CONTENT.text('collection_print_7_message', value=capitalize_first(objects.item('two_trades_pin')['nl']), value_2=CONTENT.text('collection_print_8') if owned else CONTENT.text('collection_print_9')))
        return True
    if not owned:
        print(CONTENT.text('collection_print_3'))
        return True
    action = ALIASES.get(action, action)
    if action == 'af':
        save['profile'].pop('secondary_specialisation', None)
    elif action in LABELS and action != active_classes(save)[0]:
        save['profile']['secondary_specialisation'] = action
    else:
        print(CONTENT.text('collection_print_5'))
        return True
    game.save()
    print(CONTENT.text('collection_print_6_message', value=CONTENT.text('collection_print_10').join(active_classes(save))))
    return True


def rumor(save, command):
    entry = RUMORS.get(save['room'])
    if entry is None:
        return False
    name, lead, quest = entry
    if command not in {f'praat {name} over geruchten', f'praat {name} over een gerucht'}:
        return False
    message = (CONTENT.text('rumor_message')
               if has_reward(save, quest) else lead)
    print(dialogue(name.capitalize(), message))
    return True
