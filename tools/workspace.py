#!/usr/bin/env python3
"""Offline capability planner, catalog renderer, record validator and fresh-folder generator."""
import argparse
import copy
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
import re
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[1]
STATES = {"documented", "exposed", "eligible", "connected", "configured", "verified", "unavailable", "unknown", "revoked"}
STATUSES = {"not_started", "in_progress", "blocked", "done"}
ACTIONS = {"session_start", "capability_change", "tool_select", "checkpoint", "finish", "handoff", "decision", "connect", "install", "publish", "spend", "deploy", "migrate", "save", "claim", "research", "review", "revoke", "recover", "collaborate", "skill_handoff", "generate", "diagnose", "plugin_select", "task_design", "module_change", "model_select", "delegate"}

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def safe_path(root, relative):
    # Catalog and manifest keys are also output paths. Resolved containment alone
    # would allow noncanonical keys to escape a *different* destination on copy.
    if (not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative
            or PurePosixPath(relative).is_absolute()
            or any(part in {"", ".", ".."} for part in relative.split("/"))
            or PurePosixPath(relative).as_posix() != relative):
        raise ValueError("Noncanonical catalog or manifest path")
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Missing or unsafe catalog path: {relative}")
    return path

def catalog(root=ROOT):
    obj = read_json(root / "catalog/capabilities.json")
    if obj.get("schema_version") != "0.1":
        raise ValueError("Unsupported catalog schema")
    caps = {c["id"]: c for c in obj["capabilities"]}
    version = obj.get("catalog_version", "0.1")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid catalog version")
    modern = tuple(map(int, version.split("."))) >= (0, 10)
    defaults = obj.get("module_defaults")
    if modern:
        expected = {"source_kind", "license", "trust", "scope", "status"}
        if not isinstance(defaults, dict) or set(defaults) != expected or not all(isinstance(v, str) and v.strip() for v in defaults.values()):
            raise ValueError("Invalid module metadata defaults")
        if defaults["source_kind"] != "kit-relative" or defaults["license"] != "MIT" or defaults["status"] != "documented":
            raise ValueError("Invalid maintained kit source metadata")
    elif "module_defaults" in obj:
        raise ValueError("Typed module metadata requires catalog version 0.10 or newer")
    mods = {m["id"]: {**(defaults or {}), **m} for m in obj["modules"]}
    if len(caps) != len(obj["capabilities"]) or len(mods) != len(obj["modules"]) or set(caps) & set(mods):
        raise ValueError("Duplicate catalog ID")
    for c in caps.values():
        safe_path(root, c["recipe"])
        if set(c["requires"]) & set(c["optional"]) or set(c["requires"] + c["optional"]) - set(caps):
            raise ValueError(f"Invalid dependency: {c['id']}")
        dependencies(c["id"], caps)
    for m in mods.values():
        safe_path(root, m["path"])
        if (not all(isinstance(m.get(k), str) and m[k].strip() for k in ("id","title","kind","version"))
                or not isinstance(m["requires"], list) or not isinstance(m["triggers"], list)
                or not m["triggers"] or len(set(m["requires"])) != len(m["requires"])
                or len(set(m["triggers"])) != len(m["triggers"])
                or set(m["requires"]) - set(caps) or set(m["triggers"]) - ACTIONS):
            raise ValueError(f"Invalid module reference: {m['id']}")
        if defaults is not None:
            if (m.get("source_kind") != defaults["source_kind"] or m.get("license") != defaults["license"]
                    or m.get("trust") != defaults["trust"] or m.get("scope") != defaults["scope"]
                    or m.get("status") not in {"documented", "candidate"}
                    or not isinstance(m.get("fallback"), str) or not m["fallback"].strip()):
                raise ValueError(f"Invalid module source/scope/fallback: {m['id']}")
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


def module_selection_pin(module):
    """Explicit applicability, not whitespace, heading placement or a document summary."""
    return pin_set({key: module.get(key) for key in ("id", "kind", "path", "requires", "triggers")})


MODULE_METADATA = ("source_kind", "license", "trust", "scope", "status", "fallback")


def module_metadata_pin(module):
    return pin_set({key: module.get(key) for key in MODULE_METADATA})


def selected_module(module, root):
    return {**module, "sha256": sha256(safe_path(root, module["path"]).read_bytes()),
            "selection_pin": module_selection_pin(module), "metadata_pin": module_metadata_pin(module)}


