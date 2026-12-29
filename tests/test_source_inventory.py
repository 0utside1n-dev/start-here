import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import workspace as w


class SourceInventoryTests(unittest.TestCase):
    def copied_tree(self, home):
        return Path(shutil.copytree(ROOT, Path(home) / "source",
                                  ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc")))

    def test_source_release_coverage_and_optional_bundle(self):
        result = w.source_inventory(ROOT, privacy=True)
        self.assertEqual(result["file_count"], len(result["files"]))
        self.assertEqual(result["privacy"]["findings"], [])
        self.assertIn("assets/architecture.png", result["privacy"]["binary_not_scanned"])
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "private"
            w.generate(dest, "Synthetic", True)
            bundle = dest / ".start-here"
            installed = w.source_inventory(bundle, privacy=True)
            self.assertEqual(installed["scope"], "selected-installed-bundle")
            self.assertLess(installed["file_count"], result["file_count"])
            self.assertEqual(installed["privacy"]["findings"], [])
            self.assertNotIn("docs/release-sources.md", w.plan("workspace.core", "session_start", root=bundle)["read_for_action"])

    def test_mismatches_refuse_without_emitting_unknown_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copied_tree(tmp)
            unknown = root / "unlisted.txt"
            unknown.write_text("synthetic")
            with self.assertRaisesRegex(ValueError, "1 unknown, 0 missing"):
                w.source_inventory(root)
            unknown.unlink()
            manifest = root / "catalog/sources.json"
            data = w.read_json(manifest)
            broken = copy.deepcopy(data)
            broken["families"][0]["paths"].append(broken["families"][0]["paths"][0])
            manifest.write_text(json.dumps(broken))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                w.source_inventory(root)
            manifest.write_text(json.dumps(data))
            (root / "README.md").unlink()
            with self.assertRaisesRegex(ValueError, "0 unknown, 1 missing"):
                w.source_inventory(root)

    def test_link_and_private_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copied_tree(tmp)
            readme = root / "README.md"
            original = readme.read_text()
            readme.write_text(original + "\n[New](https:" + "//example.invalid/not-reviewed)\n")
            with self.assertRaisesRegex(ValueError, "reference coverage"):
                w.source_inventory(root)
            term = "synthetic-" + "reserved-marker"
            credential = "gh" + "p_" + "F" * 38
            readme.write_text(original + "\n" + term + "\n" + credential + "\n")
            terms = Path(tmp) / "terms.txt"
            terms.write_text(term + "\n")
            checked = w.source_inventory(root, privacy=True, private_terms=terms)
            hits = checked["privacy"]["findings"]
            self.assertEqual({hit["class"] for hit in hits}, {"private-literal", "git-token"})
            self.assertTrue(all(hit["path"] == "README.md" for hit in hits))
            self.assertNotIn(term, json.dumps(checked))
            self.assertNotIn(credential, json.dumps(checked))
            with self.assertRaisesRegex(ValueError, "outside"):
                w.source_inventory(root, privacy=True, private_terms=readme)

    def test_classified_url_and_error_never_echo_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copied_tree(tmp)
            token = "Synthetic" + "SignatureValue" * 2
            url = "https:" + "//example.invalid/download?sig=" + token
            readme = root / "README.md"
            readme.write_text(readme.read_text() + "\n[New](" + url + ")\n")
            manifest = root / "catalog/sources.json"
            d = w.read_json(manifest)
            d["external_references"].append({
                "url": url, "revision": "mutable", "disposition": "reference-only",
                "rights_basis": "synthetic only", "qualification": "test"})
            manifest.write_text(json.dumps(d))
            result = w.source_inventory(root, privacy=True)
            self.assertEqual({x["class"] for x in result["privacy"]["findings"]}, {"signed-url-query"})
            self.assertNotIn(token, json.dumps(result))
            self.assertNotIn("external_references", result)
            invocation = [sys.executable, str(root / "tools/workspace.py"), "sources", "--privacy"]
            failed = subprocess.run(invocation, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertNotIn(token, failed.stdout + failed.stderr)
            (root / token).write_text("synthetic")
            failed = subprocess.run(invocation, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertNotIn(token, failed.stdout + failed.stderr)


if __name__ == "__main__":
    unittest.main()
