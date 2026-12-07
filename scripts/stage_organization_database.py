"""Stage a checked SQLite snapshot without activating the new organization layout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from sovereign_agent.managed_paths import OrganizationPaths, scratch_directory


def stage_database(root: Path) -> Path:
    """Copy an organization's database through SQLite's backup API."""
    source = OrganizationPaths(root).database.resolve(strict=True)
    if not source.is_file():
        raise ValueError("the organization database must be an existing file")

    stage = Path(tempfile.mkdtemp(prefix="sovereign-state-stage-", dir=scratch_directory()))
    database = stage / "organization.db"
    try:
        descriptor = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(descriptor)
        with (
            closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as original,
            closing(sqlite3.connect(database)) as staged,
        ):
            original.backup(staged)
            if staged.execute("PRAGMA journal_mode=DELETE").fetchone()[0] != "delete":
                raise ValueError("the staged snapshot could not be made standalone")
            if staged.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("the staged snapshot failed integrity_check")
            versions = [
                row[0]
                for row in staged.execute("SELECT version FROM schema_migrations ORDER BY version")
            ]
            if not versions:
                raise ValueError("the staged database has no recorded schema versions")
        with database.open("rb") as stream:
            os.fsync(stream.fileno())
            digest = hashlib.file_digest(stream, "sha256").hexdigest()

        receipt = stage / "ready.json"
        pending_receipt = stage / "ready.json.pending"
        with pending_receipt.open("x") as stream:
            json.dump(
                {"database": database.name, "schema_versions": versions, "sha256": digest}, stream
            )
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        pending_receipt.replace(receipt)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="legacy organization root")
    args = parser.parse_args()
    try:
        print(stage_database(args.root))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Could not stage the organization database: {error}\n")


if __name__ == "__main__":
    main()
