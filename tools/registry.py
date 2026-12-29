#!/usr/bin/env python3
"""Portable Git registry: immutable operations, validated replay, disposable SQLite view."""
import argparse
from contextlib import closing
import copy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from workspace import verify_records

COLLECTIONS = ("tasks", "handoffs", "decisions", "context")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
OP_FIELDS = {"op_id", "actor", "time", "kind", "task", "expected_revision", "claim_id", "data"}


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def digest(obj):
    return hashlib.sha256(encoded(obj)).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite JSON number")))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(value):
    return isinstance(value, str) and bool(value.strip())


def timestamp(value):
    if not string(value):
        return False
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def next_revision(task):
    task["revision"] += 1


def verify_state(state):
    verify_records(state)
    for task in state["tasks"]:
        require(identifier(task["id"]), "Invalid task ID")
        require(type(task["revision"]) is int and task["revision"] >= 0, "Invalid task revision")
        require(bool(task.get("blocker")) == (task["status"] == "blocked"), "Invalid task blocker state")
        active = task["status"] == "in_progress"
        require((string(task["owner"]) and identifier(task["claim_id"])) if active
                else task["owner"] == "" and task["claim_id"] == "", "Invalid task claim")
        require(isinstance(task["depends_on"], list) and len(set(task["depends_on"])) == len(task["depends_on"]),
                "Invalid dependency list")
    return state


RECOVERY_BINDING = {"task", "prior_owner", "claim_id", "expected_revision", "authorized_actor"}


def recovery_binding(decision, task, actor=None):
    """Verify a recorded exact owner authorization, not the owner's identity."""
    binding = decision.get("recovery")
    require(isinstance(binding, dict) and set(binding) == RECOVERY_BINDING and
            decision.get("status") == "adopted" and string(decision.get("owner_words")) and timestamp(decision.get("time")) and
            decision.get("scope") == task["id"] and task["status"] == "in_progress" and
            binding["task"] == task["id"] and binding["prior_owner"] == task["owner"] and
            binding["claim_id"] == task["claim_id"] and type(binding["expected_revision"]) is int and
            binding["expected_revision"] == task["revision"] and string(binding["authorized_actor"]) and
            (actor is None or actor == binding["authorized_actor"]),
            "Recovery authorization does not match the exact active claim and actor")
    return binding


def recovery_authorization(decisions, decision_id, task, actor):
    require(identifier(decision_id), "Recovery requires an exact adopted decision ID")
    decision = next((d for d in decisions if d["id"] == decision_id), None)
    require(decision is not None, "Recovery authorization not found")
    # An adopted replacement can explicitly supersede a proposal that in turn supersedes
    # an older grant. A declined proposal alone does not withdraw the original grant.
    by_id = {d["id"]: d for d in decisions}
    def references(record):
        refs = record.get("supersedes", [])
        if isinstance(refs, str):
            return [refs]
        return [ref for ref in refs if isinstance(ref, str)] if isinstance(refs, list) else []
    for replacement in decisions:
        status = replacement.get("status")
        if status not in ("adopted", "declined", "superseded"):
            continue
        pending, seen = references(replacement), set()
        while pending:
            ref = pending.pop()
            require(ref != decision_id, "Recovery authorization superseded")
            if ref in seen:
                continue
            seen.add(ref)
            prior = by_id.get(ref, {})
            if status == "adopted" and prior.get("status") == "proposed":
                pending.extend(references(prior))
    return recovery_binding(decision, task, actor)


def checked_handoff(handoff):
    require(isinstance(handoff, dict) and set(handoff) == {
        "id", "time", "verified", "evidence", "open", "next", "authority"}, "Invalid handoff fields")
    require(identifier(handoff["id"]) and timestamp(handoff["time"]) and all(string(handoff[k]) for k in
            ("time", "verified", "evidence", "open", "next", "authority")), "Incomplete handoff")
    return handoff


