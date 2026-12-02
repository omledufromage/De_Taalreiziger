"""Guild directory, badge recognition and optional reading exchanges."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.paths import DATA_DIR
from taalreiziger.records import objects
from taalreiziger.engine import careers
from taalreiziger.terminal_colors import dialogue

GUILDS = objects.read_records(DATA_DIR / 'guilds.json')


def recognized(game):
    badge = game.s['wear'].get('insigne')
    xp = game.s['foundation']['profession_xp']
    return next((guild for role, guild in GUILDS.items()
                 if guild['badge'] == badge and game.s['room'] in guild['rooms']
                 and xp.get(role, 0) >= careers.BONUS_XP), None)


def greet(game):
    if guild := recognized(game):
        print(dialogue(game.room['npc'], guild['greeting']))
        print(CONTENT.text('greet_print'))


def handle(game, command):
    if command == 'gilde':
        for role, guild in GUILDS.items():
            print(CONTENT.text('handle_print', value=guild['name'], role=role, BONUS_XP=careers.BONUS_XP))
            for room in guild['rooms']:
                print(CONTENT.text('handle_print_3', value=game.room_name(room), value_2=game.room_region(room)))
        print(CONTENT.text('handle_print_4'))
        return True
    if command not in ('gilde gesprek', 'gilde antwoord') and not command.startswith('gilde antwoord '):
        return False
    guild = recognized(game)
    if guild is None:
        print(CONTENT.text('handle_print_5'))
        return True
    if command == 'gilde gesprek':
        print(dialogue(game.room['npc'], guild['prompt']))
        for number, choice in enumerate(guild['choices'], 1):
            print(CONTENT.text('handle_print_2', number=number, choice=choice))
        print(CONTENT.text('handle_print_6'))
        return True
    answer = command.removeprefix('gilde antwoord').strip()
    if answer not in ('1', '2'):
        print(CONTENT.text('handle_print_7'))
    elif int(answer) == guild['answer']:
        print(CONTENT.text('handle_print_8_message', value=guild['feedback']))
    else:
        print(CONTENT.text('handle_print_10_message', value=guild['feedback']))
    return True
