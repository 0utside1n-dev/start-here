#!/usr/bin/env python3
"""Offline capability planner, catalog renderer, record validator and fresh-folder generator."""
import argparse
import copy
import hashlib
from datetime import datetime, timezone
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

RECEIPT_CONTEXT = ("host", "account", "target", "route", "scope")


def aware_time(value):
    if not isinstance(value, str):
        raise ValueError("Receipt time must be timezone-aware text")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None:
        raise ValueError("Receipt time requires timezone")
    return dt


def validate_qualification(receipt):
    fields = RECEIPT_CONTEXT + ("id", "capability_version", "expected", "actual")
    if not isinstance(receipt, dict) or not all(isinstance(receipt.get(k), str) and receipt[k].strip() for k in fields):
        raise ValueError("Incomplete structured qualification receipt")
    actions = receipt.get("actions")
    if not isinstance(actions, list) or not actions or any(not isinstance(a, str) or a not in ACTIONS for a in actions):
        raise ValueError("Invalid qualification actions")
    if len(set(actions)) != len(actions) or receipt.get("result") != "pass":
        raise ValueError("Qualification must record a passing exact check")
    checked, expires = aware_time(receipt.get("checked_at")), aware_time(receipt.get("expires_at"))
    if expires <= checked:
        raise ValueError("Receipt expiry must follow check time")
    return checked, expires


def validate_profile(profile, caps):
    if profile.get("schema_version") != "0.1" or profile.get("authoritative_store") not in {"manual", "files", "sheets", "worker", "github", "git"}:
        raise ValueError("Invalid profile schema/store")
    selected = profile.get("selected", [])
    if not isinstance(selected, list) or any(not isinstance(c, str) or c not in caps for c in selected) or len(set(selected)) != len(selected):
        raise ValueError("Invalid selected capabilities")
    observations = profile.get("observations", {})
    if not isinstance(observations, dict):
        raise ValueError("Invalid profile observations")
    for cid, observation in observations.items():
        if cid not in caps or not isinstance(observation, dict) or observation.get("state") not in STATES:
            raise ValueError(f"Invalid observation {cid}")
        if observation["state"] == "verified":
            receipt = observation.get("receipt")
            if isinstance(receipt, dict):
                validate_qualification(receipt)
            elif not isinstance(receipt, str) or not receipt.strip():
                raise ValueError(f"Verified without receipt: {cid}")
    return profile


def observation_matches(cid, observation, cap, profile, action, current, now):
    """Match a recorded effect to separately supplied current operation context, not authorization."""
    if not observation or observation.get("state") != "verified":
        return False, (observation or {}).get("state", "missing")
    receipt = observation.get("receipt")
    if not isinstance(receipt, dict):
        return False, "historical unscoped receipt; requalify, do not infer access"
    checked, expires = validate_qualification(receipt)
    if not checked <= now < expires:
        return False, "receipt stale or not yet valid"
    if receipt["capability_version"] != cap.get("version", "0.1"):
        return False, "capability version changed"
    if action not in receipt["actions"]:
        return False, "action not tested"
    target = profile.get("destinations", {}).get(cid)
    if cid == "workspace.core" and target is None:
        target = profile.get("workspace")
    if not isinstance(target, str) or not target or receipt["target"] != target:
        return False, "declared destination missing or changed"
    context = current.get(cid)
    if not isinstance(context, dict) or any(not isinstance(context.get(k), str) or not context[k].strip() for k in RECEIPT_CONTEXT):
        return False, "current host/account/target/route/scope not supplied"
    for k in RECEIPT_CONTEXT:
        if context[k] != receipt[k]:
            return False, "current " + k + " changed"
    return True, "recorded passing effect matches supplied current context, version, action and validity; recheck actual access and authority"