def apply_operation(state, op):
    verify_state(state)
    require(isinstance(op, dict) and set(op) == OP_FIELDS, "Invalid operation fields")
    require(identifier(op["op_id"]) and string(op["actor"]) and timestamp(op["time"]), "Invalid operation ID/actor/time")
    require(isinstance(op["data"], dict), "Operation data must be an object")
    data, kind = op["data"], op["kind"]
    result = copy.deepcopy(state)
    tasks = {t["id"]: t for t in result["tasks"]}
    task_id, expected, claim = op["task"], op["expected_revision"], op["claim_id"]
    require(claim is None or identifier(claim), "Invalid claim ID")

    def fields(required, optional=()):
        require(set(required) <= set(data) <= set(required) | set(optional), "Invalid data fields for operation")

    def text_fields(*keys):
        require(all(string(data.get(key)) for key in keys), "Missing operation text")

    if kind == "create":
        fields(("outcome", "done_when", "next", "depends_on"))
        text_fields("outcome", "done_when", "next")
        require(identifier(task_id) and task_id not in tasks and expected is None and claim is None,
                "Task already exists or invalid create")
        require(isinstance(data["depends_on"], list), "Expected dependency list")
        result["tasks"].append({"id": task_id, **data, "status": "not_started", "owner": "",
                                "claim_id": "", "revision": 0, "receipt": "", "blocker": ""})
    elif kind in {"decision", "context"}:
        require(task_id is None and expected is None and claim is None, "Standalone record cannot change a task")
        if kind == "decision":
            fields(("id", "time", "owner_words", "scope", "status"), ("supersedes", "recovery"))
            text_fields("id", "time", "owner_words", "scope", "status")
            require(timestamp(data["time"]), "Invalid decision time")
            require(data["status"] in {"proposed", "adopted", "declined", "superseded"}, "Invalid decision status")
            if "recovery" in data:
                require(data["scope"] in tasks, "Recovery decision needs an existing task scope")
                recovery_binding(data, tasks[data["scope"]])
            collection = "decisions"
        else:
            fields(("id", "path", "purpose", "read_when", "version"), ("trust", "status", "supersedes"))
            text_fields("id", "path", "purpose", "version")
            collection = "context"
        require(identifier(data["id"]), "Invalid record ID")
        if kind == "decision" and "supersedes" in data:
            require(any(r["id"] == data["supersedes"] for r in result[collection]), "Unknown superseded record")
        result[collection].append(copy.deepcopy(data))
    else:
        require(identifier(task_id) and task_id in tasks, "Unknown task")
        task = tasks[task_id]
        require(type(expected) is int and expected == task["revision"], "Stale task revision")
        if kind == "claim":
            fields(())
            require(task["status"] == "not_started" and not task["owner"] and not task.get("blocker") and claim is None,
                    "Task is not available")
            require(all(tasks[d]["status"] == "done" for d in task["depends_on"]), "Dependency not complete")
            task.update(status="in_progress", owner=op["actor"], claim_id=op["op_id"])
        elif kind in {"unblock", "dependencies"}:
            require(claim is None and not task["owner"], "Task has an active claim")
            if kind == "unblock":
                fields(("reason", "next")); text_fields("reason", "next")
                require(task["status"] == "blocked", "Task is not blocked")
                task.update(status="not_started", blocker="", next=data["next"])
            else:
                fields(("depends_on",))
                require(task["status"] == "not_started" and isinstance(data["depends_on"], list),
                        "Dependency edits require an unclaimed not-started task")
                task["depends_on"] = data["depends_on"]
        elif kind == "recover_claim":
            # Only the trusted designated publisher may execute this transition. The Worker separately enforces admin role.
            fields(("decision_id", "handoff"))
            require(task["status"] == "in_progress" and claim == task["claim_id"], "Missing or stale claim for recovery")
            binding = recovery_authorization(result["decisions"], data["decision_id"], task, op["actor"])
            handoff = checked_handoff(data["handoff"])
            result["handoffs"].append({**handoff, "task": task_id, "actor": op["actor"], "event": kind,
                "recovery": {**binding, "decision_id": data["decision_id"]}})
            task.update(status="not_started", owner="", claim_id="", next=handoff["next"])
        elif kind in {"progress", "complete", "block", "release"}:
            require(task["status"] == "in_progress" and task["owner"] == op["actor"] and
                    claim == task["claim_id"], "Missing or stale claim")
            fields(("handoff",), ("concern",) if kind == "progress" else ())
            handoff = checked_handoff(data["handoff"])
            if "concern" in data:
                event = data["concern"]
                require(isinstance(event, dict) and set(event) == {"id", "concern", "prior", "transition", "issue", "evidence", "responsible", "next"}, "Invalid concern fields")
                result.setdefault("concern_events_v1", []).append({**event, "task": task_id, "actor": op["actor"], "time": op["time"]})
            result["handoffs"].append({**handoff, "task": task_id, "actor": op["actor"], "event": kind})
            task["next"] = handoff["next"]
            if kind == "complete":
                require(all(tasks[d]["status"] == "done" for d in task["depends_on"]), "Dependency not complete")
                task.update(status="done", receipt=handoff["evidence"], owner="", claim_id="")
            elif kind == "block":
                task.update(status="blocked", blocker=handoff["open"], owner="", claim_id="")
            elif kind == "release":
                task.update(status="not_started", owner="", claim_id="")
        else:
            raise ValueError("Unknown operation kind")
        next_revision(task)
    return verify_state(result)


