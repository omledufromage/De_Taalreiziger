"""Content keys the code uses before the writer has added them.

`tools/validate_content.py` lists each such key in PENDING_KEYS, one entry per key, and asks for the entry to be removed
(and the call replaced by `CONTENT.text`) as soon as the key exists in the content file."""


def optional_text(content, key, fallback=None, /, **fields):
    """The text of `key` filled with `fields`; `fallback` (filled the same way) when the key is not in the content
    file yet; None when there is neither. `key` is a texts key."""
    entry = content.record['texts'].get(key)
    text = entry['text'] if isinstance(entry, dict) else entry
    if text is None:
        text = fallback
    if text is None:
        return None
    return text.format(**fields) if fields else text
