#!/usr/bin/env python3
"""Offline capability planner, catalog renderer, record validator and fresh-folder generator."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
STATES = {"documented", "exposed", "eligible", "connected", "configured", "verified", "unavailable", "unknown", "revoked"}
STATUSES = {"not_started", "in_progress", "blocked", "done"}
ACTIONS = {"session_start", "capability_change", "tool_select", "checkpoint", "finish", "handoff", "decision", "connect", "install", "publish", "spend", "deploy", "migrate", "save", "claim", "research", "review", "revoke", "recover", "collaborate", "skill_handoff", "generate", "diagnose", "plugin_select"}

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

def plan(target, action, profile=None, root=ROOT):
    caps, mods = catalog(root)
    profile = validate_profile(profile or read_json(root / "templates/profile.json"), caps)
    required = dependencies(target, caps)
    chosen = set(required) | set(profile["selected"])
    observations = profile.get("observations", {})
    # Never treat a selected route or installed component as authority to act.
    verified = {cid for cid, o in observations.items() if o["state"] == "verified" and o.get("receipt")}
    # Plan includes appropriate guards even before prerequisites have been installed.
    eligible_modules = [m["path"] for m in mods.values() if action in m["triggers"] and set(m["requires"]) <= chosen]
    return {"target": target, "package_status": caps[target]["status"], "recipe": caps[target]["recipe"],
            "required_order": required, "optional": caps[target]["optional"],
            "verified_with_recorded_receipt": [c for c in required if c in verified],
            "unverified_or_missing": [c for c in required if c not in verified],
            "read_for_action": list(dict.fromkeys(eligible_modules)),
            "authority": "Check current permission, target, scope and applicable safeguards before acting.",
            "mutation": "none"}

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
        if t["status"] == "done" and not t.get("receipt"):
            raise ValueError(f"Done without receipt {i}")
        if t["status"] == "blocked" and not t.get("blocker"):
            raise ValueError(f"Blocked without cause {i}")
        dependencies(i, graph)
    for handoff in data["handoffs"]:
        if handoff["task"] not in tasks or not all(handoff.get(k) for k in ("time", "actor", "event", "next", "authority")):
            raise ValueError(f"Invalid handoff {handoff['id']}")
    ready = [i for i, t in tasks.items() if t["status"] == "not_started" and not t.get("blocker")
             and all(tasks[d]["status"] == "done" for d in t["depends_on"])]
    return {"records": {k: len(data[k]) for k in ("tasks", "handoffs", "decisions", "context")}, "ready": ready}

def render_index(root=ROOT):
    caps, mods = catalog(root)
    lines = ["# Module catalog", "", "Generated from capabilities.json; change the source, not this view.", "",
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
        else: result = generate(args.destination, args.name, args.apply, route=args.route)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Not verified: {exc}", file=sys.stderr); return 1

if __name__ == "__main__":
    raise SystemExit(main())