def compare_installed_modules(current, installed, supplied):
    eligible = {m["id"]: m for m in current}
    actual = {m["id"]: m for m in installed if m["id"] in eligible}
    comparisons = {
        "installed_module_version_mismatches": [m for cid, m in actual.items() if m["version"] != eligible[cid]["version"]],
        "installed_module_pin_mismatches": [m for cid, m in actual.items() if m["sha256"] != eligible[cid]["sha256"]],
        "installed_module_applicability_mismatches": [m for cid, m in actual.items() if m["selection_pin"] != eligible[cid]["selection_pin"]],
        "installed_module_metadata_mismatches": [{"installed": m, "current": eligible[cid]}
            for cid, m in actual.items() if m["metadata_pin"] != eligible[cid]["metadata_pin"]],
        "installed_modules_missing_for_action": [m for cid, m in eligible.items() if cid not in actual] if supplied else []}
    mismatch = {m["id"] for key in ("installed_module_version_mismatches","installed_module_pin_mismatches","installed_module_applicability_mismatches") for m in comparisons[key]}
    # Same bytes/applicability remain readable; current source classification governs use,
    # even where the old index lacks descriptive metadata. Do not invent another gate.
    comparisons["installed_modules"] = [{**m, "current_source_status": eligible[cid].get("status","legacy_unknown")}
                                        for cid, m in actual.items() if cid not in mismatch]
    comparisons["installed_navigation"] = ("not supplied" if not supplied
        else "reconcile missing/mismatched current source; use verified applicable source or manual fallback"
        if mismatch or comparisons["installed_modules_missing_for_action"]
        else "source bytes/applicability match; reconcile descriptive metadata using current source"
        if comparisons["installed_module_metadata_mismatches"] else "matches current action selection")
    return comparisons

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
    eligible_modules = [selected_module(m, root) for m in mods.values()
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
            "read_for_action": list(dict.fromkeys(m["path"] for m in eligible_modules)),
            "selected_module_records": eligible_modules,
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
    task = session_plan(records, task_id, actor, action) if task_id is not None else None
    # Verify supplied index regardless of task selection; route-only entry must not silently
    # ignore a stale or altered installed bundle.
    installed = installed_context(index_path, action) if index_path is not None else []
    comparison = compare_installed_modules(route_plan["selected_module_records"], installed, index_path is not None)
    if task is not None:
        task.update(comparison)
    authority = "declared_needs_reopen" if has_profile else ("unselected_existing_record" if records is not None else "unselected_new_workspace")
    candidate_only = target is not None and target != ENTRY_ROUTE.get(store, "workspace.core")
    if candidate_only and route == "collaboration.inbox":
        bundle = route_plan["local_bundle"]
        missing = bundle is not None and bool(bundle["unbundled_required"])
        next_step = (
            "Read docs/inbox-http.md; the current bundle omits a required capability. "
            "Use verified applicable source or the manual handoff; do not treat documentation as installed runtime."
            if missing else
            "Read docs/inbox-http.md and the applicable module comparison. With existing scoped authorization "
            "and an available transport, reopen actual identity and task scope with GET /v1/capabilities "
            "and GET /v1/inbox; use manual handoff if unavailable."
        )
        next_step += " Neither source selection nor a recorded receipt grants current access or changes task authority."
    elif candidate_only:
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
            # Route navigation is relevant even with a selected task. Keep the nested task
            # comparison for existing consumers; expose the same verified comparison here.
            "installed_route": comparison,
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

CONCERN_FIELDS = {"id", "concern", "prior", "task", "actor", "time", "transition",
                  "issue", "evidence", "responsible", "next"}
CONCERN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
CONCERN_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")


def concern_lifecycle(records, task_ids, occupied):
    """Optional append-only evidence, not an approval, task state or scheduler."""
    if not isinstance(records, list):
        raise ValueError("Concern events must be an array")
    current, ids = {}, set(occupied)
    for e in records:
        if (not isinstance(e, dict) or set(e) != CONCERN_FIELDS or
                not all(isinstance(e[k], str) and e[k].strip() for k in CONCERN_FIELDS - {"prior"}) or
                not isinstance(e["prior"], str) or
                not CONCERN_ID.fullmatch(e["id"]) or not CONCERN_ID.fullmatch(e["concern"]) or
                e["id"] in ids or e["task"] not in task_ids or not CONCERN_TIME.fullmatch(e["time"])):
            raise ValueError("Invalid concern event or duplicate ID")
        # Do not infer chronology from the clock; the append chain is the order.
        try:
            offset = e["time"][-5:] if not e["time"].endswith("Z") else "00:00"
            if (int(offset[:2]) > 23 or int(offset[-2:]) > 59 or
                    datetime.fromisoformat(e["time"].replace("Z", "+00:00")).tzinfo is None):
                raise ValueError("Missing time offset")
        except ValueError:
            raise ValueError("Invalid concern event time") from None
        prior = current.get(e["concern"])
        if e["transition"] == "opened":
            if prior is not None or e["concern"] != e["id"] or e["prior"] != "":
                raise ValueError("Concern opening must establish a new stable ID")
            status = "open"
        else:
            if prior is None or e["prior"] != prior["last_event"] or e["task"] != prior["task"]:
                raise ValueError("Concern transition has stale, missing or different-task predecessor")
            allowed = {"open": {"updated", "resolved"}, "resolved": {"reopened"}}[prior["status"]]
            if e["transition"] not in allowed:
                raise ValueError("Invalid concern transition")
            status = "resolved" if e["transition"] == "resolved" else "open"
        ids.add(e["id"])
        current[e["concern"]] = {"concern": e["concern"], "task": e["task"], "last_event": e["id"],
                                 "status": status, "issue": e["issue"], "evidence": e["evidence"],
                                 "actor": e["actor"], "time": e["time"], "responsible": e["responsible"], "next": e["next"]}
    return list(current.values())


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
    concerns = concern_lifecycle(data["concern_events_v1"], tasks, all_ids) if "concern_events_v1" in data else None
    ready = [i for i, t in tasks.items() if t["status"] == "not_started" and not t.get("blocker") and not t.get("owner") and not t.get("claim_id")
             and all(tasks[d]["status"] == "done" for d in t["depends_on"])]
    result = {"records": {k: len(data[k]) for k in ("tasks", "handoffs", "decisions", "context")}, "ready": ready}
    if concerns is not None:
        result["concerns"] = concerns
    return result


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


def bundle_source_paths(caps, mods, chosen, root=ROOT):
    paths = set(BUNDLE_BASE)
    # Keep prior bundle layouts verifiable; the generated maintainer roadmap is new at 0.12.
    version = read_json(root / "catalog/capabilities.json").get("catalog_version","0.1")
    if tuple(map(int, version.split("."))) >= (0, 12):
        paths.update(("ROADMAP.md","catalog/roadmap.json"))
    if tuple(map(int, version.split("."))) >= (0, 13):
        paths.add("examples/research-evidence.json")
    if tuple(map(int, version.split("."))) >= (0, 14):
        paths.update(("catalog/sources.json", "docs/release-sources.md"))
    if tuple(map(int, version.split("."))) >= (0, 15):
        paths.add("examples/concern-progress.json")
    # New transport is an optional payload; retain exact pre-0.16 bundle layouts.
    if tuple(map(int, version.split("."))) >= (0, 16) and "collaboration.inbox" in chosen:
        paths.update(("tools/inbox.py", "tools/inbox_http.py", "tests/test_inbox_http.py"))
    if tuple(map(int, version.split("."))) >= (0, 18) and "registry.worker.install" in chosen:
        paths.update(("worker/package.py", "worker/package-guide.md",
                      "worker/start-here-worker-0.2.1.zip", "worker/package/.gitignore",
                      "worker/package/README.md", "worker/package/LICENSE",
                      "worker/package/manifest.json", "worker/package/worker.mjs",
                      "worker/package/wrangler.example.jsonc",
                      "worker/package/migrations/0001_registry.sql"))
    paths.update(c["recipe"] for c in caps.values())
    paths.update(m["path"] for m in mods.values())
    for cid in chosen:
        paths.update(BUNDLE_CODE.get(cid, ()))
    return paths


def install_bundle(root=ROOT, selected=("workspace.core",)):
    """Copy a version-pinned offline reference library and only selected executable packages."""
    caps, mods = catalog(root)
    chosen = selection_closure(selected, caps)
    paths = bundle_source_paths(caps, mods, chosen, root)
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
    expected_sources = bundle_source_paths(caps, mods, chosen, root)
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


def managed_bundle(path, expected=None):
    """Strict mutation boundary, in addition to the normal read-only manifest checks."""
    path = Path(path)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("Managed bundle missing or symlinked")
    for item in path.rglob("*"):
        if item.is_symlink() or not (item.is_file() or item.is_dir()):
            raise ValueError("Symlink or special file in managed bundle: " + str(item.relative_to(path)))
    result = verify_bundle(path, expected)
    declared = set(read_json(path / "bundle.json")["files"]) | {"bundle.json"}
    for item in path.rglob("*"):
        rel = item.relative_to(path)
        if item.is_symlink():
            raise ValueError("Symlink in managed bundle: " + str(rel))
        # Python's disposable bytecode cache is retained with the previous bundle.
        if "__pycache__" in rel.parts and (item.is_dir() or item.suffix == ".pyc"):
            continue
        if item.is_file() and rel.as_posix() in declared:
            continue
        if item.is_dir() and any(p.startswith(rel.as_posix() + "/") for p in declared):
            continue
        raise ValueError("Unmanaged bundle content; preserve and reconcile: " + str(rel))
    return result


def bundle_doctor(destination, expected_revision=None, action="session_start", current=None, now=None):
    """Read-only installed/selected/observed comparison. Never edits or grants a capability."""
    dest = Path(destination)
    root = dest / ".start-here"
    installed = managed_bundle(root, expected_revision)
    caps, mods = catalog(root)
    original = read_json(dest / "profile.json")
    profile = copy.deepcopy(original)
    if not isinstance(profile.get("selected"), list) or not isinstance(profile.get("observations"), dict):
        raise ValueError("Invalid diagnostic profile")
    unknown = sorted((set(profile["selected"]) | set(profile["observations"])) - set(caps))
    profile["selected"] = [cid for cid in profile["selected"] if cid in caps]
    profile["observations"] = {cid: obs for cid, obs in profile["observations"].items() if cid in caps}
    validate_profile(profile, caps)
    current = {} if current is None else current
    if not isinstance(current, dict) or set(current) - set(caps):
        raise ValueError("Invalid current operation context")
    now = now or datetime.now(timezone.utc)
    if now.utcoffset() is None or action not in ACTIONS:
        raise ValueError("Invalid diagnostic time/action")
    chosen = set(selection_closure(profile["selected"], caps))
    present = set(installed["selected"])
    observations = profile.get("observations", {})
    states = []
    for cid in sorted(chosen | present | set(observations)):
        obs = observations.get(cid, {})
        matches, reason = observation_matches(cid, obs, caps[cid], profile, action, current, now)
        # An installed library does not confer a usable route; dependencies and revoked observations matter.
        unavailable_deps = [d for d in dependencies(cid, caps)
                            if observations.get(d, {}).get("state") in {"revoked", "unavailable"}]
        states.append({"id": cid, "version": caps[cid].get("version", "0.1"),
                       "selected": cid in chosen, "bundled": cid in present,
                       "observation": obs.get("state", "missing"),
                       "receipt_matches_action": matches, "reason": reason,
                       "revoked_or_unavailable_dependencies": unavailable_deps})
    return {"bundle": installed, "expected_pin_supplied": bool(expected_revision),
            "declared_store": profile["authoritative_store"], "action": action,
            "selected_not_bundled": sorted(chosen - present), "bundled_not_selected": sorted(present - chosen),
            "unknown_to_installed_catalog": unknown, "capabilities": states, "mutation": "none",
            "authority": "Missing, revoked and stale observations remain unqualified. Bundle integrity and matching receipts do not prove actual access or permission."}


def update_pins(old, new):
    for pin in (old, new):
        if not isinstance(pin, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", pin):
            raise ValueError("Exact SHA-256 bundle pin required")
    if old == new:
        raise ValueError("Bundle already at requested revision")
    return {"schema_version": "0.1", "from_revision": old, "to_revision": new,
            "operation": sha256((old + "\n" + new).encode())}


def update_locations(destination, old, new):
    dest = Path(destination).absolute()
    if dest.is_symlink() or not dest.is_dir():
        raise ValueError("Expected existing private workspace directory")
    plan = update_pins(old, new)
    parent = dest / ".start-here-updates"
    op = parent / plan["operation"]
    for path in (parent, op, op / "plan.json", op / "scratch", op / "candidate", op / "prior", dest / ".start-here"):
        if path.is_symlink():
            raise ValueError("Symlink in update path: " + path.name)
    return dest, plan, op


def update_preview(destination, source, expected_revision, selected=None):
    """Compare current and independently chosen source bytes; no writes."""
    dest = Path(destination)
    active = dest / ".start-here"
    old = managed_bundle(active, expected_revision)
    # Explicit selection changes installed payload, not the owner's private selections or store.
    selected = old["selected"] if selected is None else selected
    payload = install_bundle(Path(source), selected)
    new = json.loads(payload[".start-here/bundle.json"])
    a, b = read_json(active / "bundle.json")["files"], new["files"]
    out = update_pins(old["bundle_revision"], new["bundle_revision"])
    out.update({"selected": new["selected"], "added": sorted(set(b) - set(a)),
                "removed_from_active": sorted(set(a) - set(b)),
                "changed": sorted(k for k in set(a) & set(b) if a[k] != b[k]),
                "mutation": "none"})
    return out


def _write_stage(path, content, scratch):
    # An interrupted write affects only our private scratch file; verified existing staged
    # bytes are reused. Single writer only, with the workspace stopped during activation.
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.read_bytes() != content)):
        raise ValueError("Conflicting stage file: " + path.name)
    if path.exists():
        return
    if scratch.is_symlink() or (scratch.exists() and (not scratch.is_file() or scratch.stat().st_nlink != 1)):
        raise ValueError("Unsafe update scratch")
    path.parent.mkdir(parents=True, exist_ok=True)
    with scratch.open("wb") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(scratch, path)
    if path.read_bytes() != content:
        raise ValueError("Stage readback mismatch")


