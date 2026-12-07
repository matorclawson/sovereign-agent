"""Resolve the managed scratch directory for development smoke checks."""

import os
import sys
from pathlib import Path

MAC_MINI_ROOT = Path("/Volumes/ZeoWorkCS/zeo")


def scratch_directory() -> Path:
    """Create and return the product scratch parent under ZEO_ROOT."""
    configured = os.environ.get("ZEO_ROOT")
    if configured is not None:
        root = Path(configured)
        if not root.is_absolute():
            raise ValueError("ZEO_ROOT must be an absolute path")
    elif sys.platform == "darwin":
        root = MAC_MINI_ROOT if MAC_MINI_ROOT.is_dir() else Path("/Users/Shared/zeo")
    else:
        root = Path("/srv/zeo")

    root = root.resolve()
    scratch = (root / "tmp" / "sovereign-agent").resolve()
    if not scratch.is_relative_to(root):
        raise ValueError("Sovereign Agent scratch resolves outside ZEO_ROOT")
    scratch.mkdir(parents=True, exist_ok=True)
    return scratch


if __name__ == "__main__":
    try:
        print(scratch_directory())
    except (OSError, ValueError) as error:
        sys.exit(f"Sovereign Agent scratch: {error}")
