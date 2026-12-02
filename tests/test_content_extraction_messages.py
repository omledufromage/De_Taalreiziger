"""The snapshot comparison in test_content_extraction names the keys that differ."""
from pathlib import Path
path = Path(__file__).parent / 'test_content_extraction.py'
head = path.read_text(encoding='utf-8').split('\nFIXTURES =')[0]
ns = {'__file__': str(path)}
exec(compile(head, str(path), 'exec'), ns)
d = ns['differences']
assert d({'a': {'b': 1, 'c': 2}}, {'a': {'b': 1, 'c': 3}}) == 'a/c'
assert d({'a': 1}, {'a': 1, 'z': 2}) == 'z (added)'
assert d({'a': 1}, {}) == 'a (removed)'
assert d({'a': 1}, {'a': 1}) == ''
print('ok')