def registry_paths(root):
    directory = Path(root) / "registry"
    base, events = directory / "base.json", directory / "events"
    require(not any(p.is_symlink() for p in (directory, base, events)), "Symlink in registry path")
    require(base.is_file() and events.is_dir(), "Missing repository registry; generate a private workspace first")
    return base, events


def replay(root):
    base, events = registry_paths(root)
    state = read(base)
    require(state.get("registry_format") == "git-events-0.1", "Unsupported registry format")
    verify_state(state)
    prior = digest(state)
    seen = {}
    for i, path in enumerate(sorted(p for p in events.iterdir() if p.name != ".gitkeep"), 1):
        require(not path.is_symlink() and path.is_file(), "Unexpected registry entry")
        event = read(path)
        require(set(event) == {"sequence", "previous", "operation"} and type(event["sequence"]) is int,
                "Invalid event envelope")
        op = event["operation"]
        require(identifier(op["op_id"]) and path.name == f"{i:08d}-{op['op_id']}.json" and
                event["sequence"] == i and event["previous"] == prior, "Broken event sequence or history")
        require(op["op_id"] not in seen, "Duplicate operation in history")
        state = apply_operation(state, op)
        seen[op["op_id"]] = (op, path.name)
        prior = digest(event)
    return state, seen, prior


def prepare(root, op):
    state, seen, previous = replay(root)
    require(isinstance(op, dict) and identifier(op.get("op_id")), "Invalid operation ID")
    if op["op_id"] in seen:
        old, name = seen[op["op_id"]]
        require(encoded(old) == encoded(op), "Operation ID reused with different contents")
        return None, name, state
    result = apply_operation(state, op)
    seq = len(seen) + 1
    name = f"{seq:08d}-{op['op_id']}.json"
    return {"sequence": seq, "previous": previous, "operation": op}, name, result


def append_local(root, op, apply=False):
    """Single writer only. Shared Git publication uses a disposable clone."""
    event, name, state = prepare(root, op)
    if event is not None and apply:
        _, events = registry_paths(root)
        with (events / name).open("xb") as f:
            f.write(encoded(event))
        actual, seen, _ = replay(root)
        require(actual == state and seen[op["op_id"]][0] == op, "Event readback mismatch")
    return {"event": name, "already_present": event is None, "applied": apply or event is None,
            "state": state}


def history_snapshot(root):
    """Fingerprint the exact observed base and every event, including representation."""
    replay(root)
    base, events = registry_paths(root)
    return {"base": hashlib.sha256(base.read_bytes()).hexdigest(),
            "events": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(events.iterdir()) if p.name != ".gitkeep"}}