def plan(target, action, profile=None, root=ROOT, current=None, now=None):
    caps, mods = catalog(root)
    profile = validate_profile(profile or read_json(root / "templates/profile.json"), caps)
    current = {} if current is None else current
    if not isinstance(current, dict) or set(current) - set(caps):
        raise ValueError("Invalid current operation context")
    now = datetime.now(timezone.utc) if now is None else now
    if now.utcoffset() is None:
        raise ValueError("Current time requires timezone")
    required = dependencies(target, caps)
    observations = profile.get("observations", {})
    all_chosen = selection_closure(required + profile["selected"], caps)
    diagnostic = action in {"diagnose", "recover", "revoke", "connect", "capability_change"}
    revoked = {c for c in all_chosen if observations.get(c, {}).get("state") in {"revoked", "unavailable"}}
    # Keep explicitly requested route visible for repair, but don't present unrelated revoked chains as ordinary selections.
    chosen = set(all_chosen if diagnostic else required + [c for c in all_chosen if not set(dependencies(c, caps)) & revoked])
    matches = {c: observation_matches(c, observations.get(c), caps[c], profile, action, current, now) for c in all_chosen}
    eligible_modules = [m["path"] for m in mods.values()
                        if action in m["triggers"] and set(m["requires"]) <= chosen]
    bundle = verify_bundle(root) if (root / "bundle.json").is_file() else None
    return {"target": target, "package_status": caps[target]["status"], "recipe": caps[target]["recipe"],
            "required_order": required, "optional": caps[target]["optional"], "navigation_capabilities": sorted(chosen),
            "local_bundle": {"revision": bundle["bundle_revision"], "selected": bundle["selected"],
                             "unbundled_required": [c for c in required if c not in bundle["selected"]]} if bundle else None,
            "verified_with_recorded_receipt": [c for c in required if observations.get(c, {}).get("state") == "verified"],
            "matched_receipts": [c for c in required if matches[c][0]],
            "unverified_or_missing": [c for c in required if not matches[c][0]],
            "observation_checks": {c: reason for c, (_, reason) in matches.items()},
            "read_for_action": list(dict.fromkeys(eligible_modules)),
            "operation_qualification": "recorded_scope_matches" if all(matches[c][0] for c in required) else "unverified_or_mismatched",
            "authority": "Documentation and recorded observations are not permissions or current access. Check actual action, target, scope and applicable safeguards.",
            "mutation": "none"}


ENTRY_ROUTE = {"manual": "workspace.core", "files": "storage.files", "git": "registry.repo",
               "github": "repo.github", "sheets": "registry.sheets", "worker": "registry.worker.adopt"}


def entry(goal, host, profile=None, records=None, task_id=None, actor=None, target=None,
          action="session_start", current=None, root=ROOT, now=None, index_path=None):
    """One read-only starting point; prefer the declared authority, not an upgrade."""
    if not all(isinstance(v, str) and v.strip() for v in (goal, host)):
        raise ValueError("Owner goal and actual host label required")
    caps, mods = catalog(root)
    if action not in ACTIONS:
        raise ValueError("Unknown action")
    has_profile = profile is not None
    profile = validate_profile(profile if has_profile else read_json(root / "templates/profile.json"), caps)
    store = profile["authoritative_store"] if has_profile else None
    if has_profile and records is not None and records.get("workspace") != profile.get("workspace"):
        raise ValueError("Record workspace differs from declared profile")
    if actor is not None and (not isinstance(actor, str) or not actor.strip()):
        raise ValueError("Exact session label required")
    if task_id is not None and (records is None or actor is None):
        raise ValueError("Selected task needs supplied records and actor label")
    route = target if target is not None else ENTRY_ROUTE.get(store, "workspace.core")
    if route not in caps:
        raise ValueError("Unknown selected capability")
    # The chosen action needs the route and its actual dependencies, not every installed option.
    # Keep observations/destinations, but do not load unrelated selected module chains.
    narrowed = {**profile, "selected": dependencies(route, caps)}
    current = {} if current is None else current
    if not isinstance(current, dict) or set(current) - set(caps):
        raise ValueError("Invalid current operation context")
    host_current = {k: v for k, v in current.items() if isinstance(v, dict) and v.get("host") == host}
    route_plan = plan(route, action, narrowed, root=root, current=host_current, now=now)
    record_report = verify_records(records) if records is not None else None
    task = session_plan(records, task_id, actor, action, index_path) if task_id is not None else None
    if task is not None:
        # session_plan verifies the entire installed index/bundle, then entry narrows
        # its navigation too. An unrelated installed pack is not a required read.
        chosen = set(route_plan["navigation_capabilities"])
        eligible = {m["id"]: m["version"] for m in mods.values()
                    if action in m["triggers"] and set(m["requires"]) <= chosen}
        installed = [m for m in task["installed_modules"] if m["id"] in eligible]
        task["installed_module_version_mismatches"] = [m for m in installed if m["version"] != eligible[m["id"]]]
        task["installed_modules"] = [m for m in installed if m["version"] == eligible[m["id"]]]
    authority = "declared_needs_reopen" if has_profile else ("unselected_existing_record" if records is not None else "unselected_new_workspace")
    candidate_only = target is not None and target != ENTRY_ROUTE.get(store, "workspace.core")
    if candidate_only:
        next_step = "Evaluate the requested route and true prerequisites; keep existing authority until verified owner-authorized adoption."
    elif authority == "unselected_new_workspace":
        next_step = "Begin one meaningful task in ordinary chat. Record outcome, done-when, scope and next action; select one private master record before claiming persistence."
    elif records is None:
        next_step = "Reopen the existing authoritative record, or confirm this is a new workspace before creating anything."
    elif not has_profile:
        next_step = "Identify and verify the authoritative source of the supplied snapshot before writing or resuming any claim."
    elif task is not None:
        next_step = "Use task admission, relevant records and route checks; reopen actual authority before claiming, resuming or writing."
    else:
        next_step = "Review supplied readiness and select the task that serves the owner goal; verify current authority and scope."
    return {"goal": goal, "host": host, "action": action, "declared_store": store,
            "authority_state": authority, "route": route, "candidate_only": candidate_only,
            "route_plan": route_plan, "record_report": record_report, "task": task,
            "other_selected_capabilities": [c for c in profile["selected"] if c not in route_plan["required_order"]],
            "next_step": next_step,
            "manual_fallback": "Prepare a private proposed update/handoff from verified records. If unable to reopen or save the existing authority, label it unsaved; do not silently make another store authoritative."
                if has_profile or records is not None else "Use the standalone kernel and one private record; no account, connector, Python or upgrade is required.",
            "authority": "Read-only route selection, not task assignment, claim, permission, install, publication or cutover.",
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


MIGRATION_BACKENDS = {"manual", "files", "git", "sheets", "worker"}
MIGRATION_COLLECTIONS = ("tasks", "handoffs", "decisions", "context")


def migration_json(path):
    # Duplicate keys or nonfinite numbers must not disappear during comparison.
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON field in migration data")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("Nonfinite number in migration data")
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=reject)


