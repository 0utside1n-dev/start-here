#!/usr/bin/env python3
"""Opt-in loopback HTTP adapter for the existing private SQLite message ledger.

No external listener, registry mutation, notification or wake dispatch.
"""
import argparse
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3

import inbox

MAX_BODY = 65536
TOKEN = re.compile(r"[A-Za-z0-9_-]{43,128}")
DIGEST = re.compile(r"[0-9a-f]{64}")
ACTOR = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


class Refusal(Exception):
    def __init__(self, status, text):
        self.status, self.text = status, text


def require(condition, status, text):
    if not condition:
        raise Refusal(status, text)


def actor_config(path):
    """Explicit private identity/task/send/receipt scopes; reload per request."""
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list) or not 0 < len(items) <= 100:
            raise ValueError
        actors, digests = {}, set()
        for x in items:
            if (not isinstance(x, dict) or set(x) != {"actor", "token_sha256", "tasks", "send_to", "receipts"}
                    or not isinstance(x["actor"], str) or not ACTOR.fullmatch(x["actor"])
                    or not isinstance(x["token_sha256"], str) or not DIGEST.fullmatch(x["token_sha256"])
                    or x["actor"] in actors or x["token_sha256"] in digests
                    or type(x["receipts"]) is not bool):
                raise ValueError
            for field in ("tasks", "send_to"):
                a = x[field]
                if not isinstance(a, list) or len(a) > 1000 or any(
                    not isinstance(v, str) or not ACTOR.fullmatch(v) for v in a
                ) or len(a) != len(set(a)):
                    raise ValueError
            actors[x["actor"]] = x
            digests.add(x["token_sha256"])
        if any(target not in actors for a in actors.values() for target in a["send_to"]):
            raise ValueError
        return actors
    except (ValueError, OSError, TypeError):
        raise Refusal(503, "Identity configuration unavailable") from None


def authenticate(header, actors):
    scheme, sep, token = (header or "").partition(" ")
    require(sep and scheme.lower() == "bearer" and TOKEN.fullmatch(token),
            401, "Authentication required")
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    match = None
    for a in actors.values():
        if hmac.compare_digest(digest, a["token_sha256"]):
            match = a
    require(match is not None, 401, "Authentication required")
    return match


def scoped_id(value, actor, task):
    # The local ledger uses global IDs. Reserve the sender/actor+task namespace for
    # authenticated operations so a caller cannot probe another scope via collisions.
    prefix = actor + ":" + task + ":"
    return isinstance(value, str) and value.startswith(prefix) and ACTOR.fullmatch(value[len(prefix):])


def handler(database, auth_file):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never log request paths, records or authorization headers.

        def send_json(self, status, obj):
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def payload(self):
            require(self.headers.get_content_type() == "application/json", 415, "Expected JSON")
            value = self.headers.get("Content-Length", "")
            require(re.fullmatch(r"[0-9]{1,5}", value), 400, "Content length required")
            require(int(value) <= MAX_BODY, 413, "Request too large")
            try:
                return json.loads(self.rfile.read(int(value)).decode("utf-8"))
            except (ValueError, UnicodeError):
                raise Refusal(400, "Invalid JSON") from None

        def scoped(self, actor):
            data = inbox.inbox(database, actor["actor"])
            return [row for row in data["messages"] if row["message"]["task"] in actor["tasks"]]

        def serve(self, method):
            try:
                actors = actor_config(auth_file)
                actor = authenticate(self.headers.get("Authorization"), actors)
                if method == "GET" and self.path == "/v1/capabilities":
                    return self.send_json(200, {"service": "portable-inbox", "version": "0.1",
                        "actor": actor["actor"], "tasks": actor["tasks"],
                        "send_to": actor["send_to"], "receipts": actor["receipts"],
                        "wake_dispatched": False, "authority_changed": False})
                if method == "GET" and self.path == "/v1/inbox":
                    return self.send_json(200, {"recipient": actor["actor"], "messages": self.scoped(actor),
                        "wake_dispatched": False, "authority_changed": False})
                if method == "POST" and self.path == "/v1/messages":
                    item = self.payload()
                    inbox.validate(item, inbox.MESSAGE_FIELDS)
                    actors = actor_config(auth_file)
                    actor = authenticate(self.headers.get("Authorization"), actors)
                    target = actors.get(item["recipient"])
                    require(item["sender"] == actor["actor"] and item["recipient"] in actor["send_to"]
                            and item["task"] in actor["tasks"] and target is not None
                            and item["task"] in target["tasks"], 403, "Outside message scope")
                    require(scoped_id(item["id"], actor["actor"], item["task"]),
                            403, "Outside message ID scope")
                    result = inbox.post(database, item)
                    result["authority_changed"] = False
                    return self.send_json(201 if result["status"] == "stored" else 200, result)
                if method == "POST" and self.path == "/v1/receipts":
                    item = self.payload()
                    inbox.validate(item, inbox.RECEIPT_FIELDS)
                    actors = actor_config(auth_file)
                    actor = authenticate(self.headers.get("Authorization"), actors)
                    own = next((row["message"] for row in self.scoped(actor)
                                if row["message"]["id"] == item["message_id"]), None)
                    require(actor["receipts"] and item["actor"] == actor["actor"] and own is not None,
                            403, "Outside receipt scope")
                    require(scoped_id(item["id"], actor["actor"], own["task"]),
                            403, "Outside receipt ID scope")
                    result = inbox.receipt(database, item)
                    return self.send_json(201 if result["status"] == "stored" else 200, result)
                return self.send_json(404, {"error": "Unknown route"})
            except Refusal as ex:
                return self.send_json(ex.status, {"error": ex.text})
            except ValueError:
                return self.send_json(409, {"error": "Invalid or conflicting record; inspect current own inbox"})
            except (OSError, sqlite3.Error):
                return self.send_json(503, {"error": "Ledger unavailable; reconcile by exact ID before retrying"})

        def do_GET(self):
            self.serve("GET")

        def do_POST(self):
            self.serve("POST")

    return Handler


def make_server(database, auth_file, port=0):
    # The database must already exist; do not initialize, create or overwrite a registry.
    actor_config(auth_file)
    with inbox.connect(database, read_only=True) as con:
        con.execute("SELECT id FROM messages LIMIT 0")
        con.execute("SELECT id FROM receipts LIMIT 0")
    return ThreadingHTTPServer(("127.0.0.1", port), handler(database, auth_file))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("auth_file", type=Path)
    p.add_argument("--port", type=int, default=0)
    a = p.parse_args()
    try:
        with make_server(a.database, a.auth_file, a.port) as server:
            print(json.dumps({"loopback_port": server.server_port, "wake_dispatched": False}), flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (Refusal, OSError, sqlite3.Error):
        print("Could not start private loopback inbox; check exact ledger and identity configuration.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
