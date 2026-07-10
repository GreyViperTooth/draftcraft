"""Allow running draftcraft with `python -m draftcraft`."""

import sys

from draftcraft.cli import main

if __name__ == "__main__":
    sys.exit(main())
