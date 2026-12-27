#!/usr/bin/env python3
"""Local, trusted-writer message and receipt ledger. No transport or wake execution."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import sys
from datetime import datetime

SCHEMA = """
CREATE TABLE messages (id TEXT PRIMARY KEY, recipient TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE receipts (id TEXT PRIMARY KEY, message_id TEXT NOT NULL REFERENCES messages(id),
 kind TEXT NOT NULL CHECK(kind IN ('acknowledged','action_reported')),
 payload TEXT NOT NULL, UNIQUE(message_id, kind));
CREATE TRIGGER messages_no_update BEFORE UPDATE ON messages BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER messages_no_delete BEFORE DELETE ON messages BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER receipts_no_update BEFORE UPDATE ON receipts BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER receipts_no_delete BEFORE DELETE ON receipts BEGIN SELECT RAISE(ABORT,'immutable'); END;
"""
MESSAGE_FIELDS = {"id", "sender", "recipient", "kind", "time", "task", "body"}
RECEIPT_FIELDS = {"id", "message_id", "actor", "kind", "time", "evidence"}

def validate(obj, fields):
    if not isinstance(obj, dict) or set(obj) != fields or any(
        not isinstance(v, str) or not v.strip() or len(v.encode("utf-8")) > 8192 for v in obj.values()
    ):
        raise ValueError("Required nonempty bounded text fields must match the contract")
    timestamp = datetime.fromisoformat(obj["time"].replace("Z", "+00:00"))
    if timestamp.utcoffset() is None:
        raise ValueError("Timestamp requires explicit timezone")
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

@contextmanager
def connect(path, read_only=False):
    mode = 'ro' if read_only else 'rw'
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=' + mode, uri=True, timeout=10)
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            yield conn
    finally:
        conn.close()

def init(path):
    path = Path(path)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with connect(path) as conn:
        conn.executescript(SCHEMA)
    return {"initialized": True, "wake_dispatched": False}

def post(path, obj):
    data = validate(obj, MESSAGE_FIELDS)
    if obj["kind"] not in {"note", "directed_wake_intent"}:
        raise ValueError("Unsupported message kind")
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        prior = conn.execute("SELECT payload FROM messages WHERE id=?", (obj["id"],)).fetchone()
        if prior:
            if prior[0] != data:
                raise ValueError("Message ID already exists with other content")
            state = "already_present"
        else:
            conn.execute("INSERT INTO messages VALUES (?, ?, ?)", (obj["id"],obj["recipient"],data))
            state = "stored"
    with connect(path, read_only=True) as conn:
        saved = conn.execute("SELECT payload FROM messages WHERE id=?", (obj["id"],)).fetchone()
    if not saved or saved[0] != data:
        raise ValueError("Message readback differs")
    return {"status":state,"message_id":obj["id"],"readback":True,"wake_dispatched":False}

def receipt(path, obj):
    data = validate(obj, RECEIPT_FIELDS)
    if obj["kind"] not in {"acknowledged","action_reported"}:
        raise ValueError("Unsupported receipt kind")
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        message = conn.execute("SELECT recipient FROM messages WHERE id=?", (obj["message_id"],)).fetchone()
        if not message or message[0] != obj["actor"]:
            raise ValueError("Only the addressed actor label may record a receipt; local labels are not authentication")
        prior = conn.execute("SELECT payload FROM receipts WHERE id=?", (obj["id"],)).fetchone()
        if prior:
            if prior[0] != data:
                raise ValueError("Receipt ID already exists with other content")
            state = "already_present"
        else:
            if conn.execute("SELECT 1 FROM receipts WHERE message_id=? AND kind=?", (obj["message_id"],obj["kind"])).fetchone():
                raise ValueError("Receipt kind is already recorded; use a separate follow-up message for corrections")
            if obj["kind"] == "action_reported" and not conn.execute(
                "SELECT 1 FROM receipts WHERE message_id=? AND kind='acknowledged'", (obj["message_id"],)
            ).fetchone():
                raise ValueError("Record explicit acknowledgement first")
            conn.execute("INSERT INTO receipts VALUES (?,?,?,?)", (obj["id"],obj["message_id"],obj["kind"],data))
            state = "stored"
    with connect(path, read_only=True) as conn:
        saved = conn.execute("SELECT payload FROM receipts WHERE id=?", (obj["id"],)).fetchone()
    if not saved or saved[0] != data:
        raise ValueError("Receipt readback differs")
    return {"status":state,"receipt_id":obj["id"],"readback":True,"authority_changed":False,"wake_dispatched":False}

def inbox(path, recipient):
    with connect(path, read_only=True) as conn:
        conn.execute("BEGIN")
        rows = conn.execute("SELECT payload FROM messages WHERE recipient=? ORDER BY rowid", (recipient,)).fetchall()
        messages = [json.loads(row[0]) for row in rows]
        return {"recipient":recipient, "messages":[{"message":m,"receipts":[json.loads(row[0]) for row in conn.execute(
            "SELECT payload FROM receipts WHERE message_id=? ORDER BY rowid",(m["id"],))]} for m in messages],
                "wake_dispatched":False,"authentication":"none; trusted local process only"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    for name in ("post", "receipt"):
        cmd = sub.add_parser(name, help=("note or directed_wake_intent" if name=="post" else "acknowledged or action_reported")); cmd.add_argument("json_file", type=Path)
    cmd = sub.add_parser("list"); cmd.add_argument("recipient")
    args = parser.parse_args()
    try:
        if args.command == "init":
            result = init(args.database)
        elif args.command == "list":
            result = inbox(args.database,args.recipient)
        else:
            result = {"post":post,"receipt":receipt}[args.command](args.database,json.loads(args.json_file.read_text(encoding="utf-8")))
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError, OSError, sqlite3.Error) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
