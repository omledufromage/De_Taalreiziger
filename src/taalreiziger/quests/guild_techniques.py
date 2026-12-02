"""Ongoing uses for craftwork that a character has already mastered."""

from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.quests.linked_quest import Stage, remember_alternative

COURIER = 'guild_courier:case'
MERCHANT = 'guild_merchant:kit'
SCHOLAR = 'guild_scholar:copy'
KIT = 'prepared_travel_kit'
NOTEBOOK = 'scholar_notebook'
NOTE_CAPACITY = 12
CASE_QUEST = 'routebook:copying'
CASE_ROOM = 'routebook_yt_copy'
DELIVERY_SLOT = 'onderzoek de bezorglijst'
DRY_COPY = (CONTENT.text('dry_copy'))


def learned(game, task):
    return game.s['foundation'].get(task, {}).get('complete', False)


def courier(game):
    from taalreiziger.quests.quest_system import missing_prerequisite

    if not learned(game, COURIER):
        print(CONTENT.text('courier_print'))
    elif (game.s['room'] != CASE_ROOM or CASE_QUEST not in game.s.get('acceptedQuests', [])
          or missing_prerequisite(game.s, CASE_QUEST)):
        print(CONTENT.text('courier_print_2'))
    else:
        print(DRY_COPY)
        remember_alternative(game, CASE_QUEST, DELIVERY_SLOT, 'verzendkoker', DRY_COPY)
    return True


def kit(game, command):
    budget = game.s['foundation']
    supplies = game.s['wilderness']
    if not learned(game, MERCHANT):
        print(CONTENT.text('kit_print'))
    elif command == 'gebruik reispakket':
        if not budget.get(KIT):
            print(CONTENT.text('kit_print_2'))
        else:
            budget.pop(KIT)
            supplies['hunger'] = max(0, supplies['hunger'] - 35)
            supplies['thirst'] = max(0, supplies['thirst'] - 80)
            game.save()
            print(CONTENT.text('kit_print_3'))
    elif command in {'maak reispakket', 'maak een reispakket'}:
        print(CONTENT.text('kit_print_4'))
    elif command not in {'maak reispakket 2 water 1 brood', 'maak reispakket twee water een brood',
                         'maak reispakket twee water één brood'}:
        print(CONTENT.text('kit_print_5'))
    elif budget.get(KIT):
        print(CONTENT.text('kit_print_6'))
    elif supplies['water'] < 2 or budget['goods'].get('brood', 0) < 1:
        print(CONTENT.text('kit_print_7'))
    else:
        supplies['water'] -= 2
        budget['goods']['brood'] -= 1
        budget[KIT] = True
        game.save()
        print(CONTENT.text('kit_print_8'))
    return True


def notebook(game, command):
    if not learned(game, SCHOLAR):
        print(CONTENT.text('notebook_print_3'))
        return True
    notes = game.s['foundation'].get(NOTEBOOK, [])
    if command == 'notities':
        if notes:
            for number, note in enumerate(notes, 1):
                print(CONTENT.text('notebook_print', number=number, value=note['title'], value_3=note['source']))
        else:
            print(CONTENT.text('notebook_print_6'))
        print(CONTENT.text('notebook_print_4'))
        return True
    number = command.split()[-1]
    index = int(number) - 1 if number.isascii() and number.isdecimal() and len(number) < 3 else -1
    if command.startswith('noteer bron '):
        from taalreiziger.quests.quest_system import LOCAL_QUESTS

        stage = LOCAL_QUESTS.get(game.s.get('trackedQuest'))
        sources = stage.available_sources(game.s) if isinstance(stage, Stage) else ()
        if not 0 <= index < len(sources):
            print(CONTENT.text('notebook_print_7'))
            return True
        source = sources[index]
        if not stage.has_read_source(game.s, source):
            print(CONTENT.text('notebook_print_8'))
            return True
        key = [stage.KEY, source.command]
        if any(entry['key'] == key for entry in notes):
            print(CONTENT.text('notebook_print_9'))
        elif len(notes) >= NOTE_CAPACITY:
            print(CONTENT.text('notebook_print_2', NOTE_CAPACITY=NOTE_CAPACITY))
        else:
            note = {'key': key, 'title': stage.TITLE, 'source': source.command, 'text': stage.noted_text(game.s, source)}
            game.s['foundation'].setdefault(NOTEBOOK, []).append(note)
            game.save()
            print(CONTENT.text('notebook_print_11'))
        return True
    if not 0 <= index < len(notes):
        print(CONTENT.text('notebook_print_5'))
    elif command.startswith('wis notitie '):
        notes.pop(index)
        game.save()
        print(CONTENT.text('notebook_print_10'))
    else:
        note = notes[index]
        print(CONTENT.text('notebook_print_12_message', value=note['title'], value_2=note['source']))
        print(note['text'])
    return True


def handle(game, command):
    if command in {'gebruik verzendkoker', 'gebruik de verzendkoker'}:
        return courier(game)
    if command == 'gebruik reispakket' or command in {'maak reispakket', 'maak een reispakket'} or command.startswith('maak reispakket '):
        return kit(game, command)
    if command in {'notities', 'noteer bron'} or command.startswith(('notities ', 'noteer bron ', 'wis notitie ')):
        if command == 'noteer bron':
            print(CONTENT.text('handle_print'))
            return True
        return notebook(game, command)
    return False
