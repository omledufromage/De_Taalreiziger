"""Person names inside running text (TODO 19, step 1).

A person's name is stored as a heading form (`Mevrouw Peeters`, `Archivaris Ivo`). In the middle of a sentence
Dutch writes the title in lower case (`met mevrouw Peeters`, `bij archivaris Ivo`). The capital stays at the start
of a sentence, in headings and labels (the list of people in a room, the speaker label before a quoted line).
Surname particles (`De Smet`, `Van Dijk`) and first names (`Lotte Janssens`) keep their capitals: only a first word
that is in the title list is lowered.

The title list is `person_titles` of resources/content/engine/echo.json (the writer's data; step B of TODO 19 will give
each NPC its own title field). An entry is one or two lower-case words (`bewaker`, `hoge maarschalk`); the longest
leading match is lowered. `titles=` overrides the list (echo passes its own, which tests may replace).

API:
  person_titles() -> frozenset[str]          the lower-case title words
  lower_title(name, titles=None, short=None) -> str | None
        None for an empty name; `short` (npc_short_name) wins; a single word is returned as is; a first word that
        is a title is lowered; an unknown leading word gives None (the caller decides what to do)
  mid_sentence(name, titles=None, short=None) -> str
        like lower_title, but an unknown leading word leaves the name as it is (never None except for empty input: '')
  mid_sentence_list(names, titles=None) -> list[str]
"""


def person_titles():
    # Lazy: the engine module owns the content loading and the test override (echo.use_content).
    from taalreiziger.engine import echo
    return echo.person_title_words()


def lower_title(name, titles=None, short=None):
    if isinstance(short, str) and short.strip():
        return short.strip()
    if not isinstance(name, str) or not name.strip():
        return None
    words = name.split()
    if len(words) == 1:
        return name
    known = person_titles() if titles is None else titles
    # Match on single-spaced words; cut and lower the title in the name as written (any whitespace kept).
    lead = len(name) - len(name.lstrip())
    first_end = lead + len(words[0])
    if len(words) > 2:  # a two-word title (`hoge maarschalk`)
        second_start = first_end + len(name[first_end:]) - len(name[first_end:].lstrip())
        second_end = second_start + len(words[1])
        pair = [word.casefold() for word in words[:2]]
        if any(title.split() == pair for title in known):
            return name[:second_end].lower() + name[second_end:]
    if words[0].casefold() in known:
        return name[:first_end].lower() + name[first_end:]
    return None


def mid_sentence(name, titles=None, short=None):
    found = lower_title(name, titles, short)
    if found is not None:
        return found
    return name if isinstance(name, str) else ''


def mid_sentence_list(names, titles=None):
    return [mid_sentence(name, titles) for name in names]

