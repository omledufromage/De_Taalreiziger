"""Optional interaction cues and the career milestone that retires them."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from taalreiziger.engine.careers import BONUS_XP


def retired(save):
    return save.get('newbie_retired', False) or any(
        isinstance(points, int) and points >= BONUS_XP
        for points in save['foundation'].get('profession_xp', {}).values()
    )


def enabled(save):
    return not retired(save) and save['wilderness'].get('tips', True)


def retire(save):
    if save.get('newbie_retired') or not retired(save):
        return False
    save['newbie_retired'] = True
    save['wilderness']['tips'] = False
    return True


def handle(game, command):
    verb, _, choice = command.partition(' ')
    if verb not in {'newbie', 'tips'}:
        return False
    if choice not in ('', 'on', 'off', 'aan', 'uit'):
        print(CONTENT.text('handle_print_2'))
        return True
    if retired(game.s):
        print(CONTENT.text('handle_print_3'))
        return True
    if choice:
        game.s['wilderness']['tips'] = choice in ('on', 'aan')
        game.save()
    state = 'aan' if enabled(game.s) else 'uit'
    print(CONTENT.text('handle_print', state=state))
    return True