def verify_extension(previous, current):
    require(previous["base"] == current["base"], "Registry base changed; stop and reconcile")
    require(all(current["events"].get(name) == value for name, value in previous["events"].items()),
            "Published registry history changed; stop and reconcile")


def connector_plan(root, op, base_commit, base_tree):
    """Offline payload for a trusted Git-data connector. Caller proves remote identity/tree."""
    require(all(isinstance(sha,str) and re.fullmatch(r"[0-9a-f]{40}",sha) for sha in (base_commit,base_tree)),
            "Exact Git commit and tree SHAs required")
    event, name, _ = prepare(root, op)
    prior = history_snapshot(root)
    changes = [] if event is None else [{"path": "registry/events/"+name,
        "mode": "100644", "type": "blob", "content": encoded(event).decode("utf-8")}]
    return {"status": "already_present" if event is None else "planned",
            "base_commit": base_commit, "base_tree": base_tree, "history": prior,
            "operation": op, "event": name, "tree_entries": changes}


def connector_verify(root, plan):
    """Verify exact operation and observed prefix after a complete fresh remote materialization."""
    state, seen, tip = replay(root)
    verify_extension(plan["history"], history_snapshot(root))
    op = plan["operation"]
    if op["op_id"] not in seen:
        return {"status":"not_present", "tip":tip, "operations":len(seen)}
    saved, name = seen[op["op_id"]]
    require(encoded(saved)==encoded(op), "Operation conflict at destination")
    return {"status":"verified", "event":name, "tip":tip, "operations":len(seen),
            "ready":verify_records(state)["ready"]}


