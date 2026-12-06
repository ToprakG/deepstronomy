"""OrbitSift CLI with the fast catalogue fetch installed.

Runs exactly like `.venv/bin/orbitsift`, but `orbitsift.catalog.orphans` is replaced by the
version in `pipeline/orbitsift_fast.py` (objects and crossmatches fetched separately, joined in
memory). See that file for the measurements behind it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orbitsift_fast  # noqa: E402

orbitsift_fast.install()

from orbitsift.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
