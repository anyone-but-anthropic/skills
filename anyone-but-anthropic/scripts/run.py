"""Invoke the bundled CLI from the target project's working directory."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anyone_but_anthropic.cli import main

sys.exit(main())
