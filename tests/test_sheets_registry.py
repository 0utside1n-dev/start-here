import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import sheets_registry as s

class SheetsTests(unittest.TestCase):
    def setUp(self):
        self.cap=10
        self.sample=json.loads((ROOT/"examples/event.json").read_text())
        self.initial={"sheets":[{"properties":{"sheetId":0,"title":"Sheet1","gridProperties":{"rowCount":1000,"columnCount":26}}}]}
        plan=s.structure(self.initial,{"Sheet1":[]},self.cap)
        self.meta={"sheets":[{"properties":next(iter(x.values()))["properties"]} for x in plan]}
        self.blank={t:[] for t in s.HEADERS}

    def snapshot(self, records=None):
        rows=s.source_rows(records or self.sample,self.cap)
        for row in rows["Dependencies"][1:]:
            row[2]="waiting"
        rows["Ready"] += [[t["id"],"not_ready"] for t in (records or self.sample)["tasks"]]
        return rows

    def test_exact_roundtrip(self):
        self.sample["tasks"][0]["revision"]=15
        self.sample["tasks"][0].pop("next")
        self.sample["custom"]={"keep":[1,2]}
        self.assertEqual(s.export(self.snapshot(),self.cap),self.sample)

    def test_original_legacy_metadata_export_only(self):
        rows=self.snapshot()
        # The initial published layout used 9 Tasks columns and only four metadata keys.
        legacy=[s.LEGACY_HEADERS["Tasks"]]
        for row in rows["Tasks"][1:]:
            meta=json.loads(row[-1])
            meta["absent"]=[key for key in meta["absent"] if key!="claim_id"]
            legacy.append(row[:8]+[s.encode(meta)])
        rows["Tasks"]=legacy
        rows["START HERE"]=rows["START HERE"][:5]
        self.assertEqual(s.export(rows,self.cap),self.sample)
        partial=copy.deepcopy(rows)
        partial["START HERE"].append(["session_start",s.ENTRY["session_start"]])
        with self.assertRaisesRegex(ValueError,"Metadata mismatch"): s.export(partial,self.cap)
        current=self.snapshot();current["START HERE"]=current["START HERE"][:5]
        with self.assertRaisesRegex(ValueError,"Metadata mismatch"): s.export(current,self.cap)
        restored=s.source_rows(s.export(rows,self.cap),self.cap)
        self.assertEqual(restored["Tasks"][0],s.HEADERS["Tasks"])
        self.assertEqual(dict(restored["START HERE"][1:])["session_start"],s.ENTRY["session_start"])

    def test_new_only(self):
        with self.assertRaises(ValueError): s.structure(self.initial,{"Sheet1":[["Do not overwrite"]]},self.cap)
        with self.assertRaises(ValueError): s.seed(self.sample,self.meta,{"Tasks":[["Occupied"]],**{k:[] for k in s.HEADERS if k!="Tasks"}},self.cap)
        with self.assertRaises(ValueError): s.seed(self.sample,self.meta,{},self.cap)
        self.assertEqual(s.structure(self.meta,self.blank,self.cap),[])

    def test_typed_source_and_protection(self):
        self.sample["tasks"][0]["outcome"]="=1+1"
        requests=s.seed(self.sample,self.meta,self.blank,self.cap)
        cells=[r["updateCells"] for r in requests if "updateCells" in r]
        self.assertEqual(cells[1]["rows"][1]["values"][1],{"userEnteredValue":{"stringValue":"=1+1"}})
        grid=copy.deepcopy(self.meta)
        for cell,sheet in zip(cells,grid["sheets"]):
            sheet["data"]=[{"rowData":cell["rows"]}]
        self.assertTrue(s.verify_typed_grid(grid,self.cap))
        grid["sheets"][1]["data"][0]["rowData"][1]["values"][1]={"userEnteredValue":{"formulaValue":"=1+1"}}
        with self.assertRaises(ValueError): s.verify_typed_grid(grid,self.cap)
        warnings=[r["addProtectedRange"]["protectedRange"] for r in requests if "addProtectedRange" in r]
        self.assertEqual(len(warnings),2)
        self.assertTrue(all(r["warningOnly"] for r in warnings))

    def test_formula_readback_and_tamper(self):
        snapshot=self.snapshot()
        formulas=s.formulas(self.cap)
        for title,values in formulas.items():
            snapshot[title]=[s.HEADERS[title]]+[[""]*len(s.HEADERS[title]) for _ in range(self.cap)]
            for (row,col),formula in values.items(): snapshot[title][row-1][col-1]=formula
        self.assertTrue(s.verify_formula_snapshot(snapshot,self.cap))
        snapshot["Ready"][1][1]="=TRUE"
        with self.assertRaises(ValueError): s.verify_formula_snapshot(snapshot,self.cap)

    def test_reject_invalid_dependencies(self):
        for deps in (["T-404"],["T-001","T-001"],["T-002"]):
            data=copy.deepcopy(self.sample)
            data["tasks"][1]["depends_on"]=deps
            with self.assertRaises(ValueError): s.source_rows(data,self.cap)
        rows=self.snapshot();rows["Dependencies"] += [["T-002","T-001","waiting"]]
        with self.assertRaises(ValueError): s.export(rows,self.cap)

    def test_readiness_mismatch(self):
        rows=self.snapshot()
        rows["Ready"][2][1]="ready"
        with self.assertRaises(ValueError): s.export(rows,self.cap)
        self.sample["tasks"][0].update(status="done",receipt="verified",owner="")
        rows=self.snapshot()
        rows["Dependencies"][1][2]="done";rows["Ready"][2][1]="ready"
        self.assertEqual(s.export(rows,self.cap),self.sample)

    def test_manual_formulas_match_generator(self):
        import re
        text=(ROOT/"templates/sheets-manual.md").read_text()
        documented=re.findall(r"```\n(=.+)\n```",text)
        generated=s.formulas(100)
        self.assertEqual(documented,[generated["Dependencies"][(2,3)],generated["Ready"][(2,1)],generated["Ready"][(2,2)]])

    def test_capacity(self):
        with self.assertRaises(ValueError): s.source_rows(self.sample,9)
        with self.assertRaises(ValueError): s.source_rows(self.sample,501)
        self.sample["tasks"] += [dict(self.sample["tasks"][0],id=f"extra-{i}") for i in range(10)]
        with self.assertRaises(ValueError): s.source_rows(self.sample,self.cap)

if __name__=="__main__": unittest.main()
