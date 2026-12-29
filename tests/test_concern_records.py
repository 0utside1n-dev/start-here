"""Optional concerns: no new store, operation kind, permission, or readiness rule."""
import copy
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess

from test_registry import RegistryFixture, create, op, handoff, TIME, ROOT, r, w
import sheets_registry as sheets


def concern(id, root=None, prior="", transition="opened"):
    return dict(id=id, concern=root or id, prior=prior, transition=transition,
                issue="Fictional venue hours missing", evidence="Synthetic listing checked",
                responsible="session-a", next="Confirm hours")


def event(label, rev, detail, task="T-A", claim="claim-a", actor="session-a", kind="progress"):
    return op(label, kind, task, rev, claim, handoff(label) | {"concern": detail}, actor)


class ConcernRecordsTests(RegistryFixture):
    def test_actual_git_append_replay_and_sheets_export(self):
        self.put(create("T-A")); self.put(create("T-B"))
        self.put(op("claim-a", "claim", "T-A", 0))
        self.assertNotIn("concern_events_v1", self.state())
        start = event("p-open", 1, concern("Q-1"))
        self.put(start)
        before = self.state()
        self.assertEqual(w.verify_records(before)["concerns"][0]["status"], "open")
        self.assertEqual(w.verify_records(before)["ready"], ["T-B"])
        self.assertEqual(w.session_plan(before, "T-A", "session-a", "session_start")["concerns"][0]["last_event"], "Q-1")
        self.assertEqual(w.session_plan(before, "T-B", "session-b", "session_start")["concerns"], [])
        invalid = [
            event("stale", 1, concern("Q-2")),
            event("wrong-holder", 2, concern("Q-2"), actor="session-b"),
            event("wrong-claim", 2, concern("Q-2"), claim="wrong"),
            event("approval", 2, concern("Q-2") | {"permission": "grant"}),
            event("not-progress", 2, concern("Q-2"), kind="complete"),
            event("wrong-prior", 2, concern("Q-2", "Q-1", "Q-missing", "resolved")),
            event("same-id", 2, concern("Q-1", "Q-1", "Q-1", "updated")),
        ]
        for bad in invalid:
            with self.subTest(op=bad["op_id"]), self.assertRaises(ValueError):
                self.put(bad)
            self.assertEqual(self.state(), before)
        self.put(event("p-update", 2, concern("Q-updated", "Q-1", "Q-1", "updated")))
        self.put(event("p-close", 3, concern("Q-resolved", "Q-1", "Q-updated", "resolved")))
        state = self.state()
        self.assertEqual(w.verify_records(state)["concerns"][0]["status"], "resolved")
        self.assertEqual(state["tasks"][0]["status"], "in_progress")
        self.assertEqual(state["decisions"], [])
        self.put(event("p-reopen", 4, concern("Q-reopened", "Q-1", "Q-resolved", "reopened")))
        self.put(op("claim-b", "claim", "T-B", 0, actor="session-b"))
        with self.assertRaises(ValueError):
            self.put(event("cross-task", 1, concern("Q-cross", "Q-1", "Q-reopened", "resolved"),
                           task="T-B", claim="claim-b", actor="session-b"))
        state = self.state()
        rows = sheets.source_rows(state, 20)
        rows["Ready"] += [[t["id"],"not_ready"] for t in state["tasks"]]
        self.assertEqual(sheets.export(rows,20),state)
        self.assertEqual(len(state["concern_events_v1"]),4)
        db=self.root/"concerns.sqlite"
        self.assertTrue(r.project_sqlite(self.workspace,db)["verified"])
        with sqlite3.connect(db) as conn:
            stored={eid:json.loads(payload) for eid,payload in conn.execute(
                "SELECT id,payload FROM records WHERE collection=?",("concern_events_v1",))}
        self.assertEqual(stored,{e["id"]:e for e in state["concern_events_v1"]})
        # A portable state-only base import must also project concerns without operations.
        self.put(op("release-a","release","T-A",5,"claim-a",handoff("released-a")))
        self.put(op("release-b","release","T-B",1,"claim-b",handoff("released-b"),"session-b"))
        released=self.state()
        fresh=self.root/"restored"
        w.generate(fresh,"Synthetic restored",True,route="repo")
        (fresh/"registry/base.json").write_bytes(r.encoded(released))
        self.assertEqual(r.replay(fresh)[0],released)
        restored_db=self.root/"restored-concerns.sqlite"
        self.assertEqual(r.project_sqlite(fresh,restored_db)["operations"],0)
        with sqlite3.connect(restored_db) as conn:
            restored={eid:json.loads(payload) for eid,payload in conn.execute(
                "SELECT id,payload FROM records WHERE collection=?",("concern_events_v1",))}
        self.assertEqual(restored,stored)

        self.assertEqual(w.verify_records(state)["concerns"][0]["status"], "open")
        # Invalid imported concern histories fail instead of disappearing.
        corrupted=copy.deepcopy(state)
        corrupted["concern_events_v1"][-1]["prior"]="Q-1"
        with self.assertRaises(ValueError): sheets.source_rows(corrupted,20)

    def test_existing_example_and_python_js_operation_parity(self):
        base=dict(schema_version="0.1",workspace="Synthetic",tasks=[],handoffs=[],decisions=[],context=[])
        operations=[create("T-A"), op("claim-a","claim","T-A",0),
                    event("p1",1,concern("Q-1")),
                    event("bad",2,concern("Q-bad","Q-1","Q-other","resolved")),
                    event("p2",2,concern("Q-res","Q-1","Q-1","resolved")),
                    event("p3",3,concern("Q-re","Q-1","Q-res","reopened")),
                    event("bad-role",4,concern("Q-2"),actor="session-b"),
                    event("bad-data",4,concern("Q-2")|{"task":"T-other"}),
                    event("bad-kind",4,concern("Q-2"),kind="release"),
                    event("bad-date",4,concern("Q-2")) | {"time":"2026-02-30T12:00:00Z"}]
        expected=[]; state=base
        for operation in operations:
            try:
                state=r.apply_operation(state,operation); expected.append({"accepted":True,"state":state})
            except ValueError: expected.append({"accepted":False})
        # The shipped specimen fits the existing contract, using an exactly matching fictional claim.
        fixture=w.read_json(ROOT/"examples/concern-progress.json")
        specimen=r.apply_operation(base,create("T-001"))
        specimen=r.apply_operation(specimen,op("sample-claim","claim","T-001",0,actor="sample-session"))
        self.assertEqual(w.verify_records(r.apply_operation(specimen,fixture))["concerns"][0]["status"],"open")
        if not shutil.which("node"):
            self.skipTest("Node unavailable; optional concern parity unrun")
        script="""
import {applyOperation} from './worker/records.mjs';
let input='';for await(const c of process.stdin) input+=c;
const f=JSON.parse(input);let s=f.base;const out=[];
for(const op of f.operations) {try{s=applyOperation(s,op);out.push({accepted:true,state:s});}catch(e){out.push({accepted:false});}}
console.log(JSON.stringify(out));
"""
        result=subprocess.run(["node","--input-type=module","-e",script],cwd=ROOT,
                              input=json.dumps(dict(base=base,operations=operations)),capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout),expected)
