"""Enables ``python -m paperlint_engine`` as an alternative to the
``paperlint`` console script (``cli.py``, registered in
``pyproject.toml``'s ``[project.scripts]``) -- useful when the package
is on ``PYTHONPATH``/installed editable but the script entry point
itself isn't on ``PATH``.
"""

from __future__ import annotations

import sys

from paperlint_engine.cli import main

if __name__ == "__main__":
    sys.exit(main())
