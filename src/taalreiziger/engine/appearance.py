"""Character appearance, writing practice, and wearable clothing."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.records import objects
from taalreiziger.engine import capacity, careers, magic_items, reward_perks
from taalreiziger.engine import echo, class_actions
from taalreiziger.engine.echo import capitalize_first
from taalreiziger.language.answer_quality import normalize, strip_article


FIELDS = (
    ('haar', CONTENT.text('fields_1_2'), (CONTENT.text('fields_3_1'), CONTENT.text('fields_1_3_2'), CONTENT.text('fields_1_3'), CONTENT.text('fields_1_3_4'))),
    ('ogen', CONTENT.text('fields_2'), (CONTENT.text('fields_2_3_1'), CONTENT.text('fields_3_2_2'), CONTENT.text('fields_2_3'), CONTENT.text('fields_2_3_4'))),
    ('bouw', CONTENT.text('fields_3_2'), ('slank', 'stevig', 'breed', 'fijn')),
)
RANK_XP = {'medewerker': careers.CHOICE_XP, 'vakkracht': careers.BONUS_XP}


def clothing():
    return {key: item for key, item in objects.catalogs()['items'].items() if item.get('kind') == 'clothing'}


def starter_wear():
    return {item['slot']: key for key, item in clothing().items() if item.get('starter')}


def name(game):
    return game.s['profile'].get('name') or game.slot


def unlocked(save):
    return any(points >= careers.CHOICE_XP for points in save['foundation']['profession_xp'].values())


def notify(save):
    profile = save['profile']
    if not profile.get('appearance_notice') and unlocked(save):
        profile['appearance_notice'] = True
        print(CONTENT.text('notify_print'))
        print(CONTENT.text('notify_print_2'))


def wardrobe(save):
    trade = save['foundation']
    xp = trade['profession_xp']
    unlocked_clothes = {
        key: item for key, item in clothing().items()
        if item.get('starter') or trade['goods'].get(key, 0)
        or ('profession' in item and xp.get(item['profession'], 0) >= RANK_XP[item['rank']])
    }
    if reward_perks.earned(save, reward_perks.MOUNTAIN_BOOTS):
        unlocked_clothes['mountain_boots'] = {**objects.item('mountain_boots'), 'slot': 'schoenen'}
    return unlocked_clothes


def worn(save):
    catalog = objects.catalogs()['items']
    labels = []
    for key in save['wear'].values():
        reference = objects.inventory_reference(save, key)
        if reference in catalog:
            labels.append(catalog[reference]['nl'])
    if magic_items.ring_worn(save):
        labels.append(objects.item('ring')['nl'].lower())
    return labels


def show_worn(save):
    if labels := worn(save):
        print(CONTENT.text('show_worn_print_3_message', value=CONTENT.text('show_worn_print_6').join(labels[:-1]), value_2=CONTENT.text('show_worn_print_4') if len(labels) > 1 else CONTENT.text('show_worn_print_5'), value_3=labels[-1]))
    else:
        print(CONTENT.text('show_worn_print'))


def inspect_self(game, command):
    verb, _, subject = command.partition(' ')
    if verb not in ('bekijk', 'onderzoek') or not subject:
        return False
    profile = game.s['profile']
    if normalize(subject) not in ('jezelf', 'mij', normalize(profile.get('name', ''))):
        return False
    print(name(game))
    if description := profile.get('appearance', {}).get('description'):
        print(description)
    elif unlocked(game.s):
        print(CONTENT.text('inspect_self_print_2'))
    else:
        print(CONTENT.text('inspect_self_print', CHOICE_XP=careers.CHOICE_XP))
    show_worn(game.s)
    return True


def example(choices):
    features = [choices[key] for key in ('haar', 'ogen') if choices.get(key)]
    lines = [CONTENT.text('example_lines_1') + ' en '.join(features) + '.'] if features else []
    if build := choices.get('bouw'):
        lines.append(CONTENT.text('example', build=build))
    return ' '.join(lines)


def edit(game):
    if not unlocked(game.s):
        print(CONTENT.text('edit_print', CHOICE_XP=careers.CHOICE_XP))
        return
    print(CONTENT.text('edit_print_5'))
    baseline = game.s['profile'].get('appearance', {})
    choices = {}
    try:
        for key, question, options in FIELDS:
            print(question)
            for number, option in enumerate(options, 1):
                print(CONTENT.text('edit_print_4', number=number, option=option))
            while True:
                hint = CONTENT.text('edit_hint', value=baseline[key]) if baseline.get(key) else ''
                answer = input(CONTENT.text('edit_answer_input', hint=hint)).strip()
                if answer.casefold() == 'stop':
                    return
                if not answer:
                    choices[key] = baseline.get(key, '')
                    break
                if answer in {'1', '2', '3', '4'}:
                    choices[key] = options[int(answer) - 1]
                    break
                if answer.casefold() in options:
                    choices[key] = answer.casefold()
                    break
                print(CONTENT.text('edit_print_7'))
        if draft := example(choices):
            print(CONTENT.text('edit_print_2', draft=draft))
        if baseline.get('description'):
            print(CONTENT.text('edit_print_3', value=baseline['description']))
        changed = any(value != baseline.get(key, '') for key, value in choices.items())
        default = draft if changed else baseline.get('description') or draft
        prompt = CONTENT.text('edit_prompt')
        if default:
            choice = CONTENT.text('edit_choice') if default == draft else CONTENT.text('edit_choice_2')
            prompt += CONTENT.text('edit', choice=choice)
        print(prompt)
        while True:
            answer = input(CONTENT.text('edit_answer_input_2')).strip()
            if answer.casefold() == 'stop':
                return
            description = ''.join(char for char in answer if char.isprintable())
            description = description or default
            if not description:
                print(CONTENT.text('edit_print_8'))
            elif len(description) > 360:
                print(CONTENT.text('edit_print_9'))
            else:
                break
    except EOFError:
        return
    game.s['profile']['appearance'] = {**choices, 'description': description}
    game.save()
    print(CONTENT.text('edit_print_6'))


POSSESSIVES = {'je', 'jouw', 'mijn'}
ARTICLES = frozenset({'de', 'het', 'een'})      # the articles `strip_article` removes
MIN_NOUN = 4        # a bare noun shorter than this never names a garment by its ending


def bare_noun(text):
    """The noun phrase without article or possessive: `de sjaal`, `je sjaal`, `mijn wollen sjaal`."""
    words = strip_article(text).split()
    return ' '.join(words[1:] if len(words) > 1 and words[0] in POSSESSIVES else words)


BARE_WEAR_VERBS = frozenset({'trek', 'doe'})
WEAR_VERBS = frozenset({'doe', 'trek', 'zet', 'gesp', 'speld'})
WEAR_PARTICLES = frozenset({'aan', 'om', 'op', 'uit', 'af', 'los'})


def article_only(text):
    """True when `text` has words and every word is an article or possessive (`het`, `de`, `je de`)."""
    words = text.split()
    return bool(words) and all(word in POSSESSIVES or word in ARTICLES for word in words)


def names_garment(game, verb, target):
    """[R35] True when `target` is the name or key of a garment, or the head noun of one."""
    if not target or article_only(target):
        return False
    known = clothing() | {'mountain_boots': objects.item('mountain_boots')}
    if any(target in (code, strip_article(item['nl'])) for code, item in known.items()):
        return True
    return bool(head_noun_matches(game, verb, target, known))      # any known garment, owned or not: the usage line helps either way


def head_noun_matches(game, verb, target, available):
    """The owned garments a bare noun names: `insigne` for `koeriersinsigne`, `sjaal` for `wollen sjaal` (the noun is the
    ending of the name). Clash rules: a noun that is a magic item the player owns (`mantel`, `ring`, ...) belongs to that item,
    and `speld <klasse> op` belongs to the advancement pin; in both cases there is no match and the command falls through."""
    short = len(target) < MIN_NOUN
    if short and (verb not in WEAR_VERBS or ' ' in target):      # CR1-3: a short noun (`jas`) only as the end of the last word of a name (`koeriersjas`), after a wear verb
        return []
    if target in magic_items.ITEMS and magic_items.owned(game.s, magic_items.ITEMS[target]):
        return []
    if verb == 'speld' and (target in class_actions.LABELS or target in class_actions.ALIASES):
        return []
    if short:
        return [code for code, item in available.items() if strip_article(item['nl']).split()[-1].endswith(target)]
    return [code for code, item in available.items() if strip_article(item['nl']).endswith(target)]


def wear_usage():
    """`draag`, `trek aan`, `zet op` ... without a garment (PT1-4): say what to type."""
    print(CONTENT.text('wear_usage'))


def wear_refused(thing):
    """`draag <thing>` that names no garment and nothing the player owns (PT1-4)."""
    print(CONTENT.text('wear_not_clothing', thing=thing))


def handle(game, command):
    verb, _, subject = command.partition(' ')
    if command in {'beschrijf jezelf', 'beschrijf mij'}:
        edit(game)
        return True
    if command == 'kleding':
        equipped = game.s['wear'].values()
        for key, item in wardrobe(game.s).items():
            wearing = CONTENT.text('handle_wearing') if key in equipped else ''
            print(CONTENT.text('handle_print_3', value=item['nl'], wearing=wearing, key=key))
        return True
    # Put on: `trek/doe <kleding> aan`, `doe/gesp <kleding> om`, `zet/speld <kleding> op` = `draag <kleding>`.
    # Take off: `trek/doe <kleding> uit`, `doe/zet/haal <kleding> af`, `gesp/maak/speld <kleding> los` (any verb for any
    # garment; unknown items fall through). The noun may carry `de/het`, `je`, `jouw` or `mijn`.
    particle = subject.rpartition(' ')[2]
    removing = (verb, particle) in {('doe', 'uit'), ('trek', 'uit'), ('doe', 'af'), ('zet', 'af'), ('haal', 'af'),
                                    ('gesp', 'los'), ('maak', 'los'), ('speld', 'los')}
    putting_on = (verb, particle) in {('trek', 'aan'), ('doe', 'aan'), ('doe', 'om'), ('gesp', 'om'), ('zet', 'op'), ('speld', 'op')}
    if command in BARE_WEAR_VERBS:       # [R35] bare `trek`, bare `doe`
        wear_usage()
        return True
    if not subject:
        return False
    if not (removing or putting_on or verb in {'draag', 'bekijk'}):
        if verb in WEAR_VERBS and particle not in WEAR_PARTICLES and names_garment(game, verb, bare_noun(subject)):
            wear_usage()         # [R35] `doe muts`: a garment without its particle
            return True
        return False
    if verb == 'draag' and article_only(subject):
        wear_usage()             # [R35] `draag het`: only an article or possessive
        return True
    target = bare_noun(subject.rpartition(' ')[0] if removing or putting_on else subject)
    if (not target or article_only(target)) and (removing or putting_on):
        wear_usage()
        return True
    available = wardrobe(game.s)
    known = clothing() | {'mountain_boots': objects.item('mountain_boots')}
    key = next((code for code, item in known.items() if target in (code, strip_article(item['nl']))), None)
    if key is None and verb != 'bekijk':
        matches = head_noun_matches(game, verb, target, available)
        if removing and len(matches) > 1:       # TAAL3-8: taking off can only mean a worn item
            worn = [code for code in matches if game.s['wear'].get(available[code]['slot']) == code]
            matches = worn or matches
        if len(matches) > 1:
            names = [available[code]['nl'] for code in matches]      # with the article: de/het is modelled
            joiner = CONTENT.text('handle_which_or')      # the writer's word before the last option
            options = CONTENT.text('show_worn_print_6').join(names[:-1]) + joiner + names[-1]          # a, b of c
            print(CONTENT.text('handle_which', options=options))
            return True
        key = matches[0] if matches else None
    if key is None:
        return False
    if key not in available:
        if verb == 'bekijk':
            return False
        if key in game.s['foundation']['bag']:
            print(CONTENT.text('handle_print_4', key=key))
        else:
            print(CONTENT.text('handle_print_5'))
        return True
    item = available[key]
    slot = item['slot']
    if verb == 'bekijk':
        print(CONTENT.text('handle_print_6_message', value=capitalize_first(item['nl'])))
        if description := item.get('description'):
            print(description)
        if game.s['wear'].get(slot) == key:
            print(CONTENT.text('handle_print_7'))
        return True
    if removing:
        if game.s['wear'].get(slot) != key:
            print(CONTENT.text('handle_print_8'))
            return True
        if item.get('price') and not capacity.room_for(game.s):
            return True
        del game.s['wear'][slot]
        game.save()
        if not echo.act(game, 'trek_uit', item={**item, 'id': key}):
            print(CONTENT.text('handle_print', value=item['nl']))
        return True
    else:
        previous = game.s['wear'].get(slot)
        if previous and previous != key and available.get(previous, {}).get('price') and not item.get('price'):
            if not capacity.room_for(game.s):
                return True
        if previous == key:       # already worn: a refusal, no echo
            print(CONTENT.text('handle_already_worn', value=item['nl']))
            return True
        game.s['wear'][slot] = key
        game.save()
        if not echo.act(game, 'draag', item={**item, 'id': key}):
            print(CONTENT.text('handle_print_2', value=item['nl']))
        return True
    game.save()
    return True
