"""Allow ``python -m rea_image`` to behave like the ``rea-image`` script."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