def migration_digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def migration_label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Exact nonempty store reference/revision required")
    return value


def migration_plan(source, archive, source_backend, source_ref, source_revision, target_backend, target_ref):
    """Prepare a private, offline candidate; neither freeze nor change any authority."""
    if source_backend not in MIGRATION_BACKENDS or target_backend not in MIGRATION_BACKENDS:
        raise ValueError("Unknown migration backend")
    for value in (source_ref, source_revision, target_ref):
        migration_label(value)
    if source_ref == target_ref:
        raise ValueError("Source and isolated target must be different destinations")
    if not isinstance(archive, bytes) or not archive:
        raise ValueError("Source history/backup artifact required")
    report = verify_records(source)
    if any(t["status"] == "in_progress" for t in source["tasks"]):
        raise ValueError("Resolve active claims at the source; migration may not clear them")
    if not isinstance(source.get("workspace"), str) or not source["workspace"].strip():
        raise ValueError("Workspace identity required")
    if ("registry_format" in source and source["registry_format"] != "git-events-0.1") or (
            source_backend == "git" and source.get("registry_format") != "git-events-0.1"):
        raise ValueError("Unknown or missing backend authority marker")
    target = copy.deepcopy(source)
    changes = []
    if target_backend == "git" and "registry_format" not in target:
        target["registry_format"] = "git-events-0.1"
        changes.append({"field": "registry_format", "action": "add_git_envelope"})
    elif target_backend != "git" and "registry_format" in target:
        del target["registry_format"]
        changes.append({"field": "registry_format", "action": "remove_git_envelope"})
    if target_backend in {"git", "worker"}:
        for t in target["tasks"]:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", t["id"]) or not all(
                    isinstance(t[k], str) and t[k].strip() for k in ("outcome", "done_when")):
                raise ValueError("Task does not fit transactional adapter")
            for key, default in (("owner", ""), ("claim_id", ""), ("revision", 0)):
                if key not in t:
                    t[key] = default
                    changes.append({"task": t["id"], "field": key, "action": "add_missing_default"})
            if type(t["revision"]) is not int or not 0 <= t["revision"] <= 2**53 - 1:
                raise ValueError("Invalid transactional revision")
    if verify_records(target) != report:
        raise ValueError("Migration changed readiness or record counts")
    return {"schema_version": "0.1",
            "source": {"backend": source_backend, "ref": source_ref, "revision": source_revision,
                       "records_sha256": migration_digest(source), "archive_sha256": sha256(archive)},
            "target": {"backend": target_backend, "ref": target_ref, "records_sha256": migration_digest(target)},
            "target_records": target, "normalizations": changes, "records": report["records"], "ready": report["ready"],
            "authority": "Offline candidate only. No import, freeze, restore proof or cutover authorization."}


