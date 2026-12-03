"""Load text by Python module identity and expose its keyed content."""
from dataclasses import dataclass
import json
from pathlib import Path

from taalreiziger.records import economy
from taalreiziger.records.objects import read_records
from taalreiziger.paths import CONTENT_DIR, PROJECT_ROOT


ROOT = CONTENT_DIR
PACKAGE = __name__.split('.')[0]  # the top-level package name; the loader never hard-codes it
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
            name = path.relative_to(PROJECT_ROOT).as_posix()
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

    def variants(self, key, /):
        """[R22] The variant list of `echoes.<key>` (`echo_<name>` an answer echo, `reaction_<name>` a quest reaction):
        entries in the shape of `echo.json` (a string, or {"text": ..., "tags": [...]}), to be filled by
        `taalreiziger.engine.echo`. A key the content does not have raises KeyError, like the other groups."""
        return tuple(self.record['echoes'][key])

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
    package, _, rest = module.partition('.')
    if package == PACKAGE and rest == 'terminal':
        return ModuleContent(read_content(ROOT / 'terminal.json'))
    section, _, name = rest.partition('.')
    if package != PACKAGE or section not in SECTIONS or not name.isidentifier():
        raise ValueError(f'Unsupported content module: {module!r}')
    return ModuleContent(read_content(ROOT / section / (name + '.json')))
