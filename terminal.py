#!/usr/bin/env python3
"""Launch the De Taalreiziger terminal game."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from taalreiziger.launcher import main  # noqa: E402   (imports taalreiziger.terminal only to play)


if __name__ == '__main__':
    sys.exit(main())
