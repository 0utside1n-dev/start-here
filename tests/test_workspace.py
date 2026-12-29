import copy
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

    def test_worker_direct(self):
        for target in ("registry.worker.install", "registry.worker.adopt"):
            p = w.plan(target, "deploy")
            self.assertNotIn("repo.github", p["required_order"])
            self.assertNotIn("registry.sheets", p["required_order"])
            self.assertEqual(p["package_status"], "local-candidate" if target.endswith(".install") else "candidate")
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
            self.assertIn("connector-plan", (dest/".start-here/github-connected-registry.md").read_text())
            self.assertIn("python3 .start-here/registry.py", (dest/".start-here/github-connected-registry.md").read_text())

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
        profile["observations"][cid] = {"state":"verified","receipt":"pinned readback",
            "target":"private fixture","capability_version":"0.1","actions":["connect"]}
        self.assertIn(cid, w.plan(cid,"connect",profile)["matched_receipts"])
        self.assertIn(cid, w.plan(cid,"publish",profile)["unverified_or_missing"])
        profile["destinations"][cid] = "other fixture"
        self.assertIn(cid, w.plan(cid,"connect",profile)["unverified_or_missing"])
        profile["destinations"][cid] = "private fixture"
        profile["observations"][cid]["capability_version"] = "older"
        self.assertIn(cid, w.plan(cid,"connect",profile)["unverified_or_missing"])
        profile["observations"][cid]["state"] = "revoked"
        self.assertNotIn("recipes/github.md", w.plan("workspace.core","tool_select",profile)["read_for_action"])
        self.assertIn("recipes/github.md", w.plan("workspace.core","revoke",profile)["read_for_action"])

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
                with self.assertRaisesRegex(ValueError,"module drift"):
                    w.installed_context(dest/".start-here/modules.json","session_start")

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
