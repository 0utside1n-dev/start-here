"""Public maintenance evidence is navigable without becoming consumer authority."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("workspace",ROOT/"tools/workspace.py")
w=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class RoadmapTests(unittest.TestCase):
    def test_source_gap_projection_and_selection(self):
        r=w.roadmap()
        self.assertEqual(len(r["gaps"]),20)
        self.assertEqual(r["mutation"],"none")
        self.assertIn("not permissions",r["authority"])
        picked=w.roadmap(capability="host.library.chatgpt")
        self.assertEqual([g["id"] for g in picked["gaps"]],["G07","G13"])
        self.assertTrue(all(g["remaining"] and g["next_proof"] for g in picked["gaps"]))
        self.assertEqual([g["id"] for g in w.roadmap(capability="connector.google.drive")["gaps"]],["G02","G13"])
        self.assertEqual([g["id"] for g in w.roadmap(capability="connector.google")["gaps"]],["G02","G13"])
        self.assertEqual([g["id"] for g in w.roadmap(capability="backup.external")["gaps"]],["G06","G19"])
        self.assertIn("[G19](#g19)",w.render_roadmap())
        self.assertEqual((ROOT/"ROADMAP.md").read_text(),w.render_roadmap())
        self.assertNotIn("maintainer roadmap",str(w.plan("workspace.core","session_start")["read_for_action"]).lower())

    def test_invalid_status_capability_and_generated_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"source"
            shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns(".git","__pycache__"))
            path=root/"catalog/roadmap.json"
            d=w.read_json(path)
            bad={**d,"gaps":[]}
            path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError,"roadmap schema"):w.roadmap(root)
            bad={**d,"purpose":None}
            path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError,"roadmap schema"):w.roadmap(root)
            d["gaps"][0]["state"]="done"
            path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"roadmap gap"):w.roadmap(root)
            d["gaps"][0]["state"]="partial"
            d["gaps"][0]["capabilities"].append("unknown.route")
            path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"capability"):w.roadmap(root)
            d["gaps"][0]["capabilities"].pop()
            d["gaps"][0]["related"].append("G99")
            path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"related roadmap"):w.roadmap(root)
            d["gaps"][0]["related"].pop()
            d["gaps"][0]["remaining"]+=" Revised proof."
            path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"Roadmap drift"):w.check(root)
            (root/"ROADMAP.md").write_text(w.render_roadmap(root))
            self.assertEqual(w.check(root)["catalog"],"in_sync")

    def test_generated_bundle_has_maintainer_reference_but_no_mandatory_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"private"
            r=w.generate(dest,"Synthetic",True)
            bundle=dest/".start-here"
            self.assertTrue((bundle/"ROADMAP.md").is_file())
            self.assertTrue((bundle/"catalog/roadmap.json").is_file())
            w.verify_bundle(bundle,r["bundle_revision"])
            self.assertEqual(w.roadmap(bundle,capability="registry.sheets")["mutation"],"none")
            self.assertNotIn("ROADMAP.md",w.plan("workspace.core","session_start",root=bundle)["read_for_action"])
