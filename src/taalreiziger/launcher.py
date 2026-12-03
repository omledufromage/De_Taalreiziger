"""The one way in for `terminal.py`, `python3 -m taalreiziger` and the `taalreiziger` command (docs/design/04, 7.4).

`zijkolom` as the first argument starts the side-column viewer; anything else starts the game. The game's module
`taalreiziger.terminal` loads the whole world when it is imported, so it is imported only when the game is wanted:
the viewer starts at once and never imports it. This module imports nothing from the project at the top."""
import sys

COMMAND = 'zijkolom'


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else list(argv)
    if arguments[:1] == [COMMAND]:
        from taalreiziger.engine import side_viewer
        return side_viewer.main(arguments[1:])
    from taalreiziger import terminal
    return terminal.main()
