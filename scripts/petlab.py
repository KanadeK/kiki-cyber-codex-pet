#!/usr/bin/env python3
"""Run the project CLI directly from a source checkout."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kiki_petlab.cli import main  # noqa: E402

raise SystemExit(main())
