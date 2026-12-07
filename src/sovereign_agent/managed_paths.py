"""Locate Sovereign Agent organization data and managed scratch."""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

MAC_MINI_ROOT = Path("/Volumes/ZeoWorkCS/zeo")


@dataclass(frozen=True)
class OrganizationPaths:
    """Paths for an organization rooted at its logical working directory."""

    root: Path

    @property
    def config(self) -> Path:
        return self.root / "sovereign.toml"

    @property
    def database(self) -> Path:
        return self.root / ".sovereign" / "organization.db"

    @property
    def runs(self) -> Path:
        return self.root / ".sovereign" / "runs"


def authority_marker(database: Path) -> Path:
    """Locate the fencing marker next to the database that owns it."""
    return database.with_suffix(".authority")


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
