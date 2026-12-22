"""Allow running via `python -m aeh`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