def project_sqlite(root, destination):
    state, seen, tip = replay(root)
    collections = COLLECTIONS + (("concern_events_v1",) if "concern_events_v1" in state else ())
    dest = Path(destination)
    require(not dest.exists() and not dest.is_symlink(), "SQLite destination already exists; choose a new path")
    # Exclusive creation prevents overwriting any existing file. A failed projection is never authority.
    with dest.open("xb"):
        pass
    with closing(sqlite3.connect(dest)) as db, db:
        db.executescript("""
            CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE records (collection TEXT, id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE tasks (id TEXT PRIMARY KEY, status TEXT, owner TEXT, revision INTEGER, next TEXT);
            CREATE TABLE dependencies (task TEXT, prerequisite TEXT, PRIMARY KEY(task, prerequisite));
            CREATE TABLE operations (id TEXT PRIMARY KEY, filename TEXT, payload TEXT NOT NULL);
            CREATE VIEW ready AS SELECT t.* FROM tasks t WHERE t.status='not_started'
              AND NOT EXISTS (SELECT 1 FROM dependencies d JOIN tasks p ON p.id=d.prerequisite
                WHERE d.task=t.id AND p.status!='done');
        """)
        db.executemany("INSERT INTO metadata VALUES (?,?)", [("tip", tip), ("workspace", state["workspace"])])
        for collection in collections:
            for record in state[collection]:
                db.execute("INSERT INTO records VALUES (?,?,?)", (collection, record["id"], encoded(record).decode()))
        for task in state["tasks"]:
            db.execute("INSERT INTO tasks VALUES (?,?,?,?,?)", tuple(task[k] for k in
                       ("id", "status", "owner", "revision", "next")))
            db.executemany("INSERT INTO dependencies VALUES (?,?)", [(task["id"], d) for d in task["depends_on"]])
        for oid, (op, name) in seen.items():
            db.execute("INSERT INTO operations VALUES (?,?,?)", (oid, name, encoded(op).decode()))
    with closing(sqlite3.connect(dest.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "SQLite integrity check failed")
        require(db.execute("SELECT value FROM metadata WHERE key='tip'").fetchone() == (tip,), "SQLite tip mismatch")
        records = {(collection, rid): readback for collection, rid, readback in db.execute("SELECT collection,id,payload FROM records")}
        require(records == {(c, r["id"]): encoded(r).decode() for c in collections for r in state[c]},
                "SQLite record readback mismatch")
    return {"database": str(dest), "tip": tip, "operations": len(seen), "verified": True}


def git(root, *args, check=True):
    result = subprocess.run(["git", "-c", "protocol.ext.allow=never", *args], cwd=root, text=True, capture_output=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, check=False)
    if check and result.returncode:
        raise ValueError(f"Git {args[0]} failed; inspect authorized destination and local Git configuration")
    return result


def history_anchor(remote, branch, commit, history):
    """Private receipt for a previously verified destination, not a credential or permission."""
    return {"schema_version": "0.1", "remote_sha256": hashlib.sha256(remote.encode("utf-8")).hexdigest(),
            "branch": branch, "commit": commit, "history": history}


def verify_anchor(anchor, remote, branch):
    require(isinstance(anchor, dict) and anchor.get("schema_version") == "0.1", "Invalid history anchor")
    require(anchor.get("remote_sha256") == hashlib.sha256(remote.encode("utf-8")).hexdigest() and anchor.get("branch") == branch,
            "History anchor belongs to a different destination or branch")
    require(isinstance(anchor.get("commit"), str) and re.fullmatch(r"[0-9a-f]{40}", anchor["commit"]), "Invalid anchor commit")
    history = anchor.get("history")
    require(isinstance(history, dict) and isinstance(history.get("events"), dict), "Invalid anchor history")
    require(isinstance(history.get("base"), str) and re.fullmatch(r"[0-9a-f]{64}", history["base"]), "Invalid anchor base hash")
    for name, value in history["events"].items():
        require(isinstance(name, str) and re.fullmatch(r"[0-9]{8}-[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.json", name) and
                isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "Invalid anchor event hash")
    require([int(name[:8]) for name in sorted(history["events"])] == list(range(1,len(history["events"])+1)), "Invalid anchor event prefix")
    return anchor


def save_anchor(path, anchor):
    """Create a new receipt exclusively; never rewrite or truncate a prior trusted anchor."""
    path = Path(path)
    payload = encoded(anchor)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(payload)
    require(path.read_bytes() == payload, "Anchor save readback mismatch")


def publish(remote, branch, op, private_confirmed=False, attempts=3, anchor=None):
    """Publish one operation to a user-selected private Git repo using non-force updates."""
    require(private_confirmed, "Verify destination is your private workspace before publishing")
    require(isinstance(remote, str) and remote.strip() and not remote.startswith("-"), "Invalid remote")
    if "://" in remote:
        url = urlsplit(remote)
        require(url.scheme in {"https", "ssh", "file"} and not url.password and
                not (url.scheme == "https" and url.username) and not url.query and not url.fragment,
                "Use a supported credential-free remote URL")
    require(type(attempts) is int and 1 <= attempts <= 5, "Attempts must be 1–5")
    ref_check = git(None, "check-ref-format", "--branch", branch, check=False)
    require(ref_check.returncode == 0 and ref_check.stdout.strip() == branch and not branch.startswith("-"), "Invalid branch")
    if anchor is not None:
        verify_anchor(anchor, remote, branch)
    with tempfile.TemporaryDirectory(prefix="registry-publish-") as folder:
        destination = Path(folder) / "clone"
        git(folder, "clone", "--no-tags", "--single-branch", "--branch", branch, "--", remote, str(destination))

        def fetch():
            git(destination, "fetch", "--no-tags", "origin", f"refs/heads/{branch}")
            git(destination, "checkout", "--detach", "FETCH_HEAD")
            return git(destination, "rev-parse", "HEAD").stdout.strip()

        last_head = anchor["commit"] if anchor is not None else None
        last_history = anchor["history"] if anchor is not None else None

        def checked_fetch():
            nonlocal last_head, last_history
            head = fetch()
            history = history_snapshot(destination)
            if last_head is not None:
                require(git(destination, "merge-base", "--is-ancestor", last_head, head, check=False).returncode == 0,
                        "Remote branch history moved backward or diverged; stop and reconcile")
                verify_extension(last_history, history)
            last_head, last_history = head, history
            return head

        def receipt(commit, name, already_present):
            return {"status": "verified", "already_present": already_present, "commit": commit, "event": name,
                    "anchor": history_anchor(remote, branch, commit, last_history),
                    "prior_anchor_checked": anchor is not None}

        for _ in range(attempts):
            base = checked_fetch()
            event, name, _ = prepare(destination, op)
            if event is None:
                return receipt(base, name, True)
            append_local(destination, op, True)
            git(destination, "add", "--", f"registry/events/{name}")
            git(destination, "commit", "-m", "Append registry operation")
            attempt = git(destination, "push", "origin", f"HEAD:refs/heads/{branch}", check=False)
            # Readback even after an uncertain push: never assume failure or blindly retry.
            current = checked_fetch()
            _, seen, _ = replay(destination)
            if op["op_id"] in seen:
                saved_op, saved_name = seen[op["op_id"]]
                require(encoded(saved_op) == encoded(op), "Operation conflict at destination")
                return receipt(current, saved_name, False)
            require(attempt.returncode != 0 and current != base,
                    "Publication not verified; retain staged operation and inspect destination")
            # Only a changed remote allows retry. Re-validate against its exact latest state.
        raise ValueError("Concurrent publication did not settle; retain staged operation and retry later")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="cmd", required=True)
    for cmd in ("inspect", "export", "append", "sqlite", "connector-plan", "connector-verify"):
        q = subs.add_parser(cmd); q.add_argument("workspace", type=Path)
        if cmd == "append":
            q.add_argument("operation", type=Path); q.add_argument("--apply", action="store_true")
        if cmd == "sqlite":
            q.add_argument("destination", type=Path)
        if cmd == "connector-plan":
            q.add_argument("operation", type=Path); q.add_argument("--base-commit",required=True); q.add_argument("--base-tree",required=True)
        if cmd == "connector-verify":
            q.add_argument("plan",type=Path)
    q = subs.add_parser("publish"); q.add_argument("remote"); q.add_argument("branch"); q.add_argument("operation", type=Path)
    q.add_argument("--private-confirmed", action="store_true")
    q.add_argument("--anchor", type=Path); q.add_argument("--anchor-out", type=Path)
    args = p.parse_args()
    try:
        if args.cmd == "publish":
            if args.anchor_out is not None:
                require(not args.anchor_out.exists() and not args.anchor_out.is_symlink() and args.anchor_out.parent.is_dir(),
                        "Anchor output must be a new file in an existing private folder")
            result = publish(args.remote, args.branch, read(args.operation), args.private_confirmed,
                             anchor=read(args.anchor) if args.anchor else None)
            if args.anchor_out is not None:
                try:
                    save_anchor(args.anchor_out, result["anchor"])
                    result["anchor_saved"] = True
                except (ValueError, OSError, TypeError):
                    # The remote effect was verified; retain the returned receipt and report anchor save separately.
                    result["anchor_saved"] = False
                    result["anchor_error"] = "Remote operation verified, anchor not saved; retain returned anchor and reconcile local output"

        elif args.cmd == "append":
            result = append_local(args.workspace, read(args.operation), args.apply)
        elif args.cmd == "sqlite":
            result = project_sqlite(args.workspace, args.destination)
        elif args.cmd == "connector-plan":
            result = connector_plan(args.workspace,read(args.operation),args.base_commit,args.base_tree)
        elif args.cmd == "connector-verify":
            result = connector_verify(args.workspace,read(args.plan))
        else:
            state, seen, tip = replay(args.workspace)
            result = state if args.cmd == "export" else {**verify_records(state), "operations": len(seen), "tip": tip}
        print(encoded(result).decode(), end="")
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, sqlite3.Error) as exc:
        print(f"Not verified: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
