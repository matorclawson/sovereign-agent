"""Exercise staged organization backups before any layout cutover."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "stage_organization_database.py"


def stage(root: Path, managed_root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root)],
        env={**os.environ, "ZEO_ROOT": str(managed_root)},
        capture_output=True,
        text=True,
    )


def test_stage_database_includes_committed_wal_data(tmp_path: Path) -> None:
    root = tmp_path / "legacy"
    database = root / ".sovereign" / "organization.db"
    database.parent.mkdir(parents=True)
    managed_root = tmp_path / "managed"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY)")
        writer.execute("CREATE TABLE example (value TEXT)")
        writer.execute("INSERT INTO schema_migrations VALUES (1)")
        writer.commit()
        writer.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        writer.execute("INSERT INTO example VALUES ('committed in WAL')")
        writer.commit()

        result = stage(root, managed_root)
        assert result.returncode == 0, result.stderr
        assert writer.execute("SELECT value FROM example").fetchall() == [("committed in WAL",)]

    receipt = Path(result.stdout.strip())
    assert receipt.is_relative_to(managed_root / "tmp" / "sovereign-agent")
    ready = json.loads(receipt.read_text())
    snapshot = receipt.parent / ready["database"]
    assert ready["schema_versions"] == [1]
    assert ready["sha256"] == hashlib.sha256(snapshot.read_bytes()).hexdigest()
    assert set(receipt.parent.iterdir()) == {receipt, snapshot}
    with closing(sqlite3.connect(snapshot)) as staged:
        assert staged.execute("PRAGMA journal_mode").fetchone() == ("delete",)
        assert staged.execute("SELECT value FROM example").fetchall() == [("committed in WAL",)]


def test_database_without_schema_history_leaves_no_ready_snapshot(tmp_path: Path) -> None:
    root = tmp_path / "legacy"
    database = root / ".sovereign" / "organization.db"
    database.parent.mkdir(parents=True)
    with closing(sqlite3.connect(database)) as source:
        source.execute("CREATE TABLE unrelated (id INTEGER)")
    managed_root = tmp_path / "managed"
    result = stage(root, managed_root)
    assert result.returncode != 0
    assert "schema_migrations" in result.stderr
    assert list((managed_root / "tmp" / "sovereign-agent").iterdir()) == []