def _update_state(destination, old, new, *, allow_partial=False):
    dest, plan, op = update_locations(destination, old, new)
    active, prior, candidate = dest / ".start-here", op / "prior", op / "candidate"
    if not op.exists():
        return dest, plan, op, "not_staged"
    if not op.is_dir():
        raise ValueError("Invalid update operation folder")
    if (op / "plan.json").exists():
        if read_json(op / "plan.json") != plan:
            raise ValueError("Update plan mismatch")
    elif any(op.iterdir()):
        raise ValueError("Missing update plan; preserve existing operation files")
    else:
        return dest, plan, op, "preparing"
    if prior.exists():
        managed_bundle(prior, old)
        if active.exists():
            if candidate.exists():
                raise ValueError("Unexpected duplicate candidate")
            managed_bundle(active, new)
            return dest, plan, op, "active"
        if candidate.exists():
            managed_bundle(candidate, new)
            return dest, plan, op, "resume_activation_or_rollback"
        raise ValueError("Missing current and candidate bundle")
    managed_bundle(active, old)
    if not candidate.exists():
        return dest, plan, op, "preparing"
    try:
        managed_bundle(candidate, new)
    except (ValueError, OSError, KeyError, TypeError):
        if allow_partial:
            return dest, plan, op, "preparing"
        raise
    return dest, plan, op, "staged_or_rolled_back"


