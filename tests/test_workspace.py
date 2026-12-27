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

    def test_record_ready_and_validation(self):
        data = w.read_json(ROOT / "examples/event.json")
        self.assertEqual(w.verify_records(data)["ready"],[])
        data["tasks"][0].update(status="done",receipt="synthetic proof")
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
