"""Terminal styles for distinct gameplay text roles."""
import os
import re
import sys


RESET = '\033[0m'


def styled(text, attributes):
    if not sys.stdout.isatty() or os.getenv('NO_COLOR') is not None:
        return text
    start = f'\033[{attributes}m'
    return start + text.replace(RESET, RESET + start) + RESET


def named_entrance(text):
    return styled(text, '38;5;213')


def bold(text):
    return styled(text, '1')


def italic(text):
    return styled(text, '3')


def dialogue(speaker, words, *, separator=' '):
    return bold(speaker + ':') + separator + italic(f'“{words}”')


def spoken_line(text):
    """Style a known speech line, preserving any surrounding narration."""
    prefix, delimiter, _ = text.partition('“')
    if not delimiter:
        return italic(text)
    if prefix.rstrip().endswith(':') and '\n' not in prefix:
        label = prefix.rstrip()
        text = bold(label) + text[len(label):]
    return re.sub(r'“[^”]*”', lambda match: italic(match[0]), text)


def source_text(command, text):
    if command.startswith(('praat ', 'spreek ')):
        return spoken_line(text)
    return text
