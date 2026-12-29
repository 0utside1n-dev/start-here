"""Synthetic explicit catalog selection and installed-copy drift checks."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("workspace", ROOT / "tools/workspace.py")
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class ModuleNavigationTests(unittest.TestCase):
    def test_typed_records_and_action_guard(self):
        view = w.plan("workspace.core", "revoke")
        modules = {m["id"]:m for m in view["selected_module_records"]}
        for id in ("playbook.decisions", "playbook.recovery", "playbook.install-vetting"):
            m = modules[id]
            self.assertEqual(m["status"], "documented")
            self.assertEqual(m["license"], "MIT")
            self.assertEqual(m["source_kind"], "kit-relative")
            self.assertIn("no live authority", m["scope"])
            self.assertTrue(m["fallback"])
            self.assertEqual(len(m["sha256"]), 64)
            self.assertIn("sha256:", m["selection_pin"])
        self.assertNotIn("runtime.worker-source", modules)
        candidate = w.plan("registry.worker.install", "deploy")
        runtime = next(m for m in candidate["selected_module_records"] if m["id"] == "runtime.worker-source")
        self.assertEqual(runtime["status"], "candidate")
        self.assertEqual(candidate["matched_receipts"], [])
        self.assertIn("playbooks/decisions.md", w.plan("workspace.core","module_change")["read_for_action"])
        self.assertNotIn("playbooks/decisions.md", w.plan("workspace.core","handoff")["read_for_action"])

    def test_version_only_change_is_not_applicability_drift(self):
        m = w.catalog()[1]["playbook.decisions"]
        self.assertEqual(w.module_selection_pin(m), w.module_selection_pin(dict(m,version="99.1")))
        self.assertNotEqual(w.module_selection_pin(m),w.module_selection_pin(dict(m,triggers=m["triggers"]+["save"])))

    def test_old_installed_guard_missing_and_same_version_byte_applicability_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp/"prior-source"
            shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(".git","__pycache__"))
            file=source/"catalog/capabilities.json"
            obj=w.read_json(file)
            decisions=next(m for m in obj["modules"] if m["id"]=="playbook.decisions")
            decisions["triggers"].remove("revoke")
            recovery=next(m for m in obj["modules"] if m["id"]=="playbook.recovery")
            recovery["triggers"].remove("install")
            file.write_text(json.dumps(obj))
            (source/"catalog/index.md").write_text(w.render_index(source))
            # Layout/content changes with same version do not change explicit action selection.
            path=source/"playbooks/recovery.md"
            path.write_text(path.read_text()+"\n    - Synthetic changed outline\n")
            data=w.read_json(ROOT/"examples/event.json")
            dest=tmp/"private"
            w.generate(dest,data["workspace"],True,root=source,selected=["registry.worker.install"])
            result=w.entry("Revoke a scoped capability","fixture",w.read_json(dest/"profile.json"),
                           data,"T-002","fresh",action="revoke",index_path=dest/".start-here/modules.json")
            task=result["task"]
            self.assertIn("playbook.decisions",[m["id"] for m in task["installed_modules_missing_for_action"]])
            self.assertIn("playbook.recovery",[m["id"] for m in task["installed_module_pin_mismatches"]])
            self.assertIn("playbook.recovery",[m["id"] for m in task["installed_module_applicability_mismatches"]])
            self.assertNotIn("playbook.recovery",[m["id"] for m in task["installed_module_version_mismatches"]])
            self.assertNotIn("playbook.recovery",[m["id"] for m in task["installed_modules"]])
            self.assertNotIn("runtime.worker-source",[m["id"] for m in task["installed_modules_missing_for_action"]])
            self.assertIn("reconcile",task["installed_navigation"])
            self.assertIn("playbooks/decisions.md",result["route_plan"]["read_for_action"])
            self.assertEqual(result["mutation"],"none")

    def test_route_only_and_alternate_full_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"private"
            w.generate(dest,"Test workspace",True)
            idx=dest/".start-here/modules.json"
            result=w.entry("Inspect setup","fixture",w.read_json(dest/"profile.json"),action="revoke",index_path=idx)
            self.assertEqual(result["installed_route"]["installed_navigation"],"matches current action selection")
            with self.assertRaises(FileNotFoundError):
                w.entry("Inspect setup","fixture",index_path=dest/"missing.json")
            alternative=idx.parent/"other.json"
            obj=w.read_json(idx)
            obj["modules"]=[]
            alternative.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"canonical"):
                w.entry("Inspect setup","fixture",index_path=alternative)

    def test_inbox_entry_separates_installed_source_from_current_runtime_and_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=w.read_json(ROOT/"examples/event.json")
            dest=Path(tmp)/"private"
            w.generate(dest,data["workspace"],True,selected=["collaboration.inbox"])
            kit=dest/".start-here"
            profile=w.read_json(dest/"profile.json")
            result=w.entry("Check addressed messages","fixture",profile,data,"T-002","fresh",
                           target="collaboration.inbox",action="collaborate",root=kit,index_path=kit/"modules.json")
            self.assertEqual(result["installed_route"]["installed_navigation"],"matches current action selection")
            self.assertEqual(result["task"]["installed_navigation"],result["installed_route"]["installed_navigation"])
            self.assertEqual(result["route_plan"]["local_bundle"]["unbundled_required"],[])
            self.assertEqual(result["route_plan"]["matched_receipts"],[])
            self.assertEqual(result["route_plan"]["operation_qualification"],"unverified_or_mismatched")
            self.assertIn("GET /v1/inbox",result["next_step"])
            self.assertIn("existing scoped authorization",result["next_step"])
            self.assertIn("manual handoff",result["next_step"])
            self.assertEqual(result["authority_state"],"declared_needs_reopen")
            self.assertEqual(result["declared_store"],"files")
            self.assertTrue(result["candidate_only"])
            self.assertEqual(result["mutation"],"none")
            self.assertNotIn("registry.sheets",result["route_plan"]["required_order"])
            self.assertNotIn("registry.worker.install",result["route_plan"]["required_order"])
            omitted=Path(tmp)/"without-inbox"
            w.generate(omitted,data["workspace"],True)
            other=omitted/".start-here"
            absent=w.entry("Inspect route","fixture",w.read_json(omitted/"profile.json"),
                           target="collaboration.inbox",action="collaborate",root=other,index_path=other/"modules.json")
            self.assertIn("collaboration.inbox",absent["route_plan"]["local_bundle"]["unbundled_required"])
            self.assertIn("omits a required capability",absent["next_step"])
            self.assertNotIn("GET /v1/inbox",absent["next_step"])

    def test_metadata_difference_explicit_even_if_bytes_and_applicability_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            source=tmp/"prior-source"
            shutil.copytree(ROOT,source,ignore=shutil.ignore_patterns(".git","__pycache__"))
            catalog=source/"catalog/capabilities.json"
            obj=w.read_json(catalog)
            m=next(m for m in obj["modules"] if m["id"]=="playbook.handoff")
            m["status"]="candidate"
            catalog.write_text(json.dumps(obj))
            (source/"catalog/index.md").write_text(w.render_index(source))
            dest=tmp/"private"
            w.generate(dest,"Test workspace",True,root=source)
            view=w.entry("Prepare a handoff","fixture",w.read_json(dest/"profile.json"),action="handoff",
                         index_path=dest/".start-here/modules.json")["installed_route"]
            mismatch=next(m for m in view["installed_module_metadata_mismatches"] if m["installed"]["id"]=="playbook.handoff")
            self.assertEqual(mismatch["installed"]["status"],"candidate")
            self.assertEqual(mismatch["current"]["status"],"documented")
            self.assertEqual(view["installed_module_pin_mismatches"],[])
            self.assertEqual(view["installed_module_applicability_mismatches"],[])
            self.assertIn("reconcile descriptive metadata",view["installed_navigation"])
            match=next(m for m in view["installed_modules"] if m["id"]=="playbook.handoff")
            self.assertEqual(match["current_source_status"],"documented")

    def test_metadata_validation_and_legacy_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"source"
            shutil.copytree(ROOT,source,ignore=shutil.ignore_patterns(".git","__pycache__"))
            path=source/"catalog/capabilities.json"
            obj=w.read_json(path)
            obj["modules"][0].pop("fallback")
            path.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"source/scope/fallback"):
                w.catalog(source)
            obj.pop("module_defaults")
            path.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"metadata defaults"):
                w.catalog(source)
            obj["module_defaults"]=None
            path.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"metadata defaults"):
                w.catalog(source)
            obj.pop("module_defaults")
            obj["catalog_version"]="0.9"
            for m in obj["modules"]:
                m.pop("fallback",None);m.pop("status",None)
            path.write_text(json.dumps(obj))
            self.assertIn("context.navigation",w.catalog(source)[1])
