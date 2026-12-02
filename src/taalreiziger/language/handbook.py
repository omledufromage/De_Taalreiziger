"""Optional, read-only language reference for the terminal."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Stage
from taalreiziger.quests import quest_system

MODELS = {
    'A1': CONTENT.text('models_a1'),
    'A2': CONTENT.text('models_a2'),
    'B1': CONTENT.text('models_b1'),
    'B2': CONTENT.text('models_b2'),
    'C1': CONTENT.text('models_c1'),
}


def match_verbs(world, term):
    """Match either an infinitive or one of its explicitly listed forms."""
    term = term.strip().casefold()
    for verb in world['verbs']:
        forms = (form.strip().casefold()
                 for key in ('base', 'present', 'past', 'participle')
                 for form in str(verb.get(key, '')).split('/'))
        if term in forms:
            yield verb


def dictionary(world, term):
    hits = list(match_verbs(world, term))
    if hits:
        for verb in hits[:3]:
            print(CONTENT.text('dictionary_print_2', value=verb['base'], value_2=verb['present'], value_3=verb['past'], value_4=verb['participle']))
        return
    word = next((entry for room in world['rooms'] for entry in room['words']
                 if term in {entry['nl'].lower(), entry['en'].lower(), strip_article(entry['nl'])}), None)
    print(CONTENT.text('dictionary_print', value=word['nl'], value_2=word['en']) if word else CONTENT.text('dictionary_print_3'))


def show(game, topic):
    if topic == 'lidwoorden':
        print(CONTENT.text('show_print_2'))
        print(CONTENT.text('show_print_3'))
        print(CONTENT.text('show_print_4'))
        print(CONTENT.text('show_print_5'))
    elif topic == 'woordvolgorde':
        print(CONTENT.text('show_print_6'))
        print(CONTENT.text('show_print_9_message', value=MODELS['A1']))
        print(CONTENT.text('show_print_10_message', value=MODELS['A2']))
        print(CONTENT.text('show_print_11_message', value=MODELS['B1']))
        print(CONTENT.text('show_print_12_message', value=MODELS['B2']))
        print(CONTENT.text('show_print_7'))
        print(CONTENT.text('show_print_8'))
    elif topic == 'voornaamwoorden':
        print(CONTENT.text('show_print_13'))
        print(CONTENT.text('show_print_14'))
        print(CONTENT.text('show_print_15'))
        print(CONTENT.text('show_print_16'))
        print(CONTENT.text('show_print_17'))
        print(CONTENT.text('show_print_18'))
        print(CONTENT.text('show_print_19'))
        print(CONTENT.text('show_print_20'))
    elif topic == 'werkwoorden':
        print(CONTENT.text('show_print_21'))
        print(CONTENT.text('show_print_22'))
        print(CONTENT.text('show_print_23'))
    elif topic == 'bronnen':
        print(CONTENT.text('show_print_24'))
        print(CONTENT.text('show_print_25'))
        print(CONTENT.text('show_print_26'))
        print(CONTENT.text('show_print_27'))
        print(CONTENT.text('show_print_28'))
        print(CONTENT.text('show_print_29'))
        print(CONTENT.text('show_print_30'))
        print(CONTENT.text('show_print_31'))
        print(CONTENT.text('show_print_32'))
        print(CONTENT.text('show_print_33'))
    elif topic == 'woorden':
        print(CONTENT.text('show_print_34'))
        stage = quest_system.LOCAL_QUESTS.get(game.s.get('trackedQuest'))
        if isinstance(stage, Stage) and stage.glossary():
            print(CONTENT.text('show_print_44'))
            for word, meaning in stage.glossary():
                print(CONTENT.text('show_print', word=word, meaning=meaning))
        print(CONTENT.text('show_print_35'))
    else:
        print(CONTENT.text('show_print_36'))
        print(CONTENT.text('show_print_37'))
        print(CONTENT.text('show_print_38'))
        print(CONTENT.text('show_print_39'))
        print(CONTENT.text('show_print_40'))
        print(CONTENT.text('show_print_41'))
        print(CONTENT.text('show_print_42'))
        print(CONTENT.text('show_print_43'))