def stage_update(destination, source, old, new, selected=None):
    dest, plan, op, state = _update_state(destination, old, new, allow_partial=True)
    if state in {"active", "resume_activation_or_rollback", "staged_or_rolled_back"}:
        return {**plan, "state": state, "mutation": "none"}
    active = dest / ".start-here"
    prior = managed_bundle(active, old)
    selected = prior["selected"] if selected is None else selected
    payload = install_bundle(Path(source), selected)
    if json.loads(payload[".start-here/bundle.json"])["bundle_revision"] != new:
        raise ValueError("Candidate does not match separately selected target pin")
    op.mkdir(parents=True, mode=0o700, exist_ok=True)
    _write_stage(op / "plan.json", (json.dumps(plan, sort_keys=True, indent=2) + "\n").encode(), op / "scratch")
    candidate = op / "candidate"
    for name, bytes_ in payload.items():
        path = candidate / name.removeprefix(".start-here/")
        if any(p.is_symlink() for p in [path, *path.parents] if p == candidate or candidate in p.parents):
            raise ValueError("Symlink in candidate path")
        _write_stage(path, bytes_, op / "scratch")
    managed_bundle(candidate, new)
    managed_bundle(active, old)
    return {**plan, "state": "staged_or_rolled_back", "mutation": "private staged bundle only"}


def switch_update(destination, old, new, *, rollback=False):
    dest, plan, op, state = _update_state(destination, old, new)
    active, prior, candidate = dest / ".start-here", op / "prior", op / "candidate"
    if state in {"not_staged", "preparing"}:
        raise ValueError("No fully staged verified update")
    if rollback:
        if state == "staged_or_rolled_back":
            return {**plan, "state": state, "mutation": "none"}
        if state == "active":
            active.rename(candidate)
        # On an interruption between directory renames, either explicit command can resume.
        managed_bundle(prior, old)
        managed_bundle(candidate, new)
        prior.rename(active)
        managed_bundle(active, old)
        return {**plan, "state": "staged_or_rolled_back", "mutation": "previous bundle restored; candidate retained"}
    if state == "active":
        return {**plan, "state": state, "mutation": "none"}
    if state == "staged_or_rolled_back":
        active.rename(prior)
    managed_bundle(prior, old)
    managed_bundle(candidate, new)
    candidate.rename(active)
    managed_bundle(active, new)
    return {**plan, "state": "active", "mutation": "bundle only; prior retained"}