def migration_verify(plan, current_source, restored_source, archive, target_snapshot, *,
                     source_ref, source_revision, target_ref, target_import_revision, target_revision):
    """Compare separately reread source, restored archive state, and isolated target."""
    for value in (target_import_revision, target_revision):
        migration_label(value)
    if target_import_revision != target_revision:
        raise ValueError("Target revision advanced; do not return to a stale source")
    rebuilt = migration_plan(current_source, archive, plan["source"]["backend"], source_ref, source_revision,
                             plan["target"]["backend"], target_ref)
    if migration_digest(rebuilt) != migration_digest(plan):
        raise ValueError("Source revision, archive, destination or plan changed")
    if migration_digest(restored_source) != plan["source"]["records_sha256"]:
        raise ValueError("Restored source does not match frozen source")
    if migration_digest(target_snapshot) != plan["target"]["records_sha256"]:
        raise ValueError("Target readback differs; preserve both stores and reconcile")
    verify_records(restored_source)
    verify_records(target_snapshot)
    return {"verified": True, "plan_sha256": migration_digest(plan), "source": plan["source"],
            "target": {**plan["target"], "revision": target_revision}, "records": plan["records"], "ready": plan["ready"],
            "authority": "Supplied snapshots and archive bytes match. Actual restore provenance, exclusive writer, "
                         "identity, access, deployment, owner cutover and rollback authorization must be verified separately.",
            "mutation": "none"}

# Only generic source paths are eligible. Private workspace records are never copied.
BUNDLE_BASE = ("README.md", "START-HERE.md", "STATUS.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md", "LICENSE",
               "assets/architecture.png", "tools/README.md", "tools/workspace.py", "worker/README.md",
               "catalog/capabilities.json", "catalog/index.md", "docs/approach.md", "docs/architecture.md", "docs/records.md",
               "examples/event.json", "examples/first-handoff.md", "examples/operation.json", "templates/profile.json",
               "templates/workspace-start.md", "templates/workspace-agent.md", "templates/repo-start.md", "templates/repo-agent.md",
               "templates/sheets-manual.md")
BUNDLE_CODE = {
    "registry.repo": ("tools/registry.py",),
    "registry.sheets": ("tools/sheets_registry.py",),
    "collaboration.local-inbox": ("tools/inbox.py",),
    "registry.worker.install": ("worker/.gitignore", "worker/migrations/0001_registry.sql", "worker/records.mjs", "worker/sql.mjs",
                                "worker/test.mjs", "worker/verify-history.mjs", "worker/worker.mjs", "worker/wrangler.example.jsonc",
                                "tests/test_worker_sql.py"),
}


