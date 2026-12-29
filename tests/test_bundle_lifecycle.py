"""Synthetic lifecycle effects; no external installation, authorization or revocation."""
import copy
from datetime import datetime, timezone
import importlib.util
import json
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("workspace", ROOT / "tools/workspace.py")
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class BundleLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name) / "workspace"
        self.initial = w.generate(self.dest, "Synthetic workspace", True)
        self.old = self.initial["bundle_revision"]
        self.selected = ["storage.files", "collaboration.local-inbox"]
        self.active = self.dest / ".start-here"
        self.profile = self.dest / "profile.json"

    def preview(self):
        return w.update_preview(self.dest, ROOT, self.old, self.selected)

    def stage(self, plan):
        return w.stage_update(self.dest, ROOT, self.old, plan["to_revision"], self.selected)

    def test_stage_interrupt_after_partial_then_activate_rollback_preserves_private_overlay(self):
        (self.dest / "START-HERE.md").write_text("Private owner instructions")
        records = self.dest / "records.json"
        records.write_bytes((ROOT / "examples/event.json").read_bytes())
        private = {path: path.read_bytes() for path in [self.dest / "START-HERE.md", records, self.profile]}
        plan = self.preview()
        self.assertFalse((self.dest / ".start-here-updates").exists())
        self.assertIn("tools/inbox.py", plan["added"])
        self.assertNotEqual(plan["from_revision"], plan["to_revision"])
        original = w._write_stage
        count = 0

        def interrupt(path, content, scratch):
            nonlocal count
            count += 1
            if count == 5:
                scratch.write_bytes(b"Interrupted")
                raise OSError("synthetic interruption")
            return original(path, content, scratch)

        with patch.object(w, "_write_stage", side_effect=interrupt):
            with self.assertRaisesRegex(OSError, "interruption"):
                self.stage(plan)
        self.assertEqual(w.verify_bundle(self.active, self.old)["bundle_revision"], self.old)
        _, _, op, state = w._update_state(self.dest, self.old, plan["to_revision"], allow_partial=True)
        self.assertEqual(state, "preparing")
        existing_files = {p: p.stat().st_mtime_ns for p in (op / "candidate").rglob("*") if p.is_file()}
        self.assertTrue(existing_files)
        self.assertEqual(self.stage(plan)["state"], "staged_or_rolled_back")
        self.assertEqual({p: p.stat().st_mtime_ns for p in existing_files}, existing_files)
        self.assertEqual(self.stage(plan)["mutation"], "none")

        # Simulate interruption after prior was retained but before candidate activation.
        original_rename = Path.rename
        def fail_second_rename(path, target):
            if path.name == "candidate":
                raise OSError("synthetic second rename failure")
            return original_rename(path, target)
        with patch.object(Path, "rename", fail_second_rename):
            with self.assertRaisesRegex(OSError, "second rename"):
                w.switch_update(self.dest, self.old, plan["to_revision"])
        self.assertFalse(self.active.exists())
        self.assertEqual(w._update_state(self.dest, self.old, plan["to_revision"])[3], "resume_activation_or_rollback")
        self.assertEqual(w.switch_update(self.dest, self.old, plan["to_revision"])["state"], "active")
        self.assertEqual(w.switch_update(self.dest, self.old, plan["to_revision"])["mutation"], "none")
        self.assertTrue((self.active / "tools/inbox.py").is_file())
        self.assertEqual(w.verify_bundle(op / "prior", self.old)["bundle_revision"], self.old)
        self.assertEqual({p: p.read_bytes() for p in private}, private)
        new = w.bundle_doctor(self.dest, plan["to_revision"])
        self.assertIn("collaboration.local-inbox", new["bundled_not_selected"])
        # New task data advanced while the new bundle was active. Rollback must retain it.
        records.write_text("New private progress")
        self.assertEqual(w.switch_update(self.dest, self.old, plan["to_revision"], rollback=True)["state"], "staged_or_rolled_back")
        self.assertFalse((self.active / "tools/inbox.py").exists())
        self.assertEqual(records.read_text(), "New private progress")
        self.assertTrue((op / "candidate" / "tools/inbox.py").is_file())
        self.assertEqual(w.switch_update(self.dest, self.old, plan["to_revision"], rollback=True)["mutation"], "none")

    def test_initial_generation_resumes_exact_stage_without_partial_master(self):
        for route in ("files", "repo"):
            with self.subTest(route=route):
                dest = self.dest.parent / ("new-" + route)
                original = w._write_stage
                count = 0
                def interrupt(path, content, scratch):
                    nonlocal count
                    count += 1
                    if count == 5:
                        scratch.write_bytes(b"Interrupted")
                        raise OSError("copy failed")
                    return original(path, content, scratch)
                with patch.object(w, "_write_stage", side_effect=interrupt):
                    with self.assertRaisesRegex(OSError, "copy failed"):
                        w.generate(dest, "New workspace", True, route=route)
                self.assertFalse(dest.exists())
                with self.assertRaisesRegex(ValueError, "Conflicting stage"):
                    w.generate(dest, "Different workspace", True, route=route)
                result = w.generate(dest, "New workspace", True, route=route)
                self.assertTrue(result["verified"])
                w.verify_bundle(dest / ".start-here", result["bundle_revision"])
                with self.assertRaisesRegex(ValueError, "already exists"):
                    w.generate(dest, "New workspace", True, route=route)

    def test_rollback_from_between_renames(self):
        plan = self.preview()
        self.stage(plan)
        _, _, op, _ = w._update_state(self.dest, self.old, plan["to_revision"])
        self.active.rename(op / "prior")
        w.switch_update(self.dest, self.old, plan["to_revision"], rollback=True)
        w.verify_bundle(self.active, self.old)

    def test_refuse_wrong_pin_changed_managed_source_and_unknown_content(self):
        plan = self.preview()
        with self.assertRaisesRegex(ValueError, "target pin"):
            w.stage_update(self.dest, ROOT, self.old, "sha256:" + "1"*64, self.selected)
        extra = self.active / "owner-addon.txt"
        extra.write_text("User-owned extra")
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            self.stage(plan)
        self.assertEqual(extra.read_text(), "User-owned extra")
        extra.unlink()
        self.stage(plan)
        path = self.active / "START-HERE.md"
        old_bytes = path.read_bytes()
        path.write_text("Local customization")
        with self.assertRaisesRegex(ValueError, "drift"):
            w.switch_update(self.dest, self.old, plan["to_revision"])
        self.assertEqual(path.read_text(), "Local customization")
        path.write_bytes(old_bytes)
        w.switch_update(self.dest, self.old, plan["to_revision"])
        path.write_text("New customization")
        with self.assertRaisesRegex(ValueError, "drift"):
            w.switch_update(self.dest, self.old, plan["to_revision"], rollback=True)
        self.assertEqual(path.read_text(), "New customization")

    def test_conflicting_partial_stage_does_not_overwrite(self):
        plan = self.preview()
        self.stage(plan)
        _, _, op, _ = w._update_state(self.dest, self.old, plan["to_revision"])
        file = op / "candidate" / "START-HERE.md"
        file.write_text("Unexpected staged bytes")
        with self.assertRaisesRegex(ValueError, "Conflicting stage"):
            self.stage(plan)
        self.assertEqual(file.read_text(), "Unexpected staged bytes")
        w.verify_bundle(self.active, self.old)

    def test_noncanonical_source_path_refused_before_stage_writes(self):
        source = self.dest.parent / "source"
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        catalog = source / "catalog/capabilities.json"
        data = w.read_json(catalog)
        # Resolves inside source itself, but would resolve outside a stage candidate.
        data["modules"][0]["path"] = "../source/playbooks/context.md"
        catalog.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "Noncanonical"):
            w.update_preview(self.dest, source, self.old, self.selected)
        with self.assertRaisesRegex(ValueError, "Noncanonical"):
            w.stage_update(self.dest, source, self.old, "sha256:"+"2"*64, self.selected)
        self.assertFalse((self.dest / ".start-here-updates").exists())
        fresh = self.dest.parent / "fresh"
        with self.assertRaisesRegex(ValueError, "Noncanonical"):
            w.generate(fresh, "Synthetic", True, root=source)
        self.assertFalse(fresh.exists())

    def test_unowned_scratch_collision_preserved(self):
        plan = self.preview()
        op = self.dest / ".start-here-updates" / plan["operation"]
        op.mkdir(parents=True)
        scratch = op / "scratch"
        scratch.write_text("Unowned data")
        with self.assertRaisesRegex(ValueError, "Missing update plan"):
            self.stage(plan)
        self.assertEqual(scratch.read_text(), "Unowned data")
        fresh = self.dest.parent / "other"
        create = self.dest.parent / ".other.start-here-create"
        create.mkdir()
        (create / "scratch").write_text("Unowned data")
        with self.assertRaisesRegex(ValueError, "Missing generation plan"):
            w.generate(fresh, "Other workspace", True)
        self.assertEqual((create / "scratch").read_text(), "Unowned data")

    def test_doctor_distinguishes_installed_selected_and_receipt_context(self):
        profile = w.read_json(self.profile)
        cid = "storage.files"
        scope = dict(host="local", account="redacted-A", target="private folder", route="file", scope="save")
        receipt = dict(scope, id="synthetic-receipt", capability_version="0.3", actions=["save"],
                       result="pass", expected="saved", actual="reopened",
                       checked_at="2025-01-01T00:00:00Z", expires_at="2025-02-01T00:00:00Z")
        profile["observations"][cid] = {"state":"verified", "receipt":receipt}
        profile["destinations"][cid] = scope["target"]
        profile["selected"].append("registry.sheets")
        self.profile.write_text(json.dumps(profile))
        raw = self.profile.read_bytes()
        now = datetime(2025, 1, 2, tzinfo=timezone.utc)
        def doctor(current=scope, clock=now, action="save"):
            report = w.bundle_doctor(self.dest, self.old, action, {cid: current}, clock)
            return report, next(c for c in report["capabilities"] if c["id"] == cid)
        report, row = doctor()
        self.assertTrue(row["receipt_matches_action"])
        self.assertIn("registry.sheets", report["selected_not_bundled"])
        self.assertFalse(doctor(dict(scope, account="redacted-B"))[1]["receipt_matches_action"])
        self.assertFalse(doctor(clock=datetime(2025, 2, 2, tzinfo=timezone.utc))[1]["receipt_matches_action"])
        self.assertFalse(doctor(action="install")[1]["receipt_matches_action"])
        self.assertEqual(raw, self.profile.read_bytes())
        profile["observations"][cid]["state"] = "revoked"
        profile["selected"].append("future.capability")
        self.profile.write_text(json.dumps(profile))
        report, row = doctor()
        self.assertFalse(row["receipt_matches_action"])
        self.assertEqual(report["unknown_to_installed_catalog"], ["future.capability"])
        self.assertIn(cid, row["revoked_or_unavailable_dependencies"])
        self.assertEqual(w.read_json(self.profile)["observations"][cid]["receipt"], receipt)