def installed_context(index_path, action):
    """Read-only selection; refuse missing, escaped or changed installed source."""
    index_path = Path(index_path)
    if index_path.is_symlink():
        raise ValueError("Symlinked installed module index refused")
    index_path = index_path.resolve()
    index = read_json(index_path)
    root = index_path.parent
    # New bundles must verify their full index and pins before selecting authoritative guidance.
    # Legacy index-only folders remain readable; they lack an independently checkable full bundle.
    if index.get("schema_version") == "0.2" or (root / "bundle.json").exists():
        if index_path != root / "modules.json":
            raise ValueError("Full bundle requires canonical modules.json index")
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
        selected.append({"id": entry["id"], "version": entry["version"], "path": str(file),
                         "sha256": entry["sha256"], "selection_pin": module_selection_pin(entry),
                         "metadata_pin": module_metadata_pin(entry), "source_kind": entry.get("source_kind", "legacy_unknown"),
                         "status": entry.get("status", "legacy_unknown"), "fallback": entry.get("fallback"),
                         **{key: entry.get(key) for key in ("license","trust","scope")}})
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
            **({"concerns": [c for c in verified["concerns"] if c["task"] == task_id]} if "concerns" in verified else {}),
            "dependency_receipts": [{"id": d,"status": tasks[d]["status"],"receipt": tasks[d].get("receipt")} for d in task["depends_on"]],
            "dependency_handoffs": [h for h in data["handoffs"] if h["task"] in task["depends_on"]],
            "decision_review": decisions, "decision_scope_lookup": decision_lookup, "context_for_action": relevant_context,
            "context_manual_lookup": manual_context, "context_inactive": inactive_context, "context_conflicts": context_conflicts,
            "installed_modules": installed_context(index_path, action) if index_path else [],
            "authority": "Snapshot inspection only. Reopen actual authority, verify identity/claim and interpret exact owner decisions; no permission or completion inferred.",
            "mutation": "none"}

GAP_STATES = {"open", "partial", "verified-bounded"}


def roadmap(root=ROOT, capability=None):
    """Read one canonical maintainer roadmap; never confuse it with consumer task authority."""
    caps, _ = catalog(root)
    obj = read_json(root / "catalog/roadmap.json")
    if (not isinstance(obj, dict) or obj.get("schema_version") != "0.1"
        or not isinstance(obj.get("purpose"), str) or not obj["purpose"].strip()
        or not isinstance(obj.get("gaps"), list) or not obj["gaps"]):
        raise ValueError("Invalid roadmap schema")
    seen, gaps = set(), obj["gaps"]
    for g in gaps:
        if not isinstance(g, dict) or not all(isinstance(g.get(k), str) and g[k].strip()
            for k in ("id","outcome","observed","remaining","next_proof","owner_role","reopen_when")):
            raise ValueError("Incomplete roadmap entry")
        cid = g["id"]
        if not re.fullmatch(r"G[0-9]{2,}", cid) or cid in seen or g.get("state") not in GAP_STATES:
            raise ValueError("Invalid or duplicate roadmap gap")
        seen.add(cid)
        targets = g.get("capabilities")
        if (not isinstance(targets, list) or not targets or not all(isinstance(x,str) for x in targets)
            or set(targets)-set(caps) or len(set(targets)) != len(targets)):
            raise ValueError("Invalid roadmap capability: " + cid)
        evidence = g.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("Missing roadmap evidence or lead: " + cid)
        for e in evidence:
            if not isinstance(e, dict) or not isinstance(e.get("locator"), str):
                raise ValueError("Invalid roadmap source")
            if e.get("kind") == "kit-path":
                safe_path(root,e["locator"])
            elif e.get("kind") in {"public-release","public-source"}:
                u=urlsplit(e["locator"])
                if u.scheme!="https" or not u.netloc or u.username or u.password or u.query or u.fragment:
                    raise ValueError("Invalid public evidence locator")
            else:
                raise ValueError("Invalid roadmap evidence kind")
    for g in gaps:
        related=g.get("related")
        if (not isinstance(related,list) or not all(isinstance(x,str) for x in related)
            or set(related)-seen or g["id"] in related or len(related)!=len(set(related))):
            raise ValueError("Invalid related roadmap gaps: " + g["id"])
    if capability is not None and capability not in caps:
        raise ValueError("Unknown roadmap capability")
    selected = [g for g in gaps if capability is None or capability in g["capabilities"]]
    return {"schema_version": "0.1", "purpose": obj["purpose"], "capability": capability,
            "gaps": selected, "authority":"Maintainer evidence navigation, not permissions, claims, actual access or a consumer maturity gate.",
            "mutation": "none"}


def render_roadmap(root=ROOT):
    data=roadmap(root)
    lines=["# Maintainer roadmap — evidence and remaining proof", "",
           "- Canonical source: [catalog/roadmap.json](catalog/roadmap.json); this view is generated.",
           "- Read [current qualification status](STATUS.md) for evidence details. These are public kit improvement gaps, not a user's task registry or compulsory steps.",
           "- Verified-bounded = an observed scoped increment, not general adoption. Related gaps are links for context, not prerequisites.", ""]
    for g in data["gaps"]:
        evidence=" · ".join("["+e["locator"].split("/")[-1]+"]("+e["locator"]+")" for e in g["evidence"])
        lines.extend(['<a id="'+g["id"].lower()+'"></a>', "", "## "+g["id"]+" — "+g["outcome"], "",
                     "- State: **"+g["state"]+"**",
                     "- Capabilities: "+", ".join("`"+x+"`" for x in g["capabilities"]),
                     "- Observed: "+g["observed"],"- Evidence / lead: "+evidence,
                     "- Remaining: "+g["remaining"],"- Next proof: "+g["next_proof"],
                     "- Related: "+(", ".join("["+x+"](#"+x.lower()+")" for x in g["related"]) or "none"),
                     "- Owner: "+g["owner_role"],"- Reopen when: "+g["reopen_when"],""])
    return "\n".join(lines).rstrip()+"\n"


