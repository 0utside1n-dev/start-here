#!/usr/bin/env python3
"""Offline capability planner, catalog renderer, record validator and fresh-folder generator."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
STATES = {"documented", "exposed", "eligible", "connected", "configured", "verified", "unavailable", "unknown", "revoked"}
STATUSES = {"not_started", "in_progress", "blocked", "done"}
ACTIONS = {"session_start", "capability_change", "tool_select", "checkpoint", "finish", "handoff", "decision", "connect", "install", "publish", "spend", "deploy", "migrate", "save", "claim", "research", "review", "revoke", "recover", "collaborate", "skill_handoff", "generate", "diagnose", "plugin_select", "task_design", "module_change", "model_select", "delegate"}

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def safe_path(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Missing or unsafe catalog path: {relative}")
    return path

def catalog(root=ROOT):
    obj = read_json(root / "catalog/capabilities.json")
    if obj.get("schema_version") != "0.1":
        raise ValueError("Unsupported catalog schema")
    caps = {c["id"]: c for c in obj["capabilities"]}
    mods = {m["id"]: m for m in obj["modules"]}
    if len(caps) != len(obj["capabilities"]) or len(mods) != len(obj["modules"]) or set(caps) & set(mods):
        raise ValueError("Duplicate catalog ID")
    for c in caps.values():
        safe_path(root, c["recipe"])
        if set(c["requires"]) & set(c["optional"]) or set(c["requires"] + c["optional"]) - set(caps):
            raise ValueError(f"Invalid dependency: {c['id']}")
        dependencies(c["id"], caps)
    for m in mods.values():
        safe_path(root, m["path"])
        if set(m["requires"]) - set(caps) or set(m["triggers"]) - ACTIONS:
            raise ValueError(f"Invalid module reference: {m['id']}")
    return caps, mods

def dependencies(target, caps):
    ordered, active = [], set()
    def walk(cid):
        if cid in active:
            raise ValueError(f"Cycle at {cid}")
        if cid in ordered:
            return
        if cid not in caps:
            raise ValueError(f"Unknown capability {cid}")
        active.add(cid)
        for needed in caps[cid]["requires"]:
            walk(needed)
        active.remove(cid)
        ordered.append(cid)
    walk(target)
    return ordered

def validate_profile(profile, caps):
    if profile.get("schema_version") != "0.1" or profile.get("authoritative_store") not in {"manual", "files", "sheets", "worker", "github", "git"}:
        raise ValueError("Invalid profile schema/store")
    if set(profile.get("selected", [])) - set(caps):
        raise ValueError("Unknown selected capability")
    for cid, observation in profile.get("observations", {}).items():
        if cid not in caps or observation.get("state") not in STATES:
            raise ValueError(f"Invalid observation {cid}")
        if observation["state"] == "verified" and not observation.get("receipt"):
            raise ValueError(f"Verified without receipt: {cid}")
    return profile

def observation_matches(cid, observation, cap, profile, action):
    """Match recorded test scope; never infer present access or authorization."""
    if not observation or observation.get("state") != "verified":
        return False, (observation or {}).get("state", "missing")
    target = profile.get("destinations", {}).get(cid)
    if cid == "workspace.core" and target is None:
        target = profile.get("workspace")
    if not isinstance(target, str) or not target or observation.get("target") != target:
        return False, "target missing or changed"
    if observation.get("capability_version") != cap.get("version", "0.1"):
        return False, "capability version missing or changed"
    actions = observation.get("actions")
    if not isinstance(actions, list) or action not in actions:
        return False, "action not tested"
    return True, "recorded receipt matches declared target, version and action; recheck current access"

def plan(target, action, profile=None, root=ROOT):
    caps, mods = catalog(root)
    profile = validate_profile(profile or read_json(root / "templates/profile.json"), caps)
    required = dependencies(target, caps)
    observations = profile.get("observations", {})
    chosen = set(required) | set(profile["selected"])
    # Revoked/unavailable optional routes only load on route diagnosis or explicit selection.
    diagnostic = action in {"diagnose", "recover", "revoke", "connect", "capability_change"}
    if not diagnostic:
        chosen -= {c for c in chosen - set(required)
                   if observations.get(c, {}).get("state") in {"revoked", "unavailable"}}
    matches = {c: observation_matches(c, observations.get(c), caps[c], profile, action)
               for c in sorted(set(required) | set(profile["selected"]))}
    eligible_modules = [m["path"] for m in mods.values()
                        if action in m["triggers"] and set(m["requires"]) <= chosen]
    return {"target": target, "package_status": caps[target]["status"], "recipe": caps[target]["recipe"],
            "required_order": required, "optional": caps[target]["optional"],
            "verified_with_recorded_receipt": [c for c in required if observations.get(c, {}).get("state") == "verified"],
            "matched_receipts": [c for c in required if matches[c][0]],
            "unverified_or_missing": [c for c in required if not matches[c][0]],
            "observation_checks": {c: reason for c, (_, reason) in matches.items()},
            "read_for_action": list(dict.fromkeys(eligible_modules)),
            "authority": "Recorded observations are not permissions or current access. Check actual action, target, scope and applicable safeguards.",
            "mutation": "none"}

CONTEXT_ACTIVE = {"adopted", "active", "in_use", "in use"}
CONTEXT_CANDIDATE = {"candidate", "draft", "proposed"}
CONTEXT_INACTIVE = CONTEXT_CANDIDATE | {"superseded", "revoked"}
CONTEXT_REPLACES = CONTEXT_ACTIVE | {"superseded", "revoked"}

def context_lifecycle(records):
    """Validate explicit append-only lifecycle; missing status is legacy lookup-only."""
    previous, replacements = {}, {}
    for card in records:
        cid = card["id"]
        if not all(isinstance(card.get(k), str) and card[k].strip() for k in ("path", "purpose", "version")):
            raise ValueError(f"Invalid context record {cid}")
        trigger = card.get("read_when")
        triggers = [trigger] if isinstance(trigger, str) else trigger
        if not isinstance(triggers, list) or not triggers or not all(isinstance(t, str) and t.strip() for t in triggers):
            raise ValueError(f"Invalid context triggers {cid}")
        if len(set(triggers)) != len(triggers):
            raise ValueError(f"Duplicate context trigger {cid}")
        status = card.get("status")
        if isinstance(status, str): status = status.lower()
        if "status" in card and (not isinstance(status, str) or status not in CONTEXT_ACTIVE | CONTEXT_INACTIVE):
            raise ValueError(f"Invalid context status {cid}")
        refs = card.get("supersedes", [])
        refs = [refs] if isinstance(refs, str) else refs
        if not isinstance(refs, list) or not all(isinstance(ref, str) and ref in previous for ref in refs) or len(set(refs)) != len(refs):
            raise ValueError(f"Invalid context supersession {cid}")
        if status in CONTEXT_ACTIVE:
            # Adopting a proposed replacement cannot leave its intended predecessor active
            # or quietly resurrect a candidate based on a retired version.
            pending, seen = list(refs), set()
            while pending:
                ref = pending.pop()
                if ref in seen: continue
                seen.add(ref)
                prior_status, prior_refs = previous[ref]
                if prior_status in CONTEXT_CANDIDATE:
                    pending.extend(prior_refs)
                elif prior_status in CONTEXT_ACTIVE and ref not in refs:
                    raise ValueError(f"Adoption must identify the proposed active predecessor {ref}")
        if status in CONTEXT_REPLACES:
            for ref in refs:
                if ref in replacements:
                    raise ValueError(f"Conflicting context replacement {ref}; reconcile source")
                replacements[ref] = cid
        previous[cid] = (status, refs)
    return replacements

def verify_records(data):
    if data.get("schema_version") != "0.1":
        raise ValueError("Unsupported record version")
    all_ids = set()
    for collection in ("tasks", "handoffs", "decisions", "context"):
        for record in data[collection]:
            rid = record["id"]
            if not isinstance(rid, str) or not rid.strip() or rid in all_ids:
                raise ValueError(f"Missing or duplicate ID in {collection}")
            all_ids.add(rid)
    tasks = {t["id"]: t for t in data["tasks"]}
    graph = {i: {"requires": t["depends_on"]} for i, t in tasks.items()}
    for i, t in tasks.items():
        if not t.get("outcome") or not t.get("done_when") or t["status"] not in STATUSES:
            raise ValueError(f"Invalid task {i}")
        if not isinstance(t["depends_on"], list) or not all(isinstance(d, str) for d in t["depends_on"]) or len(set(t["depends_on"])) != len(t["depends_on"]):
            raise ValueError(f"Invalid or duplicate dependency {i}")
        if t["status"] == "done" and not (isinstance(t.get("receipt"), str) and t["receipt"].strip()):
            raise ValueError(f"Done without receipt {i}")
        if t["status"] == "blocked":
            if not isinstance(t.get("blocker"), str) or not t["blocker"].strip():
                raise ValueError(f"Blocked without cause {i}")
        elif t.get("blocker"):
            raise ValueError(f"Unexpected blocker {i}")
        for field in ("owner", "claim_id", "blocker", "receipt"):
            if field in t and not isinstance(t[field], str):
                raise ValueError(f"Invalid task {field} {i}")
        if t["status"] == "in_progress":
            # Manual/legacy records can be owned without a transactional claim ID.
            if not isinstance(t.get("owner"), str) or not t["owner"].strip():
                raise ValueError(f"In progress without owner {i}")
        elif t.get("owner") or t.get("claim_id"):
            raise ValueError(f"Residual owner or claim {i}; reconcile source")
        dependencies(i, graph)
    for i, t in tasks.items():
        if t["status"] in {"done", "in_progress"} and any(tasks[d]["status"] != "done" for d in t["depends_on"]):
            raise ValueError(f"Active or done task has unmet dependency {i}")
    for handoff in data["handoffs"]:
        if handoff["task"] not in tasks or not all(handoff.get(k) for k in ("time", "actor", "event", "next", "authority")):
            raise ValueError(f"Invalid handoff {handoff['id']}")
    context_lifecycle(data["context"])
    ready = [i for i, t in tasks.items() if t["status"] == "not_started" and not t.get("blocker") and not t.get("owner") and not t.get("claim_id")
             and all(tasks[d]["status"] == "done" for d in t["depends_on"])]
    return {"records": {k: len(data[k]) for k in ("tasks", "handoffs", "decisions", "context")}, "ready": ready}

def install_core(root=ROOT):
    """Pin copied operating modules; preserve one source catalog and exact byte hashes."""
    _, mods = catalog(root)
    contents = {"START-HERE.md": (root / "START-HERE.md").read_text(),
                "workspace.py": (root / "tools/workspace.py").read_text()}
    entries = []
    for m in mods.values():
        if m["requires"] == ["workspace.core"] and m["kind"] in {"context", "playbook", "template", "workflow"} and (
            m["path"].startswith("playbooks/") or m["path"].startswith("templates/")
        ):
            path = m["path"]
            content = (root / path).read_text()
            contents[path] = content
            entries.append({**m, "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()})
    contents["modules.json"] = json.dumps({"schema_version": "0.1", "catalog_version": read_json(root / "catalog/capabilities.json").get("catalog_version","0.1"),
        "kernel_sha256": hashlib.sha256(contents["START-HERE.md"].encode("utf-8")).hexdigest(),
        "modules": entries}, indent=2) + "\n"
    return {".start-here/" + k: v for k, v in contents.items()}

def installed_context(index_path, action):
    """Read-only selection; refuse missing, escaped or changed installed source."""
    index_path = Path(index_path).resolve()
    index = read_json(index_path)
    root = index_path.parent
    if index.get("schema_version") != "0.1":
        raise ValueError("Unsupported installed module index")
    kernel = safe_path(root, "START-HERE.md")
    if hashlib.sha256(kernel.read_bytes()).hexdigest() != index["kernel_sha256"]:
        raise ValueError("Installed kernel drift; reconcile version before use")
    selected = []
    seen = set()
    for entry in index["modules"]:
        if entry["id"] in seen:
            raise ValueError("Duplicate installed module ID")
        seen.add(entry["id"])
        if action not in entry["triggers"]:
            continue
        file = safe_path(root, entry["path"])
        if hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Installed module drift: " + entry["id"])
        selected.append({"id": entry["id"], "version": entry["version"], "path": str(file)})
    return selected

def session_plan(data, task_id, actor, action="session_start", index_path=None):
    """Inspect a supplied snapshot; no claim, semantic permission decision or write."""
    verified = verify_records(data)
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("Session actor label required")
    tasks = {t["id"]: t for t in data["tasks"]}
    if task_id not in tasks:
        raise ValueError("Unknown task")
    task = tasks[task_id]
    pending = [d for d in task["depends_on"] if tasks[d]["status"] != "done"]
    if task["status"] == "done":
        state = "done"
    elif task["status"] == "in_progress":
        state = "resume_requires_verified_claim" if task.get("owner") == actor else "held_by_other_or_unknown"
    elif task["status"] == "blocked" or task.get("blocker") or pending:
        state = "blocked"
    elif task.get("owner") or task.get("claim_id"):
        state = "ownership_conflict"
    else:
        state = "ready_for_claim_review" if task_id in verified["ready"] else "not_ready"
    # Exact ID matches are navigation only. Broader or free-text scopes need human/agent inspection.
    decisions, decision_lookup = [], []
    for d in data["decisions"]:
        scope = d.get("scope")
        if scope in (task_id, "workspace", "all"):
            decisions.append({"id": d["id"], "scope": scope, "status": d.get("status"),
                              "owner_words": d.get("owner_words"), "time": d.get("time")})
        elif not isinstance(scope, str) or scope not in tasks:
            decision_lookup.append({"id": d["id"], "scope": scope, "status": d.get("status")})
    relevant_context = []
    manual_context = []
    inactive_context = []
    context_conflicts = []
    superseded = context_lifecycle(data["context"])
    for c in data["context"]:
        if c["id"] in superseded:
            inactive_context.append({"id":c["id"], "status":"superseded", "replacement":superseded[c["id"]]})
            continue
        status = c.get("status", "").lower()
        if status in CONTEXT_INACTIVE:
            inactive_context.append({"id":c["id"], "status":c["status"]})
            continue
        triggers = c.get("read_when")
        triggers = [triggers] if isinstance(triggers, str) else triggers
        if status in CONTEXT_ACTIVE and action in triggers:
            relevant_context.append(c)
        else:
            manual_context.append({"id": c["id"], "purpose": c.get("purpose"), "read_when": c.get("read_when"),
                                   "status": c.get("status", "legacy_unknown")})
    return {"task": task, "actor_label": actor, "admission": state, "pending_dependencies": pending,
            "other_ready_tasks": [t for t in verified["ready"] if t != task_id and not tasks[t].get("owner") and not tasks[t].get("claim_id")],
            "handoffs": [h for h in data["handoffs"] if h["task"] == task_id],
            "dependency_receipts": [{"id": d,"status": tasks[d]["status"],"receipt": tasks[d].get("receipt")} for d in task["depends_on"]],
            "dependency_handoffs": [h for h in data["handoffs"] if h["task"] in task["depends_on"]],
            "decision_review": decisions, "decision_scope_lookup": decision_lookup, "context_for_action": relevant_context,
            "context_manual_lookup": manual_context, "context_inactive": inactive_context, "context_conflicts": context_conflicts,
            "installed_modules": installed_context(index_path, action) if index_path else [],
            "authority": "Snapshot inspection only. Reopen actual authority, verify identity/claim and interpret exact owner decisions; no permission or completion inferred.",
            "mutation": "none"}

def render_index(root=ROOT):
    caps, mods = catalog(root)
    lines = ["# Module catalog", "", "- Source: capabilities.json; regenerate this view after changes.", "",
             "| Module | Kind | Read when | Version |", "|---|---|---|---|"]
    for m in mods.values():
        lines.append(f"| [{m['title']}](../{m['path']}) | {m['kind']} | {', '.join(m['triggers'])} | {m['version']} |")
    return "\n".join(lines) + "\n"

def generate(dest, name, apply=False, root=ROOT, route="files"):
    dest = Path(dest).absolute()
    if not name.strip():
        raise ValueError("Workspace name required")
    if dest.exists() or dest.is_symlink():
        raise ValueError("Destination already exists; refusing to overwrite")
    if not dest.parent.is_dir():
        raise ValueError("Parent directory must already exist")
    profile = read_json(root / "templates/profile.json")
    profile.update(workspace=name, authoritative_store="files", selected=["workspace.core", "storage.files"])
    records = {"schema_version": "0.1", "workspace": name, "tasks": [], "handoffs": [], "decisions": [], "context": []}
    contents = {"START-HERE.md": (root / "templates/workspace-start.md").read_text(),
                "AGENTS.md": (root / "templates/workspace-agent.md").read_text(),
                "profile.json": json.dumps(profile, indent=2) + "\n",
                "records.json": json.dumps(records, indent=2) + "\n"}
    if route == "repo":
        profile.update(authoritative_store="git", selected=["workspace.core", "storage.files", "registry.repo"])
        records["registry_format"] = "git-events-0.1"
        contents = {
            "START-HERE.md": (root / "templates/repo-start.md").read_text(),
            "AGENTS.md": (root / "templates/repo-agent.md").read_text(),
            "profile.json": json.dumps(profile, indent=2) + "\n",
            "registry/base.json": json.dumps(records, indent=2) + "\n",
            "registry/events/.gitkeep": "",
            ".start-here/registry.py": (root / "tools/registry.py").read_text(),
            ".start-here/workspace.py": (root / "tools/workspace.py").read_text(),
            ".start-here/git-registry.md": (root / "docs/git-registry.md").read_text().replace("python3 tools/registry.py", "python3 .start-here/registry.py"),
            ".start-here/records.md": (root / "docs/records.md").read_text().replace(
                "(sheets-registry.md)", "(https://github.com/0utside1n-dev/start-here/blob/main/docs/sheets-registry.md)"),
            ".start-here/github-connected-registry.md": (root / "docs/github-connected-registry.md").read_text()
                .replace("python3 tools/registry.py", "python3 .start-here/registry.py")
                .replace("(../tools/README.md)", "(https://github.com/0utside1n-dev/start-here/blob/main/tools/README.md)")
                .replace("(../recipes/composio.md)", "(https://github.com/0utside1n-dev/start-here/blob/main/recipes/composio.md)"),
            ".gitignore": "__pycache__/\n*.pyc\n*.sqlite\n*.sqlite-*\n*.db\n*.db-*\n.env\n.env.*\nstaged/\n",
        }
    elif route != "files":
        raise ValueError("Unknown workspace route")
    contents.update(install_core(root))
    result = {"destination": str(dest), "files": list(contents), "applied": False, "verified": False}
    if apply:
        dest.mkdir(mode=0o700, exist_ok=False)
        for file, content in contents.items():
            (dest / file).parent.mkdir(parents=True, exist_ok=True)
            with (dest / file).open("x", encoding="utf-8", newline="\n") as out:
                out.write(content)
        result["applied"] = True
        result["verified"] = all((dest / k).read_text(encoding="utf-8") == v for k, v in contents.items())
        if not result["verified"]:
            raise ValueError("Readback mismatch; preserve partial state")
        verify_records(read_json(dest / ("registry/base.json" if route == "repo" else "records.json")))
    return result

def check(root=ROOT):
    caps, mods = catalog(root)
    if (root / "catalog/index.md").read_text() != render_index(root):
        raise ValueError("Catalog drift; regenerate")
    # Relative Markdown links in public materials must resolve. External availability is not inferred.
    for file in root.rglob("*.md"):
        if "__pycache__" in file.parts or ".git" in file.parts:
            continue
        for link in re.findall(r"\]\(([^)\s]+)\)", file.read_text()):
            if "://" in link or link.startswith("#"):
                continue
            candidate = (file.parent / link.split("#", 1)[0]).resolve()
            if not candidate.is_relative_to(root) or not candidate.exists():
                raise ValueError(f"Unresolved local link in {file.relative_to(root)}: {link}")
    verify_records(read_json(root / "examples/event.json"))
    validate_profile(read_json(root / "templates/profile.json"), caps)
    return {"capabilities": len(caps), "modules": len(mods), "local_links": "ok", "catalog": "in_sync", "sample_records": "valid"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("check")
    p = subs.add_parser("catalog"); p.add_argument("--write", action="store_true")
    p = subs.add_parser("plan"); p.add_argument("target"); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--profile", type=Path)
    p = subs.add_parser("generate"); p.add_argument("--destination", type=Path, required=True); p.add_argument("--name", required=True); p.add_argument("--apply", action="store_true"); p.add_argument("--route", choices=["files", "repo"], default="files")
    p = subs.add_parser("verify"); p.add_argument("records", type=Path)
    p = subs.add_parser("session"); p.add_argument("records", type=Path); p.add_argument("task"); p.add_argument("--actor", required=True); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--index", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "catalog":
            content = render_index()
            if args.write:
                (ROOT / "catalog/index.md").write_text(content, encoding="utf-8")
                print("Catalog regenerated.")
            else:
                print(content, end="")
            return 0
        if args.command == "check": result = check()
        elif args.command == "plan": result = plan(args.target, args.action, read_json(args.profile) if args.profile else None)
        elif args.command == "verify": result = verify_records(read_json(args.records))
        elif args.command == "session": result = session_plan(read_json(args.records), args.task, args.actor,args.action,args.index)
        else: result = generate(args.destination, args.name, args.apply, route=args.route)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Not verified: {exc}", file=sys.stderr); return 1

if __name__ == "__main__":
    raise SystemExit(main())
