"""Cross-implementation semantic parity for the common portable operation contract."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import registry as r

@unittest.skipUnless(shutil.which("node"),"Node runtime unavailable; Worker reducer parity unrun")
class WorkerParityTests(unittest.TestCase):
    def test_common_operations_and_rejections(self):
        base=dict(schema_version="0.1",workspace="Fictional",tasks=[],handoffs=[],decisions=[],context=[],extra={"retain":True})
        timestamp="2026-01-01T12:00:00Z"
        def op(id,kind,task=None,rev=None,claim=None,data=None,actor="writer-a"):
            return dict(op_id=id,kind=kind,actor=actor,time=timestamp,task=task,expected_revision=rev,claim_id=claim,data=data or {})
        def make(id,deps):
            return op("make-"+id,"create",id,data=dict(outcome="Fictional",done_when="Receipt",next="Draft",depends_on=deps))
        def h(id):
            return {"handoff":dict(id="H-"+id,time=timestamp,verified="Checked",evidence="Synthetic",open="Review later",next="Review",authority="Draft only")}
        binding=dict(task="T-B",prior_owner="writer-b",claim_id="claim-b",expected_revision=2,authorized_actor="admin")
        recovery=dict(id="D-Recover",time=timestamp,owner_words="Release this exact claim",scope="T-B",status="adopted",recovery=binding)
        operations=[
            make("T-A",[]),make("T-B",["T-A"]),
            op("early","claim","T-B",0),
            op("claim-a","claim","T-A",0),
            op("wrong","progress","T-A",1,"claim-a",h("wrong"),"writer-b"),
            op("progress-a","progress","T-A",1,"claim-a",h("progress")),
            op("release-a","release","T-A",2,"claim-a",h("release")),
            op("claim-a2","claim","T-A",3),
            op("blocked-a","block","T-A",4,"claim-a2",h("block")),
            op("unblock-a","unblock","T-A",5,data={"reason":"Resolved","next":"Review"}),
            op("claim-a3","claim","T-A",6),
            op("done-a","complete","T-A",7,"claim-a3",h("done")),
            op("dep-b","dependencies","T-B",0,data={"depends_on":["T-A"]}),
            op("claim-b","claim","T-B",1,actor="writer-b"),
            op("decision","decision",data=dict(id="D-1",time=timestamp,owner_words="Draft only",scope="T-B",status="adopted")),
            op("context","context",data=dict(id="C-1",path="START-HERE.md",purpose="Read rules",read_when="start",version="1")),
            op("no-auth","recover_claim","T-B",2,"claim-b",{"decision_id":"D-Recover",**h("no-auth")},"admin"),
            op("auth","decision",data=recovery,actor="admin"),
            op("wrong-recover","recover_claim","T-B",2,"claim-b",{"decision_id":"D-Recover",**h("wrong-recover")},"other"),
            op("recover","recover_claim","T-B",2,"claim-b",{"decision_id":"D-Recover",**h("recover")},"admin"),
            op("stale-old","progress","T-B",3,"claim-b",h("old"),"writer-b"),
            op("new-claim","claim","T-B",3,actor="writer-c"),
            op("new-auth","decision",data=dict(recovery,id="D-new",recovery=dict(binding,prior_owner="writer-c",claim_id="new-claim",expected_revision=4)),actor="admin"),
            op("proposal","decision",data=dict(id="D-proposal",time=timestamp,owner_words="Withdraw",scope="T-B",status="proposed",supersedes="D-new"),actor="admin"),
            op("adopt","decision",data=dict(id="D-adopt",time=timestamp,owner_words="Withdraw",scope="T-B",status="adopted",supersedes="D-proposal"),actor="admin"),
            op("withdrawn-recovery","recover_claim","T-B",4,"new-claim",{"decision_id":"D-new",**h("withdrawn")},"admin"),

        ]
        expected=[]; state=base
        for operation in operations:
            try:
                state=r.apply_operation(state,operation)
                expected.append({"accepted":True,"state":state})
            except ValueError:
                expected.append({"accepted":False})
        program="""
import {applyOperation} from './worker/records.mjs';
let input=''; for await(const c of process.stdin) input+=c;
const fixture=JSON.parse(input); let state=fixture.base; const out=[];
for(const operation of fixture.operations) {
  try {state=applyOperation(state,operation);out.push({accepted:true,state});}
  catch(e){out.push({accepted:false});}
}
console.log(JSON.stringify(out));
"""
        out=subprocess.run(["node","--input-type=module","-e",program],cwd=ROOT,
                           input=json.dumps(dict(base=base,operations=operations)),text=True,capture_output=True)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(json.loads(out.stdout),expected)
        self.assertEqual(sum(x["accepted"] for x in expected),20)