def evidence_packet(obj):
    """Validate an optional source-to-finding attachment; do not authenticate its claims."""
    def required_text(record, keys, label):
        if not isinstance(record, dict) or any(not isinstance(record.get(k), str) or not record[k].strip() for k in keys):
            raise ValueError("Incomplete " + label)

    def records(key):
        rows = obj.get(key)
        if not isinstance(rows, list) or not rows:
            raise ValueError("Missing evidence " + key)
        result = {}
        for row in rows:
            required_text(row, ("id",), key + " record")
            if row["id"] in result:
                raise ValueError("Duplicate evidence ID: " + row["id"])
            result[row["id"]] = row
        return result

    required_text(obj, ("id", "question", "scope", "limits"), "evidence packet")
    if obj.get("schema_version") != "0.1":
        raise ValueError("Unknown evidence packet version")
    sources, findings = records("sources"), records("findings")
    if set(sources) & set(findings):
        raise ValueError("Evidence IDs must be distinct")
    for s in sources.values():
        required_text(s, ("locator", "revision", "marker", "observed_at", "route", "rights_basis"), "source")
        try:
            at = datetime.fromisoformat(s["observed_at"].replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Invalid evidence observation time")
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("Evidence time needs an offset")
        if s.get("access") not in ("read", "excerpt", "unavailable"):
            raise ValueError("Invalid source access state")
        if s.get("rights") not in ("owned-or-licensed", "reference-only", "unknown"):
            raise ValueError("Invalid source rights state")
        if s.get("use") not in ("reference", "adapt", "copy", "exclude"):
            raise ValueError("Invalid source disposition")
        if s["use"] in ("adapt", "copy") and (s["rights"] != "owned-or-licensed" or s["access"] == "unavailable"):
            raise ValueError("Source reuse lacks documented rights or access")
    counts = {key: 0 for key in ("proposed", "applied", "declined", "open")}
    for f in findings.values():
        required_text(f, ("claim", "uncertainty", "next"), "finding")
        refs = f.get("sources")
        if (not isinstance(refs, list) or not refs or not all(isinstance(x, str) for x in refs)
                or set(refs) - set(sources) or len(set(refs)) != len(refs)):
            raise ValueError("Invalid finding source references")
        if f.get("kind") not in ("observed", "inferred", "disputed", "unknown"):
            raise ValueError("Invalid finding kind")
        if f["kind"] != "unknown" and all(sources[x]["access"] == "unavailable" for x in refs):
            raise ValueError("Finding lacks accessible evidence")
        review = f.get("review")
        required_text(review, ("by", "basis", "limits"), "finding review")
        if review.get("state") not in ("accepted", "declined", "open"):
            raise ValueError("Invalid review state")
        disposition = f.get("disposition")
        if disposition not in counts:
            raise ValueError("Invalid evidence disposition")
        effect = f.get("effect")
        if effect is not None:
            required_text(effect, ("target", "revision", "expected", "actual", "readback", "limits"), "consumer effect")
            if effect.get("state") not in ("observed", "failed", "skipped", "unrun"):
                raise ValueError("Invalid effect state")
        if disposition == "applied" and (review["state"] != "accepted" or f["kind"] == "unknown"
                or effect is None or effect["state"] != "observed"):
            raise ValueError("Applied finding lacks accepted review and observed effect")
        if disposition == "declined" and review["state"] != "declined":
            raise ValueError("Declined finding lacks recorded review disposition")
        counts[disposition] += 1
    return {"packet": obj["id"], "question": obj["question"], "sources": len(sources),
            "findings": len(findings), "dispositions_as_recorded": counts, "limits": obj["limits"],
            "validation": "structure and references only; source truth, rights, authority and effects are not independently verified",
            "mutation": "none"}


def render_index(root=ROOT):
    caps, mods = catalog(root)
    modern = "module_defaults" in read_json(root / "catalog/capabilities.json")
    lines = ["# Module catalog", "", "- Source: capabilities.json; regenerate this view after changes.", ""]
    if modern:
        lines += ["- Maintained MIT-licensed kit guidance; candidate status is a navigation lead, not adoption, installation or permission.",
                  "- Source identity is the path plus version and content pin in the installed index. Private owner decisions and current access remain separate.", "",
                  "| Module | Kind | Read when | Version | Source status | Fallback |",
                  "|---|---|---|---|---|---|"]
    else:
        lines += ["| Module | Kind | Read when | Version |", "|---|---|---|---|"]
    for m in mods.values():
        tail = f" {m['status']} | {m['fallback']} |" if modern else ""
        lines.append(f"| [{m['title']}](../{m['path']}) | {m['kind']} | {', '.join(m['triggers'])} | {m['version']} |" + tail)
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
            ".gitignore": "__pycache__/\n*.pyc\n*.sqlite\n*.sqlite-*\n*.db\n*.db-*\n.env\n.env.*\nstaged/\n.start-here-updates/\n.*.start-here-create/\n",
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
        # Publish only a completely verified new directory. A failed copy can be
        # resumed from its exact private operation folder, never from a partial master.
        op = dest.parent / ("." + dest.name + ".start-here-create")
        candidate, scratch = op / "workspace", op / "scratch"
        for path in (op, candidate, scratch, op / "plan.json"):
            if path.is_symlink():
                raise ValueError("Symlink in generation stage")
        operation = {"schema_version": "0.1", "destination": dest.name,
                     "files": {k: sha256(v) for k, v in contents.items()}}
        if op.exists() and not (op / "plan.json").exists() and any(op.iterdir()):
            raise ValueError("Missing generation plan; preserve existing operation files")
        op.mkdir(mode=0o700, exist_ok=True)
        _write_stage(op / "plan.json", (json.dumps(operation, sort_keys=True, indent=2) + "\n").encode(), scratch)
        candidate.mkdir(mode=0o700, exist_ok=True)
        # Reject extra or replaced data instead of publishing it in an unexpected new master.
        for item in candidate.rglob("*"):
            rel = item.relative_to(candidate).as_posix()
            if item.is_symlink() or not (item.is_file() or item.is_dir()):
                raise ValueError("Unsafe generation stage content")
            if item.is_file() and (rel not in contents or item.read_bytes() != contents[rel]):
                raise ValueError("Conflicting generation stage file: " + rel)
            if item.is_dir() and not any(k.startswith(rel + "/") for k in contents):
                raise ValueError("Unmanaged generation stage directory: " + rel)
        for file, content in contents.items():
            _write_stage(candidate / file, content, scratch)
        if not all((candidate / k).read_bytes() == v for k, v in contents.items()):
            raise ValueError("Readback mismatch; preserve private stage")
        verify_records(read_json(candidate / ("registry/base.json" if route == "repo" else "records.json")))
        managed_bundle(candidate / ".start-here", manifest["bundle_revision"])
        if dest.exists() or dest.is_symlink():
            raise ValueError("Destination appeared during staging; preserve both")
        candidate.rename(dest)
        result["applied"] = True
        result["verified"] = all((dest / k).read_bytes() == v for k, v in contents.items())
        if not result["verified"]:
            raise ValueError("Published generation readback mismatch")
        verify_bundle(dest / ".start-here", manifest["bundle_revision"])
    return result

def documentation_links(text):
    return {url.rstrip(".,;:") for url in re.findall(r"https?://[^\s<>()\[\]\"']+", text)
            if not url.startswith("https://github.com/0utside1n-dev/start-here/") and
            url != "https://github.com/0utside1n-dev/start-here"}


def source_inventory(root=ROOT, privacy=False, private_terms=None):
    """Declared source/release coverage, not a license or permission determination."""
    root = Path(root).resolve()
    obj = read_json(root / "catalog/sources.json")
    if obj.get("schema_version") != "0.1":
        raise ValueError("Unsupported source inventory schema")
    declared, families = {}, set()
    for family in obj["families"]:
        fields = ("id", "origin", "license", "rights_basis", "disposition", "qualification")
        if not all(isinstance(family.get(k), str) and family[k].strip() for k in fields):
            raise ValueError("Incomplete source family")
        if family["id"] in families or not family["paths"] or not isinstance(family["paths"], list):
            raise ValueError("Duplicate or empty source family")
        families.add(family["id"])
        for path in family["paths"]:
            # Validate canonical paths even for source files omitted from a selected bundle.
            if (not isinstance(path, str) or not path or "\\" in path or ":" in path or
                any(part in {"", ".", ".."} for part in path.split("/")) or path in declared):
                raise ValueError("Invalid or duplicate declared source path")
            declared[path] = family
    bundle = (root / "bundle.json").is_file()
    if bundle:
        managed_bundle(root)
        actual = set(read_json(root / "bundle.json")["source_files"])
    elif (root / ".git").exists():
        git = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True)
        actual = {p.decode("utf-8") for p in git.stdout.split(b"\0") if p}
    else:
        actual = {p.relative_to(root).as_posix() for p in root.rglob("*")
                  if (p.is_file() or p.is_symlink()) and "__pycache__" not in p.relative_to(root).parts
                  and p.suffix != ".pyc"}
    extra = actual - declared.keys()
    missing = set() if bundle else declared.keys() - actual
    if extra or missing:
        # Do not emit an unknown path: it may itself contain a private name.
        raise ValueError(f"Source coverage mismatch: {len(extra)} unknown, {len(missing)} missing")
    refs = {}
    for ref in obj["external_references"]:
        if (not all(isinstance(ref.get(k), str) and ref[k].strip() for k in
                    ("url", "revision", "disposition", "rights_basis", "qualification")) or
                ref["url"] in refs or not ref["url"].startswith("https://")):
            raise ValueError("Invalid or duplicate external source reference")
        refs[ref["url"]] = ref
    patterns = []
    if private_terms is not None and not privacy:
        raise ValueError("Private terms require --privacy")
    if privacy:
        ids = set()
        for item in obj["privacy_patterns"]:
            if item["id"] in ids:
                raise ValueError("Duplicate privacy pattern")
            ids.add(item["id"])
            patterns.append((item["id"], re.compile(item["regex"])))
        if private_terms is not None:
            terms_path = Path(private_terms)
            if (terms_path.is_symlink() or not terms_path.is_file() or
                    terms_path.resolve().is_relative_to(root)):
                raise ValueError("Private terms must be an existing file outside the audited tree")
            for term in terms_path.read_text(encoding="utf-8").splitlines():
                if term.strip() and not term.lstrip().startswith("#"):
                    patterns.append(("private-literal", re.compile(re.escape(term.strip()), re.IGNORECASE)))
    found_links, hits, binary, files = set(), [], [], []
    def safe_location(path):
        return "[redacted source path]" if any(pattern.search(path) for _, pattern in patterns) else path
    for path in sorted(actual):
        if privacy:
            for label in sorted({label for label, pattern in patterns if pattern.search(path)}):
                hits.append({"path": safe_location(path), "line": None, "class": label})
        source = safe_path(root, path)
        if (root / path).is_symlink() or any(parent.is_symlink() for parent in (root / path).parents if parent != root and parent.is_relative_to(root)):
            raise ValueError("Symlink in declared source")
        data = source.read_bytes()
        family = declared[path]
        files.append({"path": path, "family": family["id"], "license": family["license"], "sha256": sha256(data)})
        try:
            content = data.decode("utf-8")
            if "\x00" in content:
                raise UnicodeError("binary")
        except UnicodeError:
            binary.append(path)
            continue
        if source.suffix.lower() == ".md":
            found_links.update(documentation_links(content))
        if privacy:
            for number, line in enumerate(content.splitlines(), 1):
                for label in sorted({label for label, pattern in patterns if pattern.search(line)}):
                    hits.append({"path": safe_location(path), "line": number, "class": label})
    if found_links - refs.keys() or (not bundle and refs.keys() - found_links):
        raise ValueError("External documentation reference coverage mismatch")
    if hits:
        return {"schema_version": "0.1", "privacy": {"performed": True, "findings": hits,
                "binary_not_scanned": [safe_location(path) for path in binary]},
                "qualification": "Publication screen found matches; detailed inventory withheld.", "mutation": "none"}
    return {"schema_version": "0.1", "scope": "selected-installed-bundle" if bundle else "source-checkout",
            "catalog_version": read_json(root / "catalog/capabilities.json")["catalog_version"],
            "file_count": len(files), "files": files, "family_count": len(families),
            "unbundled_count": len(declared) - len(actual),
            "external_reference_count": len(found_links),
            "external_references": [refs[url] for url in sorted(found_links)],
            "privacy": {"performed": privacy, "findings": hits, "binary_not_scanned": binary},
            "qualification": "Declared rights and file coverage only; not independent rights, authority or security clearance.",
            "mutation": "none"}


