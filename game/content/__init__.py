"""Load text by Python module identity and expose its keyed content."""
from dataclasses import dataclass
import json
from pathlib import Path

from game.data import economy
from game.data.objects import read_records


ROOT = Path(__file__).resolve().parent
SECTIONS = frozenset({'quests', 'story', 'language', 'engine', 'data'})


class ContentError(ValueError):
    """A content file that cannot be read, decoded or parsed."""


def read_content(path):
    """Read one content file; name the file and the position of any JSON or encoding error."""
    try:
        return read_records(path)
    except ValueError as error:
        cause = error.__cause__
        try:
            name = path.relative_to(ROOT.parent.parent).as_posix()
        except ValueError:
            name = str(path)
        if isinstance(cause, json.JSONDecodeError):
            detail = f'invalid JSON at line {cause.lineno}, column {cause.colno}: {cause.msg}'
        elif isinstance(cause, UnicodeDecodeError):
            detail = f'not valid UTF-8 at byte {cause.start}: {cause.reason}'
        elif isinstance(cause, OSError):
            detail = f'cannot be read: {cause.strerror or cause}'
        else:
            detail = str(cause or error).removeprefix(f'{path.name}: ')
        raise ContentError(f'Content file {name}: {detail}') from error


@dataclass(frozen=True)
class ModuleContent:
    record: dict

    @property
    def title(self):
        return self.record['title']

    @property
    def level(self):
        return self.record['level']

    def text(self, key, /, **fields):
        return self._render('texts', key, fields)

    def feedback(self, key, /, **fields):
        return self._render('feedback', key, fields)

    def _render(self, group, key, fields):
        entry = self.record[group][key]
        text = entry['text'] if isinstance(entry, dict) else entry
        return text.format(**fields) if fields else text

    def answers(self, key):
        return tuple(self.record['answers'][key])

    def quest_reward(self):
        return economy.quest_reward(self.record['reward'])

    def quest_reward_money(self):
        return economy.quest_reward_money(self.record['reward'])


def load_content(module):
    if module == 'game.terminal':
        return ModuleContent(read_content(ROOT / 'terminal.json'))
    package, section, name = module.split('.')
    if package != 'game' or section not in SECTIONS or not name.isidentifier():
        raise ValueError(f'Unsupported content module: {module!r}')
    return ModuleContent(read_content(ROOT / section / (name + '.json')))
