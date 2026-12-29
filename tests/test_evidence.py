"""Optional source-to-finding receipts constrain claims without granting authority."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("workspace",ROOT/"tools/workspace.py")
w=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.packet=w.read_json(ROOT/"examples/research-evidence.json")

    def test_worked_case_read_only_and_unrun_retained(self):
        before=copy.deepcopy(self.packet)
        result=w.evidence_packet(self.packet)
        self.assertEqual(result["dispositions_as_recorded"],{"proposed":0,"applied":1,"declined":0,"open":1})
        self.assertEqual(result["mutation"],"none")
        self.assertIn("not independently verified",result["validation"])
        self.assertEqual(before,self.packet)
        self.assertEqual(self.packet["findings"][1]["effect"]["state"],"unrun")

    def test_bad_source_reference_duplicate_and_rights(self):
        for fix,expected in [
            (lambda p:p["findings"][0].update(sources=["missing"]),"source references"),
            (lambda p:p["sources"].append(copy.deepcopy(p["sources"][0])),"Duplicate"),
            (lambda p:p["sources"][2].update(use="copy"),"rights or access"),
            (lambda p:p["sources"][1].update(use="adapt"),"rights or access"),
            (lambda p:p["sources"][0].update(observed_at="2026-12-29T09:07:00"),"offset"),
            (lambda p:p["findings"][0].update(sources=["S-03"]),"accessible evidence"),
        ]:
            packet=copy.deepcopy(self.packet)
            fix(packet)
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError,expected):
                w.evidence_packet(packet)

    def test_review_and_application_are_distinct(self):
        for fix in [
            lambda f:f["review"].update(state="open"),
            lambda f:f.pop("effect"),
            lambda f:f["effect"].update(state="skipped"),
            lambda f:f["effect"].update(state="unrun"),
            lambda f:f["effect"].update(state="failed"),
            lambda f:f.update(kind="unknown"),
        ]:
            packet=copy.deepcopy(self.packet)
            fix(packet["findings"][0])
            with self.assertRaisesRegex(ValueError,"Applied finding"):
                w.evidence_packet(packet)
        packet=copy.deepcopy(self.packet)
        packet["findings"][0]["disposition"]="declined"
        with self.assertRaisesRegex(ValueError,"Declined finding"):
            w.evidence_packet(packet)

    def test_installed_packet_and_no_mandatory_action_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"private"
            r=w.generate(dest,"Evidence practice",True)
            bundle=dest/".start-here"
            self.assertEqual(w.evidence_packet(w.read_json(bundle/"examples/research-evidence.json"))["findings"],2)
            w.verify_bundle(bundle,r["bundle_revision"])
            paths=w.plan("workspace.core","session_start",root=bundle)["read_for_action"]
            self.assertNotIn("examples/research-evidence.json",str(paths))