def check(root=ROOT):
    caps, mods = catalog(root)
    if (root / "catalog/index.md").read_text() != render_index(root):
        raise ValueError("Catalog drift; regenerate")
    version=read_json(root / "catalog/capabilities.json").get("catalog_version","0.1")
    if tuple(map(int,version.split("."))) >= (0,12) and (root / "ROADMAP.md").read_text() != render_roadmap(root):
        raise ValueError("Roadmap drift; regenerate")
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
    if tuple(map(int,version.split("."))) >= (0,13):
        evidence_packet(read_json(root / "examples/research-evidence.json"))
    if tuple(map(int, version.split("."))) >= (0,14):
        source_inventory(root)
    verify_records(read_json(root / "examples/event.json"))
    validate_profile(read_json(root / "templates/profile.json"), caps)
    return {"capabilities": len(caps), "modules": len(mods), "local_links": "ok", "catalog": "in_sync", "sample_records": "valid"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("check")
    p = subs.add_parser("sources"); p.add_argument("--privacy", action="store_true"); p.add_argument("--private-terms", type=Path)
    p = subs.add_parser("catalog"); p.add_argument("--write", action="store_true")
    p = subs.add_parser("evidence"); p.add_argument("packet", type=Path)
    p = subs.add_parser("roadmap"); p.add_argument("--write",action="store_true"); p.add_argument("--capability")
    p = subs.add_parser("plan"); p.add_argument("target"); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--profile", type=Path); p.add_argument("--operation-context", type=Path)
    p = subs.add_parser("generate"); p.add_argument("--destination", type=Path, required=True); p.add_argument("--name", required=True); p.add_argument("--apply", action="store_true"); p.add_argument("--route", choices=["files", "repo"], default="files"); p.add_argument("--select", action="append", default=[])
    p = subs.add_parser("doctor"); p.add_argument("destination", type=Path); p.add_argument("--expected-revision"); p.add_argument("--action", choices=sorted(ACTIONS), default="session_start"); p.add_argument("--operation-context", type=Path)
    p = subs.add_parser("update-preview"); p.add_argument("destination", type=Path); p.add_argument("--source", type=Path, default=ROOT); p.add_argument("--from-revision", required=True); p.add_argument("--select", action="append")
    for command in ("update-stage", "update-activate", "update-rollback", "update-status"):
        p = subs.add_parser(command); p.add_argument("destination", type=Path); p.add_argument("--from-revision", required=True); p.add_argument("--to-revision", required=True)
        if command == "update-stage":
            p.add_argument("--source", type=Path, default=ROOT); p.add_argument("--select", action="append")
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
        if args.command == "roadmap":
            if args.write:
                if args.capability:
                    raise ValueError("Cannot write a filtered roadmap")
                (ROOT / "ROADMAP.md").write_text(render_roadmap(),encoding="utf-8")
                print("Roadmap regenerated.")
                return 0
            result = roadmap(capability=args.capability)
        elif args.command == "evidence": result = evidence_packet(read_json(args.packet))
        elif args.command == "check": result = check()
        elif args.command == "sources":
            result = source_inventory(privacy=args.privacy, private_terms=args.private_terms)
            if result["privacy"]["findings"]:
                print(json.dumps(result, indent=2))
                return 1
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
        elif args.command == "doctor":
            result = bundle_doctor(args.destination, args.expected_revision, args.action, read_json(args.operation_context) if args.operation_context else None)
        elif args.command == "update-preview":
            result = update_preview(args.destination, args.source, args.from_revision, args.select)
        elif args.command == "update-stage":
            result = stage_update(args.destination, args.source, args.from_revision, args.to_revision, args.select)
        elif args.command == "update-status":
            _, operation, _, state = _update_state(args.destination, args.from_revision, args.to_revision, allow_partial=True)
            result = {**operation, "state": state, "mutation": "none"}
        elif args.command in {"update-activate", "update-rollback"}:
            result = switch_update(args.destination, args.from_revision, args.to_revision, rollback=args.command == "update-rollback")
        elif args.command == "verify-bundle": result = verify_bundle(args.path, args.expected_revision)
        else: result = generate(args.destination, args.name, args.apply, route=args.route, selected=args.select)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError, re.error) as exc:
        if args.command == "sources" and args.privacy:
            print("Not verified: source privacy screen could not complete; details suppressed to protect potentially private values.", file=sys.stderr)
        else:
            print(f"Not verified: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