def selection_closure(selected, caps):
    return list(dict.fromkeys(needed for cid in selected for needed in dependencies(cid, caps)))


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def pin_set(entries):
    return "sha256:" + sha256(json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def bundle_revision(manifest):
    return pin_set({key: manifest[key] for key in ("catalog_version", "selected", "source_revision", "files")})


def bundle_source_paths(caps, mods, chosen):
    paths = set(BUNDLE_BASE)
    paths.update(c["recipe"] for c in caps.values())
    paths.update(m["path"] for m in mods.values())
    for cid in chosen:
        paths.update(BUNDLE_CODE.get(cid, ()))
    return paths


def install_bundle(root=ROOT, selected=("workspace.core",)):
    """Copy a version-pinned offline reference library and only selected executable packages."""
    caps, mods = catalog(root)
    chosen = selection_closure(selected, caps)
    paths = bundle_source_paths(caps, mods, chosen)
    contents = {path: safe_path(root, path).read_bytes() for path in sorted(paths)}
    # All docs resolve locally, but availability of docs is not installation or qualification.
    entries = [{**m, "sha256": sha256(contents[m["path"]])} for m in mods.values() if set(m["requires"]) <= set(chosen)]
    version = read_json(root / "catalog/capabilities.json").get("catalog_version", "0.1")
    source_pins = {path: sha256(content) for path, content in contents.items()}
    contents["modules.json"] = (json.dumps({"schema_version": "0.2", "catalog_version": version,
        "kernel_sha256": sha256(contents["START-HERE.md"]), "modules": entries}, indent=2) + "\n").encode()
    # Preserve existing invocation paths without duplicating source implementations.
    for name in ("workspace.py", "registry.py"):
        if "tools/" + name in contents:
            contents[name] = ("# Generated compatibility entry; canonical source is tools/\n"
                "from pathlib import Path\nimport runpy, sys\n"
                "tools = Path(__file__).resolve().parent / 'tools'\nsys.path.insert(0, str(tools))\n"
                f"runpy.run_path(str(tools / {name!r}), run_name='__main__')\n").encode()
    pins = {path: sha256(content) for path, content in contents.items()}
    manifest = {"schema_version": "0.1", "catalog_version": version, "selected": chosen,
                "source": "public starter source snapshot", "source_revision": pin_set(source_pins),
                "source_files": source_pins, "files": pins,
                "qualification": "Local content pins only; no connector, deployment, authority or live operation verified."}
    manifest["bundle_revision"] = bundle_revision(manifest)
    contents["bundle.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    return {".start-here/" + k: v for k, v in contents.items()}


def verify_bundle(path, expected_revision=None):
    root = Path(path).resolve()
    manifest = read_json(root / "bundle.json")
    if manifest.get("schema_version") != "0.1":
        raise ValueError("Unsupported bundle manifest")
    pins = manifest["files"]
    sources = manifest["source_files"]
    if not pins or not sources or any(pins.get(p) != h for p, h in sources.items()):
        raise ValueError("Bundle source pins inconsistent")
    if bundle_revision(manifest) != manifest["bundle_revision"] or pin_set(sources) != manifest["source_revision"]:
        raise ValueError("Bundle manifest drift")
    if expected_revision and manifest["bundle_revision"] != expected_revision:
        raise ValueError("Bundle does not match expected revision")
    for relative, digest in pins.items():
        if sha256(safe_path(root, relative).read_bytes()) != digest:
            raise ValueError("Bundle file drift: " + relative)
    caps, mods = catalog(root)
    chosen = manifest["selected"]
    if selection_closure(chosen, caps) != chosen:
        raise ValueError("Bundle selection is not dependency closed")
    version = read_json(root / "catalog/capabilities.json").get("catalog_version", "0.1")
    if manifest["catalog_version"] != version:
        raise ValueError("Bundle catalog version mismatch")
    expected_sources = bundle_source_paths(caps, mods, chosen)
    aliases = {name for name in ("workspace.py", "registry.py") if "tools/" + name in expected_sources}
    if set(sources) != expected_sources or set(pins) != expected_sources | aliases | {"modules.json"}:
        raise ValueError("Bundle source or selected payload set mismatch")
    expected_index = {"schema_version": "0.2", "catalog_version": version, "kernel_sha256": sources["START-HERE.md"],
                      "modules": [{**m, "sha256": sources[m["path"]]} for m in mods.values() if set(m["requires"]) <= set(chosen)]}
    if read_json(root / "modules.json") != expected_index:
        raise ValueError("Bundle module selection or metadata mismatch")
    return {"bundle_revision": manifest["bundle_revision"], "source_revision": manifest["source_revision"],
            "selected": manifest["selected"], "files": len(pins), "verified": True,
            "authority": "Content consistency, not source authenticity or operation qualification."}


def installed_context(index_path, action):
    """Read-only selection; refuse missing, escaped or changed installed source."""
    index_path = Path(index_path).resolve()
    index = read_json(index_path)
    root = index_path.parent
    # New bundles must verify their full index and pins before selecting authoritative guidance.
    # Legacy index-only folders remain readable; they lack an independently checkable full bundle.
    if index.get("schema_version") == "0.2" or (root / "bundle.json").exists():
        verify_bundle(root)
    elif index.get("schema_version") != "0.1":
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

def generate(dest, name, apply=False, root=ROOT, route="files", selected=()):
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
            ".gitignore": "__pycache__/\n*.pyc\n*.sqlite\n*.sqlite-*\n*.db\n*.db-*\n.env\n.env.*\nstaged/\n",
        }
    elif route != "files":
        raise ValueError("Unknown workspace route")
    caps, _ = catalog(root)
    profile["selected"] = selection_closure(profile["selected"] + list(selected), caps)
    contents["profile.json"] = json.dumps(profile, indent=2) + "\n"
    contents = {k: v.encode("utf-8") for k, v in contents.items()}
    contents.update(install_bundle(root, profile["selected"]))
    manifest = json.loads(contents[".start-here/bundle.json"])
    result = {"destination": str(dest), "files": list(contents), "applied": False, "verified": False,
              "bundle_revision": manifest["bundle_revision"], "selected": profile["selected"]}
    if apply:
        dest.mkdir(mode=0o700, exist_ok=False)
        for file, content in contents.items():
            (dest / file).parent.mkdir(parents=True, exist_ok=True)
            with (dest / file).open("xb") as out:
                out.write(content)
        result["applied"] = True
        result["verified"] = all((dest / k).read_bytes() == v for k, v in contents.items())
        if not result["verified"]:
            raise ValueError("Readback mismatch; preserve partial state")
        verify_records(read_json(dest / ("registry/base.json" if route == "repo" else "records.json")))
        verify_bundle(dest / ".start-here", manifest["bundle_revision"])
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
    p = subs.add_parser("plan"); p.add_argument("target"); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--profile", type=Path); p.add_argument("--operation-context", type=Path)
    p = subs.add_parser("generate"); p.add_argument("--destination", type=Path, required=True); p.add_argument("--name", required=True); p.add_argument("--apply", action="store_true"); p.add_argument("--route", choices=["files", "repo"], default="files"); p.add_argument("--select", action="append", default=[])
    p = subs.add_parser("verify-bundle"); p.add_argument("path", type=Path); p.add_argument("--expected-revision")
    p = subs.add_parser("verify"); p.add_argument("records", type=Path)
    p = subs.add_parser("session"); p.add_argument("records", type=Path); p.add_argument("task"); p.add_argument("--actor", required=True); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--index", type=Path)
    p = subs.add_parser("entry")
    p.add_argument("--goal", required=True); p.add_argument("--host", required=True)
    p.add_argument("--profile", type=Path); p.add_argument("--records", type=Path); p.add_argument("--task"); p.add_argument("--actor")
    p.add_argument("--target"); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start")
    p.add_argument("--operation-context", type=Path); p.add_argument("--index", type=Path)
    p = subs.add_parser("migration-plan")
    p.add_argument("source", type=Path); p.add_argument("archive", type=Path)
    p.add_argument("--source-backend", choices=sorted(MIGRATION_BACKENDS), required=True)
    p.add_argument("--target-backend", choices=sorted(MIGRATION_BACKENDS), required=True)
    for label in ("source-ref", "source-revision", "target-ref"):
        p.add_argument("--"+label, required=True)
    p = subs.add_parser("migration-verify")
    for label in ("plan", "source", "restored_source", "archive", "target"):
        p.add_argument(label, type=Path)
    for label in ("source-ref", "source-revision", "target-ref", "target-import-revision", "target-revision"):
        p.add_argument("--"+label, required=True)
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
        elif args.command == "plan": result = plan(args.target, args.action, read_json(args.profile) if args.profile else None, current=read_json(args.operation_context) if args.operation_context else None)
        elif args.command == "verify": result = verify_records(read_json(args.records))
        elif args.command == "session": result = session_plan(read_json(args.records), args.task, args.actor,args.action,args.index)
        elif args.command == "entry":
            result = entry(args.goal, args.host, read_json(args.profile) if args.profile else None,
                           read_json(args.records) if args.records else None, args.task, args.actor, args.target,
                           args.action, read_json(args.operation_context) if args.operation_context else None,
                           index_path=args.index)
        elif args.command == "migration-plan":
            result = migration_plan(migration_json(args.source), args.archive.read_bytes(), args.source_backend,
                                    args.source_ref, args.source_revision, args.target_backend, args.target_ref)
        elif args.command == "migration-verify":
            result = migration_verify(migration_json(args.plan), migration_json(args.source), migration_json(args.restored_source),
                                      args.archive.read_bytes(), migration_json(args.target), source_ref=args.source_ref,
                                      source_revision=args.source_revision, target_ref=args.target_ref,
                                      target_import_revision=args.target_import_revision, target_revision=args.target_revision)
        elif args.command == "verify-bundle": result = verify_bundle(args.path, args.expected_revision)
        else: result = generate(args.destination, args.name, args.apply, route=args.route, selected=args.select)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Not verified: {exc}", file=sys.stderr); return 1

if __name__ == "__main__":
    raise SystemExit(main())
