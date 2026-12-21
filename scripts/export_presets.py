#!/usr/bin/env python3
"""Convenience wrapper for running the iso-eq-presets CLI directly from a source checkout."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
SRC_DIR: Final[Path] = REPO_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from iso_eq_presets.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
