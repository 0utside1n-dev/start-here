import copy
import json
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import tempfile
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("workspace", ROOT / "tools/workspace.py")
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

class WorkspaceTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(w.check()["catalog"], "in_sync")

    def test_standalone_kernel_portable_specimen(self):
        source=(ROOT/"START-HERE.md").read_text()
        specimen=json.loads(source.split("```json",1)[1].split("```",1)[0])
        self.assertEqual(w.verify_records(specimen)["records"],{"tasks":1,"handoffs":1,"decisions":1,"context":1})
        self.assertNotEqual(specimen["tasks"][0]["status"],"done")
        self.assertEqual(specimen["tasks"][0]["receipt"],"")
        self.assertIn("unsaved",specimen["handoffs"][0]["evidence"])

    def test_one_entry_beginner_and_existing_mixed_workspace(self):
        fresh=w.entry("Draft one private checklist","ordinary chat")
        self.assertEqual(fresh["route"],"workspace.core")
        self.assertIsNone(fresh["declared_store"])
        self.assertFalse(fresh["candidate_only"])
        self.assertIn("no account",fresh["manual_fallback"])
        self.assertEqual(fresh["route_plan"]["required_order"],["workspace.core"])
        data=w.read_json(ROOT/"examples/event.json")
        profile=w.read_json(ROOT/"templates/profile.json")
        profile.update(workspace=data["workspace"],authoritative_store="files",
                       selected=["workspace.core","storage.files","registry.worker.install","collaboration.local-inbox"])
        before=copy.deepcopy(profile),copy.deepcopy(data)
        mixed=w.entry("Draft invitation","host-a",profile,data,"T-002","fresh")
        self.assertEqual(mixed["route"],"storage.files")
        self.assertEqual(set(mixed["route_plan"]["required_order"]),{"workspace.core","storage.files"})
        self.assertNotIn("docs/local-inbox.md", mixed["route_plan"]["read_for_action"])
        self.assertEqual(mixed["task"]["admission"],"blocked")
        self.assertEqual(mixed["task"]["dependency_handoffs"][0]["id"],"H-001")
        self.assertIn("registry.worker.install",mixed["other_selected_capabilities"])
        self.assertEqual((profile,data),before)
        self.assertEqual(w.entry("Continue","host-a",records=data)["authority_state"],"unselected_existing_record")
        self.assertIn("Reopen",w.entry("Continue","host-a",profile)["next_step"])
        with self.assertRaisesRegex(ValueError,"Record workspace"):
            w.entry("Continue","host-a",dict(profile,workspace="other"),data)

    def test_one_entry_direct_advanced_and_revoked_or_changed_host(self):
        profile=w.read_json(ROOT/"templates/profile.json")
        profile.update(authoritative_store="worker", selected=["registry.worker.adopt","registry.sheets","repo.github"])
        cid="registry.gateway"
        context={cid:dict(host="host-a",account="actor-a",target="private service",route="direct",scope="read")}
        profile["destinations"][cid]="private service"
        receipt=dict(context[cid], id="gateway-receipt",capability_version="0.1",actions=["session_start"],
                     expected="read",actual="read",result="pass",checked_at="2025-01-01T00:00:00Z",expires_at="2025-02-01T00:00:00Z")
        profile["observations"][cid]={"state":"verified","receipt":receipt}
        now=datetime(2025,1,2,tzinfo=timezone.utc)
        adopted=w.entry("Resume shared task","host-a",profile,current=context,now=now)
        self.assertEqual(adopted["route"],"registry.worker.adopt")
        self.assertFalse(adopted["candidate_only"])
        self.assertIn(cid,adopted["route_plan"]["matched_receipts"])
        self.assertNotIn("cloudflare.deploy",adopted["route_plan"]["required_order"])
        self.assertNotIn(cid,w.entry("Resume","host-b",profile,current=context,now=now)["route_plan"]["matched_receipts"])
        profile["observations"][cid]["state"]="revoked"
        revoked=w.entry("Resume","host-a",profile,current=context,now=now)
        self.assertIn(cid,revoked["route_plan"]["unverified_or_missing"])
        self.assertEqual(revoked["declared_store"],"worker")
        self.assertIn("unsaved",revoked["manual_fallback"])
        direct=w.entry("Prepare a directly installed Worker","host-a",target="registry.worker.install",action="install")
        self.assertTrue(direct["candidate_only"])
        self.assertIsNone(direct["declared_store"])
        for unwanted in ("registry.sheets","registry.repo","repo.github"):
            self.assertNotIn(unwanted,direct["route_plan"]["required_order"])
        self.assertIn("cloudflare.deploy",direct["route_plan"]["required_order"])

    def test_one_entry_installed_cli_and_predecessor_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)/"private"
            data=w.read_json(ROOT/"examples/event.json")
            w.generate(dest,data["workspace"],True,selected=["collaboration.local-inbox","registry.worker.install"])
            data["tasks"][0].update(status="done",owner="",receipt="Checklist saved and reopened")
            (dest/"records.json").write_text(json.dumps(data))
            output=subprocess.run([sys.executable,".start-here/workspace.py","entry","--goal","Draft invitation",
                    "--host","local","--profile","profile.json","--records","records.json","--task","T-002","--actor","fresh",
                    "--index",".start-here/modules.json"],cwd=dest,capture_output=True,text=True,check=True)
            result=json.loads(output.stdout)
            self.assertEqual(result["task"]["admission"],"ready_for_claim_review")
            self.assertEqual(result["task"]["dependency_receipts"][0]["receipt"],"Checklist saved and reopened")
            self.assertEqual(result["mutation"],"none")
            self.assertEqual(json.loads((dest/"records.json").read_text()),data)
            # A full mixed installed bundle must verify, but unrelated action-triggered
            # modules do not become entry reads just because they exist.
            installed=w.read_json(dest/"profile.json")
            old=w.session_plan(data,"T-002","fresh","recover",dest/".start-here/modules.json")
            self.assertTrue(any(m["id"]=="tool.local-inbox" or m["path"].endswith("docs/local-inbox.md") for m in old["installed_modules"]))
            scoped=w.entry("Recover the selected task","local",installed,data,"T-002","fresh",action="recover",
                           index_path=dest/".start-here/modules.json")
            self.assertFalse(any(m["path"].endswith("docs/local-inbox.md") or m["path"].endswith("worker/README.md")
                                 for m in scoped["task"]["installed_modules"]))
            self.assertTrue(any(m["id"]=="playbook.recovery" for m in scoped["task"]["installed_modules"]))

    def test_native_library_route_is_independent_and_not_an_access_grant(self):
        p=w.plan("host.library.chatgpt","session_start")
        self.assertEqual(p["required_order"], ["workspace.core","host.library.chatgpt"])
        self.assertEqual(p["package_status"], "connector-tested")
        self.assertEqual(p["matched_receipts"],[])
        self.assertIn("host.library.chatgpt",p["unverified_or_missing"])
        self.assertIn("recipes/providers.md",p["read_for_action"])
        self.assertNotIn("host.project",p["required_order"])
        self.assertNotIn("registry.sheets",p["required_order"])

    def test_worker_direct(self):
        for target in ("registry.worker.install", "registry.worker.adopt"):
            p = w.plan(target, "deploy")
            self.assertNotIn("repo.github", p["required_order"])
            self.assertNotIn("registry.sheets", p["required_order"])
            self.assertEqual(p["package_status"], "remote-synthetic-tested" if target.endswith(".install") else "candidate")
            self.assertEqual(p["matched_receipts"], [])
            self.assertIn(target, p["unverified_or_missing"])
            self.assertIn("playbooks/decisions.md", p["read_for_action"])
        self.assertNotIn("cloudflare.deploy", w.plan("registry.worker.adopt","claim")["required_order"])

    def test_generated_repo_docs_and_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "workspace"
            self.assertTrue(w.generate(dest, "Sample", True, route="repo")["verified"])
            for file in dest.rglob("*.md"):
                for link in re.findall(r"\]\(([^)\s]+)\)", file.read_text()):
                    if "://" not in link and not link.startswith("#"):
                        self.assertTrue((file.parent / link.split("#", 1)[0]).exists(), str(file)+": "+link)
            result = subprocess.run([sys.executable, ".start-here/registry.py", "inspect", "."],
                                    cwd=dest, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("connector-plan", (dest/".start-here/docs/github-connected-registry.md").read_text())
            self.assertIn("python3 tools/registry.py", (dest/".start-here/docs/github-connected-registry.md").read_text())

    def test_action_specific(self):
        p = w.plan("workspace.core", "handoff")
        self.assertIn("playbooks/handoff.md", p["read_for_action"])
        self.assertNotIn("playbooks/tool-discovery.md", p["read_for_action"])

    def test_revoked_and_unverified(self):
        p = w.read_json(ROOT / "templates/profile.json")
        p["observations"] = {"workspace.core":{"state":"revoked","receipt":"older observation"}}
        self.assertIn("workspace.core", w.plan("workspace.core","session_start",p)["unverified_or_missing"])
        p["observations"]["workspace.core"] = {"state":"verified"}
        with self.assertRaises(ValueError):
            w.plan("workspace.core","session_start",p)

    def test_observation_scope_and_stale_version(self):
        profile = w.read_json(ROOT / "templates/profile.json")
        cid = "connector.github"
        profile["selected"].append(cid)
        profile["destinations"][cid] = "private fixture"
        profile["observations"][cid] = {"state":"verified","receipt":"legacy pinned readback"}
        self.assertNotIn(cid, w.plan(cid,"connect",profile)["matched_receipts"])
        context = {cid: {"host":"host-a", "account":"identity-a", "target":"private fixture", "route":"native", "scope":"read only"}}
        receipt = {**context[cid], "id":"fixture-1", "capability_version":"0.1", "actions":["connect"],
                   "result":"pass", "expected":"reopen fixture", "actual":"fixture reopened", "checked_at":"2025-01-01T00:00:00Z", "expires_at":"2025-02-01T00:00:00Z"}
        profile["observations"][cid]["receipt"] = receipt
        now = datetime(2025,1,2,tzinfo=timezone.utc)
        def plan(action="connect", current=context, clock=now):
            return w.plan(cid,action,profile,current=current,now=clock)
        self.assertIn(cid, plan()["matched_receipts"])
        self.assertNotIn(cid, plan(current={})["matched_receipts"])
        self.assertIn(cid, plan("publish")["unverified_or_missing"])
        for field in w.RECEIPT_CONTEXT:
            changed = copy.deepcopy(context); changed[cid][field] = "changed"
            self.assertIn(cid, plan(current=changed)["unverified_or_missing"])
        self.assertIn(cid, plan(clock=datetime(2025,2,1,tzinfo=timezone.utc))["unverified_or_missing"])
        profile["destinations"][cid] = "other fixture"
        self.assertIn(cid, plan()["unverified_or_missing"])
        profile["destinations"][cid] = "private fixture"
        receipt["capability_version"] = "older"
        self.assertIn(cid, plan()["unverified_or_missing"])
        profile["observations"][cid]["state"] = "revoked"
        self.assertNotIn("recipes/github.md", w.plan("workspace.core","tool_select",profile)["read_for_action"])
        self.assertIn("recipes/github.md", w.plan("workspace.core","revoke",profile)["read_for_action"])

    def test_selected_dependency_closure_and_revoked_chain(self):
        profile = w.read_json(ROOT / "templates/profile.json")
        profile["selected"] = ["collaboration.local-inbox"]
        plan = w.plan("workspace.core", "handoff", profile)
        self.assertIn("collaboration.manual", plan["navigation_capabilities"])
        self.assertIn("docs/local-inbox.md", plan["read_for_action"])
        profile["observations"] = {"collaboration.manual":{"state":"revoked"}}
        self.assertNotIn("docs/local-inbox.md", w.plan("workspace.core","handoff",profile)["read_for_action"])
        self.assertIn("docs/local-inbox.md", w.plan("collaboration.local-inbox","recover",profile)["read_for_action"])

    def test_action_triggers(self):
        self.assertIn("playbooks/session-lifecycle.md",w.plan("workspace.core","session_start")["read_for_action"])
        self.assertIn("playbooks/task-design.md",w.plan("workspace.core","task_design")["read_for_action"])
        self.assertIn("playbooks/install-vetting.md",w.plan("workspace.core","install")["read_for_action"])
        self.assertNotIn("playbooks/install-vetting.md",w.plan("workspace.core","handoff")["read_for_action"])
        self.assertIn("playbooks/model-delegation.md",w.plan("workspace.core","delegate")["read_for_action"])

    def test_session_inspection_and_ownership(self):
        data = w.read_json(ROOT / "examples/event.json")
        plan = w.session_plan(data,"T-002","fresh")
        self.assertEqual(plan["admission"],"blocked")
        self.assertEqual(plan["pending_dependencies"],["T-001"])
        self.assertEqual(plan["dependency_handoffs"][0]["id"],"H-001")
        self.assertEqual(plan["decision_review"][0]["owner_words"], data["decisions"][0]["owner_words"])
        self.assertEqual(w.session_plan(data,"T-001","fresh")["admission"],"held_by_other_or_unknown")
        self.assertEqual(w.session_plan(data,"T-001","session-one")["admission"],"resume_requires_verified_claim")
        data["tasks"][0].update(status="done",receipt="saved and reopened",owner="")
        self.assertEqual(w.session_plan(data,"T-002","fresh")["admission"],"ready_for_claim_review")
        data["tasks"][1]["owner"]="other"
        with self.assertRaisesRegex(ValueError,"Residual owner or claim"):
            w.session_plan(data,"T-002","fresh")
        data["tasks"][1]["owner"]=""
        data["context"][0]["status"]="superseded"
        plan=w.session_plan(data,"T-002","fresh")
        self.assertEqual(plan["context_for_action"],[])
        self.assertEqual(plan["context_inactive"][0]["id"],"C-001")

    def test_context_supersession_requires_adopted_later_source(self):
        data=w.read_json(ROOT/"examples/event.json")
        old=data["context"][0]
        old["status"]="adopted"
        newer=dict(old,id="C-002",version="0.2",supersedes="C-001",status="draft")
        data["context"].append(newer)
        self.assertIn("C-001",[c["id"] for c in w.session_plan(data,"T-002","fresh")["context_for_action"]])
        newer["status"]="adopted"
        view=w.session_plan(data,"T-002","fresh")
        self.assertEqual([c["id"] for c in view["context_for_action"]],["C-002"])
        self.assertEqual(view["context_inactive"][0]["replacement"],"C-002")

    def test_self_contained_generated_operating_modules(self):
        for route in ("files","repo"):
            with tempfile.TemporaryDirectory() as folder:
                dest=Path(folder)/"private"
                self.assertTrue(w.generate(dest,"Test workspace",True,route=route)["verified"])
                self.assertEqual((dest/".start-here/START-HERE.md").read_bytes(),(ROOT/"START-HERE.md").read_bytes())
                selected=w.installed_context(dest/".start-here/modules.json","session_start")
                self.assertIn("playbook.lifecycle",[m["id"] for m in selected])
                self.assertNotIn("playbook.install-vetting",[m["id"] for m in selected])
                record=dest/"fixture-export.json"
                record.write_text((ROOT/"examples/event.json").read_text())
                output=subprocess.run([sys.executable,".start-here/workspace.py","session","fixture-export.json","T-002",
                    "--actor","fresh","--index",".start-here/modules.json"],cwd=dest,capture_output=True,text=True)
                self.assertEqual(output.returncode,0,output.stderr)
                self.assertIn("blocked",output.stdout)
                (dest/".start-here/playbooks/session-lifecycle.md").write_text("changed without updating pin")
                with self.assertRaisesRegex(ValueError,"(module drift|Bundle file drift)"):
                    w.installed_context(dest/".start-here/modules.json","session_start")

    def test_pinned_offline_bundle_mixed_and_direct_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "private"
            p = w.generate(dest, "Sample", selected=["registry.worker.install", "collaboration.local-inbox"])
            self.assertFalse(dest.exists())
            result = w.generate(dest, "Sample", True, selected=["registry.worker.install", "collaboration.local-inbox"])
            self.assertEqual(p["bundle_revision"], result["bundle_revision"])
            bundle = dest / ".start-here"
            manifest = w.read_json(bundle / "bundle.json")
            self.assertEqual(w.verify_bundle(bundle, result["bundle_revision"])["selected"], result["selected"])
            self.assertIn("registry.gateway", manifest["selected"])
            self.assertIn("collaboration.manual", manifest["selected"])
            self.assertNotIn("registry.sheets", manifest["selected"])
            self.assertNotIn("repo.github", manifest["selected"])
            self.assertTrue((bundle / "worker/worker.mjs").is_file())
            self.assertTrue((bundle / "tools/inbox.py").is_file())
            self.assertFalse((bundle / "tools/sheets_registry.py").exists())
            self.assertFalse((bundle / "tools/registry.py").exists())
            self.assertEqual(w.read_json(dest / "profile.json")["authoritative_store"], "files")
            self.assertEqual(w.read_json(dest / "profile.json")["observations"], {})
            for doc in bundle.rglob("*.md"):
                for link in re.findall(r"\]\(([^)\s]+)\)", doc.read_text()):
                    if "://" not in link and not link.startswith("#"):
                        self.assertTrue((doc.parent / link.split("#", 1)[0]).exists(), str(doc)+": "+link)
            output = subprocess.check_output([sys.executable, ".start-here/workspace.py", "plan", "registry.worker.install",
                "--action", "deploy", "--profile", "profile.json"], cwd=dest, text=True)
            plan = json.loads(output)
            self.assertIn("registry.gateway", plan["required_order"])
            self.assertNotIn("repo.github", plan["required_order"])
            self.assertEqual(plan["matched_receipts"], [])
            self.assertEqual(plan["local_bundle"]["unbundled_required"], [])
            other = json.loads(subprocess.check_output([sys.executable, ".start-here/workspace.py", "plan", "registry.sheets"], cwd=dest, text=True))
            self.assertIn("registry.sheets", other["local_bundle"]["unbundled_required"])
            self.assertIn("runtime.worker-source", [m["id"] for m in w.installed_context(bundle / "modules.json", "deploy")])
            (bundle / "assets/architecture.png").write_bytes(b"damaged")
            with self.assertRaisesRegex(ValueError,"Bundle file drift"):
                w.verify_bundle(bundle)

    def test_bundle_metadata_and_expected_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "private"
            result = w.generate(dest, "Sample", True, selected=["registry.worker.adopt"])
            bundle = dest / ".start-here"
            self.assertFalse((bundle / "worker/worker.mjs").exists())
            self.assertTrue((bundle / "worker/README.md").is_file())
            with self.assertRaisesRegex(ValueError,"expected revision"):
                w.verify_bundle(bundle,"sha256:other")
            manifest = w.read_json(bundle / "bundle.json")
            manifest["selected"].append("registry.sheets")
            (bundle / "bundle.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"manifest drift"):
                w.verify_bundle(bundle,result["bundle_revision"])

    def test_session_refuses_index_tampering_and_incomplete_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "private"
            w.generate(dest, "Sample", True)
            bundle = dest / ".start-here"
            ix = bundle / "modules.json"
            original = ix.read_bytes()
            obj = w.read_json(ix)
            next(m for m in obj["modules"] if m["id"] == "playbook.lifecycle")["triggers"].remove("session_start")
            ix.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError, "Bundle file drift"):
                w.installed_context(ix,"session_start")
            # Even re-pinning the edited index cannot make metadata differ from canonical catalog.
            manifest = w.read_json(bundle / "bundle.json")
            manifest["files"]["modules.json"] = w.sha256(ix.read_bytes())
            manifest["bundle_revision"] = w.bundle_revision(manifest)
            (bundle / "bundle.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"module selection or metadata"):
                w.installed_context(ix,"session_start")
            ix.write_bytes(original)
            manifest["files"]["modules.json"] = w.sha256(original)
            for group in ("files","source_files"):
                manifest[group].pop("assets/architecture.png")
            manifest["source_revision"] = w.pin_set(manifest["source_files"])
            manifest["bundle_revision"] = w.bundle_revision(manifest)
            (bundle / "bundle.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"payload set mismatch"):
                w.verify_bundle(bundle)
            (bundle / "bundle.json").unlink()
            with self.assertRaises(FileNotFoundError):
                w.installed_context(ix,"session_start")

    def test_record_ready_and_validation(self):
        data = w.read_json(ROOT / "examples/event.json")
        self.assertEqual(w.verify_records(data)["ready"],[])
        data["tasks"][0].update(status="done",receipt="synthetic proof",owner="")
        self.assertEqual(w.verify_records(data)["ready"],["T-002"])
        data["tasks"][0]["receipt"] = ""
        with self.assertRaises(ValueError):
            w.verify_records(data)

    def test_duplicate_and_cycle_and_missing(self):
        data = w.read_json(ROOT / "examples/event.json")
        for dep in ["T-002","T-missing"]:
            broken = copy.deepcopy(data); broken["tasks"][0]["depends_on"] = [dep]
            with self.assertRaises(ValueError): w.verify_records(broken)
        data["tasks"].append(copy.deepcopy(data["tasks"][0]))
        with self.assertRaises(ValueError): w.verify_records(data)

    def test_generate_plan_apply_repeat(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "workspace"
            p = w.generate(dest,"Sample")
            self.assertFalse(p["applied"]); self.assertFalse(dest.exists())
            result = w.generate(dest,"Sample",True)
            self.assertTrue(result["verified"])
            self.assertEqual(w.verify_records(w.read_json(dest/"records.json"))["records"]["tasks"],0)
            with self.assertRaises(ValueError): w.generate(dest,"Sample",True)
            self.assertEqual(w.read_json(dest/"profile.json")["observations"],{})

if __name__ == "__main__":
    unittest.main()
