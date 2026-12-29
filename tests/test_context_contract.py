"""Behavioral contract: append context events, transfer through Sheets, then select."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import registry
import sheets_registry as sheets
import workspace

STAMP = "2026-01-01T12:00:00Z"


def operation(record):
    return dict(op_id="write-" + record["id"], actor="fixture-writer", time=STAMP,
                kind="context", task=None, expected_revision=None, claim_id=None, data=record)


def context(id, status=None, supersedes=None, triggers=None):
    record = dict(id=id, path="guide.md", purpose="Read guide", version="1",
                  read_when=triggers or ["session_start", "review"])
    if status is not None:
        record["status"] = status
    if supersedes is not None:
        record["supersedes"] = supersedes
    return record


def empty():
    return dict(schema_version="0.1", workspace="Fictional", tasks=[], context=[],
                decisions=[], handoffs=[], extra={"retain": True})


def task(id, status="not_started", depends=None, **extra):
    return dict(id=id, outcome="Synthetic task", done_when="Receipt", next="Review",
                depends_on=depends or [], status=status, owner="", claim_id="",
                revision=0, receipt="", blocker="") | extra


def snapshot(state):
    rows = sheets.source_rows(state, 10)
    tasks = {t["id"]: t for t in state["tasks"]}
    for row in rows["Dependencies"][1:]:
        dep = tasks[row[1]]
        row[2] = "done" if dep["status"]=="done" and dep.get("receipt") else "waiting"
    ready = workspace.verify_records(state)["ready"]
    rows["Ready"] += [[t["id"], "ready" if t["id"] in ready else "not_ready"] for t in state["tasks"]]
    return rows


class Contract(unittest.TestCase):
    def test_append_replay_transfer_and_select(self):
        s=empty()
        s["tasks"]=[task("T")]
        steps=[
            (context("legacy", triggers="session_start"), []),
            (context("draft","draft"), []),
            (context("v1","ADOPTED",["draft"]), ["v1"]),
            (context("draft2","candidate",["v1"]), ["v1"]),
            (context("v2","active",["v1","draft2"]), ["v2"]),
            (context("revoke","revoked",["v2"]), []),
        ]
        for record, expected in steps:
            s=registry.apply_operation(s, operation(record))
            restored=sheets.export(snapshot(s),10)
            self.assertEqual(restored,s)
            p=workspace.session_plan(restored,"T","fixture","session_start")
            self.assertEqual([x["id"] for x in p["context_for_action"]],expected)
            p=workspace.session_plan(restored,"T","fixture","review")
            self.assertEqual([x["id"] for x in p["context_for_action"]],expected)
        self.assertEqual(s["extra"], {"retain": True})

    def test_durable_event_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"registry/events").mkdir(parents=True)
            state=empty()
            state["registry_format"]="git-events-0.1"
            state["tasks"]=[task("T")]
            (root/"registry/base.json").write_bytes(registry.encoded(state))
            for record in [context("draft","draft"),context("adopted","adopted",["draft"]),
                           context("revoked","revoked",["adopted"])]:
                registry.append_local(root,operation(record),apply=True)
            replayed,seen,_=registry.replay(root)
            self.assertEqual(len(seen),3)
            restored=sheets.export(snapshot(replayed),10)
            self.assertEqual(restored,replayed)
            p=workspace.session_plan(restored,"T","fresh")
            self.assertEqual(p["context_for_action"],[])
            self.assertEqual({x["id"] for x in p["context_inactive"]},{"draft","adopted","revoked"})

    def test_legacy_workbook_export_then_new_layout(self):
        state=empty()
        state["tasks"]=[task("A",status="in_progress",owner="fixture",claim_id="claim"),
                        task("B",depends=["A"])]
        rows=snapshot(state)
        rows["Tasks"][0]=sheets.LEGACY_HEADERS["Tasks"]
        for row in rows["Tasks"][1:]:
            claim=row.pop(8)
            extra=json.loads(row[-1])
            extra["extra"]["claim_id"]=claim
            row[-1]=sheets.encode(extra)
        self.assertEqual(sheets.export(rows,10),state)
        # Check the actual legacy formula and typed source layout without pretending
        # that old formulas implement the new claim-ID column.
        formula_rows=copy.deepcopy(rows)
        typed={"sheets":[]}
        for i,(title,headers) in enumerate(sheets.LEGACY_HEADERS.items()):
            formula_rows[title]=[r+[""]*(len(headers)-len(r)) for r in rows[title]]
            formula_rows[title]+=[[""]*len(headers) for _ in range(11-len(formula_rows[title]))]
            for (r,c),f in sheets.formulas(10,legacy=True).get(title,{}).items():
                formula_rows[title][r-1][c-1]=f
            grid=[]
            for ri,row in enumerate(formula_rows[title],1):
                grid.append({"values":[{"userEnteredValue":{"formulaValue":v}} if (ri,ci) in sheets.formulas(10,legacy=True).get(title,{})
                             else {"userEnteredValue":{"stringValue":v}} if v else {} for ci,v in enumerate(row,1)]})
            typed["sheets"].append({"properties":{"title":title,"sheetId":i,
                    "gridProperties":{"rowCount":11,"columnCount":len(headers),"frozenRowCount":1}},
                    "data":[{"rowData":grid}]})
        self.assertTrue(sheets.verify_formula_snapshot(formula_rows,10))
        self.assertTrue(sheets.verify_typed_grid(typed,10,rows))
        # Upgrade is a new validated export/seed, never mutation of the old layout.
        self.assertEqual(sheets.source_rows(sheets.export(rows,10),10)["Tasks"][1][8],"claim")
        rows["Tasks"][1][3]="not_started"; rows["Tasks"][1][4]=""
        rows["Ready"][1][1]="ready"
        with self.assertRaises(ValueError): sheets.export(rows,10)

    def test_invalid_imports_refused(self):
        for bad in [
            task("B", claim_id="orphan"),
            task("B", owner="orphan"),
            task("B", status="in_progress", owner="fixture", claim_id="claim", depends=["A"]),
            task("B", status="done", receipt="proof", depends=["A"]),
            task("B", depends=["A","A"]),
            task("B", blocker="unexpected"),
            task("B", blocker=None),
            task("B", receipt=123),
        ]:
            s=empty(); s["tasks"]=[task("A"),bad]
            with self.subTest(task=bad), self.assertRaises(ValueError):
                workspace.verify_records(s)
            with self.assertRaises(ValueError): sheets.source_rows(s,10)

    def test_context_invalid_references_and_conflicts(self):
        s=empty(); s["tasks"]=[task("T")]
        s=registry.apply_operation(s,operation(context("one","adopted")))
        for bad in [context("unknown","adopted",["missing"]),context("repeat","adopted",["one","one"]),
                    context("malformed","adopted",triggers=["session_start",3])]:
            with self.assertRaises(ValueError): registry.apply_operation(s,operation(bad))
        s=registry.apply_operation(s,operation(context("proposal","candidate",["one"])))
        s=registry.apply_operation(s,operation(context("proposal2","draft",["proposal"])))
        with self.assertRaisesRegex(ValueError,"active predecessor"):
            registry.apply_operation(s,operation(context("incomplete","adopted",["proposal2"])))
        s=registry.apply_operation(s,operation(context("two","adopted",["one","proposal2"])))
        with self.assertRaises(ValueError): registry.apply_operation(s,operation(context("fork","adopted",["one"])))

    def test_claim_id_native_column_and_exact_roundtrip(self):
        s=empty(); s["tasks"]=[task("A",status="in_progress",owner="fixture",claim_id="claim")]
        rows=snapshot(s)
        self.assertIn("claim_id",sheets.HEADERS["Tasks"])
        i=sheets.HEADERS["Tasks"].index("claim_id")
        self.assertEqual(rows["Tasks"][1][i],"claim")
        self.assertEqual(sheets.export(rows,10),s)
        formula=sheets.formulas(10)["Ready"][(2,2)]
        self.assertIn("Tasks!I2=\"\"",formula)
        rows["Tasks"][1][3]="not_started"; rows["Tasks"][1][4]=""
        rows["Ready"][1][1]="ready"
        with self.assertRaises(ValueError): sheets.export(rows,10)

    @unittest.skipUnless(shutil.which("node"),"Node runtime unavailable")
    def test_worker_context_and_invalid_state_parity(self):
        s=empty(); s["tasks"]=[task("A"),task("B",depends=["A"])]
        ops=[operation(context("draft","draft")), operation(context("v1","adopted",["draft"])),
             operation(context("proposal","candidate",["v1"])), operation(context("incomplete","adopted",["proposal"])),
             operation(context("v2","adopted",["v1","proposal"])), operation(context("gone","revoked",["v2"])),
             operation(context("invalid","adopted",["missing"]))]
        program="""
import {applyOperation, verifyState} from './worker/records.mjs';
let input=''; for await(const c of process.stdin) input+=c;
const f=JSON.parse(input); let s=f.base; const out=[];
for(const op of f.ops){try{s=applyOperation(s,op);out.push(s)}catch(e){out.push(null)}}
for (const bad of f.bad) {try {verifyState(bad);out.push(true)} catch(e){out.push(false)}}
console.log(JSON.stringify(out));
"""
        expected=[];state=s
        for op in ops:
            try:
                state=registry.apply_operation(state,op);expected.append(state)
            except ValueError: expected.append(None)
        variants=[]
        for kwargs in ({"claim_id":"orphan"},{"status":"in_progress","claim_id":"claim","owner":"fixture"},
                       {"status":"done","receipt":"proof"},{"blocker":None},{"receipt":123}):
            bad=copy.deepcopy(s);bad["tasks"][1].update(kwargs); variants.append(bad)
        expected += [False]*len(variants)
        run=subprocess.run(["node","--input-type=module","-e",program],cwd=ROOT,
                           input=json.dumps(dict(base=s,ops=ops,bad=variants)),text=True,capture_output=True)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(json.loads(run.stdout),expected)
