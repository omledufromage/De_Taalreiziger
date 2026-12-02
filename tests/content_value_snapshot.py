"""Fingerprint exported content and exercise records independent of hash seed."""
from dataclasses import fields, is_dataclass
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys


def canonical(value):
    kind = type(value)
    if kind in (str, int, float, bool) or value is None:
        return value
    if isinstance(value, dict):
        return ['dict', [[canonical(key), canonical(item)] for key, item in value.items()]]
    if isinstance(value, (set, frozenset)):
        entries = [canonical(item) for item in value]
        return [kind.__name__, sorted(entries, key=lambda item: json.dumps(item, ensure_ascii=False))]
    if isinstance(value, (tuple, list)):
        return [kind.__name__, [canonical(item) for item in value]]
    if is_dataclass(value) and not isinstance(value, type):
        return [kind.__name__, [[item.name, canonical(getattr(value, item.name))] for item in fields(value)]]
    if callable(value):
        return ['callable', value.__qualname__]
    raise TypeError(kind.__name__)


PACKAGE_NAME = 'taalreiziger'


def content_hashes(directory):
    package = directory / 'src' / PACKAGE_NAME   # the package folder
    modules = sorted({f'{PACKAGE_NAME}.{file.parent.name}.{file.stem}' for category in ('quests', 'story', 'language', 'engine')
                      for file in (package / category).glob('*.py') if file.stem != '__init__'} | {f'{PACKAGE_NAME}.terminal'})
    result = {}
    for module_name in modules:
        module = import_module(module_name)
        constants = {}
        for name, value in vars(module).items():
            if name.isupper():
                try:
                    record = canonical(value)
                except TypeError:
                    continue
                serialized = json.dumps(record, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
                constants[name] = sha256(serialized).hexdigest()
        result[module_name] = constants
    return result


if __name__ == '__main__':
    project = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(project)); sys.path.insert(0, str(project / 'src'))
    print(json.dumps(content_hashes(project), ensure_ascii=False, indent=2))
