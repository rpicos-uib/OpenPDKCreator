#!/usr/bin/env python3
"""Convenience launcher for the PDK Wizard from the repository root.

Equivalent to running `python3 -m pdk_wizard` from scripts/, but usable
as `python3 wizard.py` from openmempdk/ itself. See
scripts/pdk_wizard/README.md and docs/ADR/0002-rule-database-and-pdk-wizard.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from pdk_wizard.gui.app import main

if __name__ == "__main__":
    main()
