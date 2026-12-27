"""Actual local SQLite tests of the exact D1 candidate SQL, not a Cloudflare emulator."""
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
SQL_MODULE = (ROOT / "worker/sql.mjs").read_text()
BASE = re.search(r"export const BASE_SQL = `(.*?)`;", SQL_MODULE, re.S).group(1)
APPEND = re.search(r"export const APPEND_SQL = `(.*?)`;", SQL_MODULE, re.S).group(1)
SCHEMA = (ROOT / "worker/migrations/0001_registry.sql").read_text()
BASE_STATE = json.dumps({"schema_version": "0.1", "workspace": "Synthetic", "tasks": [],
                         "handoffs": [], "decisions": [], "context": []})


class WorkerSQLTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / "synthetic.sqlite")
        with sqlite3.connect(self.path) as db:
            db.executescript(SCHEMA)
            self.assertEqual(db.execute(BASE, (BASE_STATE,)).rowcount, 1)
            self.assertEqual(db.execute(BASE, (BASE_STATE,)).rowcount, 0)

    def test_concurrent_compare_and_append(self):
        ready = threading.Barrier(2)
        results = []
        errors = []
        def writer(oid):
            try:
                with sqlite3.connect(self.path, timeout=10) as db:
                    tip = db.execute("SELECT max(sequence) FROM registry_events").fetchone()[0]
                    ready.wait(timeout=5)
                    changed = db.execute(APPEND, (tip + 1, oid, json.dumps({"op_id": oid}), BASE_STATE, tip, oid)).rowcount
                    results.append((oid, changed))
            except Exception as error:
                errors.append(error)
        a = threading.Thread(target=writer, args=("claim-a",))
        b = threading.Thread(target=writer, args=("claim-b",))
        a.start()
        b.start()
        a.join(15)
        b.join(15)
        self.assertFalse(a.is_alive() or b.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(sorted(changed for _, changed in results), [0, 1])
        winner = next(oid for oid, changed in results if changed)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT sequence, op_id FROM registry_events ORDER BY sequence").fetchall(),
                             [(0, "__base__"), (1, winner)])
            self.assertEqual(db.execute(APPEND, (2, winner, "{}", BASE_STATE, 1, winner)).rowcount, 0)
            self.assertEqual(db.execute(APPEND, (2, "other", "{}", BASE_STATE, 0, "other")).rowcount, 0)
            self.assertEqual(db.execute(APPEND, (2, "other", "{}", BASE_STATE, 1, "other")).rowcount, 1)

    def test_append_only_and_invalid_payload(self):
        with sqlite3.connect(self.path) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE registry_events SET state = '{}' WHERE sequence = 0")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM registry_events WHERE sequence = 0")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(APPEND, (1, "bad", "not-json", BASE_STATE, 0, "bad"))
            self.assertEqual(db.execute("SELECT count(*) FROM registry_events").fetchone()[0], 1)

    def test_isolated_sql_backup_restore(self):
        with sqlite3.connect(self.path) as db:
            db.execute(APPEND, (1, "sample-op", '{"kind":"synthetic"}', BASE_STATE, 0, "sample-op"))
            expected = db.execute("SELECT * FROM registry_events ORDER BY sequence").fetchall()
            copy = str(Path(self.temp.name) / "restored.sqlite")
            # Commit source writes before taking the independent SQLite backup.
            db.commit()
            with sqlite3.connect(copy) as restored:
                db.backup(restored)
                self.assertEqual(restored.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(restored.execute("SELECT * FROM registry_events ORDER BY sequence").fetchall(), expected)
                with self.assertRaises(sqlite3.IntegrityError):
                    restored.execute("DELETE FROM registry_events WHERE sequence = 0")


if __name__ == "__main__":
    unittest.main()
