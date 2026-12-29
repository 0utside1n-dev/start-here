import copy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import registry as r
import workspace as w

TIME = "2026-01-01T12:00:00Z"

def op(oid, kind, task=None, rev=None, claim=None, data=None, actor="session-a"):
    return {"op_id": oid, "actor": actor, "time": TIME, "kind": kind, "task": task,
            "expected_revision": rev, "claim_id": claim, "data": data or {}}

def create(task, depends=()):
    return op("create-" + task, "create", task, data={
        "outcome": "Produce synthetic work", "done_when": "Verify synthetic evidence",
        "next": "Draft", "depends_on": list(depends)})

def handoff(label):
    return {"handoff": {"id": "handoff-" + label, "time": TIME, "verified": "Checked draft",
                        "evidence": "private sample receipt", "open": "none", "next": "Review",
                        "authority": "draft only"}}

class RegistryFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "work"
        w.generate(self.workspace, "Synthetic workspace", True, route="repo")
        self.assertFalse((self.workspace / "records.json").exists())

    def put(self, operation):
        return r.append_local(self.workspace, operation, True)

    def state(self):
        return r.replay(self.workspace)[0]

class RegistryTests(RegistryFixture):
    def test_plan_and_readback(self):
        self.assertEqual(w.plan("registry.repo", "claim")["required_order"], ["workspace.core", "registry.repo"])
        self.assertNotIn("connector.composio", w.plan("registry.repo", "claim")["required_order"])
        self.assertNotIn("connector.google", w.plan("registry.repo", "claim")["required_order"])
        self.assertIn("recipes/composio.md", w.plan("connector.composio", "connect")["read_for_action"])
        self.assertIn("playbooks/decisions.md", w.plan("connector.composio", "connect",
                         dict(w.read_json(ROOT / "templates/profile.json"), selected=["workspace.core"]))["read_for_action"])
        self.assertFalse(r.append_local(self.workspace, create("T-A"))["applied"])
        self.assertEqual(r.replay(self.workspace)[1], {})
        self.assertTrue(self.put(create("T-A"))["applied"])
        self.assertTrue(self.put(create("T-A"))["already_present"])
        changed = create("T-A"); changed["data"]["outcome"] = "changed"
        with self.assertRaisesRegex(ValueError, "reused"):
            self.put(changed)

    def test_reject_residual_blocker(self):
        self.put(create("T-A"))
        state = self.state()
        state["tasks"][0]["blocker"] = "cannot proceed"
        with self.assertRaisesRegex(ValueError,"blocker"):
            r.verify_state(state)

    def test_connector_plan_and_readback(self):
        op1,op2=create("T-A"),create("T-B")
        first=r.connector_plan(self.workspace,op1,"a"*40,"b"*40)
        self.assertEqual(first["status"],"planned")
        self.assertEqual(first["tree_entries"][0]["path"],"registry/events/00000001-create-T-A.json")
        self.assertEqual(r.connector_verify(self.workspace,first)["status"],"not_present")
        self.put(op2)
        retry=r.connector_plan(self.workspace,op1,"c"*40,"d"*40)
        self.assertNotEqual(first["event"],retry["event"])
        self.put(op1)
        self.assertEqual(r.connector_verify(self.workspace,first)["status"],"verified")
        self.assertEqual(r.connector_plan(self.workspace,op1,"e"*40,"f"*40)["tree_entries"],[])
        # Exact old-event bytes cannot silently change, even if replay still validates.
        first_event=self.workspace/"registry/events/00000001-create-T-B.json"
        first_event.write_text(json.dumps(r.read(first_event)))
        with self.assertRaisesRegex(ValueError,"history changed"):
            r.connector_verify(self.workspace,retry)

    def test_claim_progress_dependencies_and_export(self):
        self.put(create("T-A"))
        self.put(create("T-B", ["T-A"]))
        with self.assertRaisesRegex(ValueError, "Dependency"):
            self.put(op("claim-b", "claim", "T-B", 0))
        with self.assertRaises(ValueError):
            self.put(op("cycle", "dependencies", "T-A", 0, data={"depends_on": ["T-B"]}))
        self.put(op("claim-a", "claim", "T-A", 0))
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.put(op("other-claim", "claim", "T-A", 0, actor="session-b"))
        with self.assertRaisesRegex(ValueError, "claim"):
            self.put(op("wrong-owner", "progress", "T-A", 1, "claim-a", handoff("wrong"), "session-b"))
        self.put(op("progress-a", "progress", "T-A", 1, "claim-a", handoff("progress")))
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.put(op("stale-progress", "progress", "T-A", 1, "claim-a", handoff("stale")))
        self.put(op("done-a", "complete", "T-A", 2, "claim-a", handoff("done")))
        self.assertEqual(w.verify_records(self.state())["ready"], ["T-B"])
        self.put(op("claim-b", "claim", "T-B", 0, actor="session-b"))
        self.put(op("release-b", "release", "T-B", 1, "claim-b", handoff("release"), "session-b"))
        self.put(op("reclaim-b", "claim", "T-B", 2, actor="session-b"))
        with self.assertRaisesRegex(ValueError, "claim"):
            self.put(op("old-claim", "progress", "T-B", 3, "claim-b", handoff("old"), "session-b"))
        self.put(op("block-b", "block", "T-B", 3, "reclaim-b", handoff("block"), "session-b"))
        self.put(op("unblock-b", "unblock", "T-B", 4, data={"reason": "Verified blocker resolved", "next": "Resume"}))
        self.assertEqual(w.verify_records(self.state())["ready"], ["T-B"])
        self.assertEqual(len(self.state()["handoffs"]), 4)

    def test_decision_context_and_sqlite_rebuild(self):
        self.put(create("T-A")); self.put(create("T-B", ["T-A"]))
        self.put(op("decision-one", "decision", data={"id":"D-A","time":TIME,"owner_words":"Draft only",
                    "scope":"T-A","status":"adopted"}))
        self.put(op("context-one", "context", data={"id":"C-A","path":"START-HERE.md",
                    "purpose":"Private rules","read_when":"start","version":"1"}))
        self.put(op("context-two", "context", data={"id":"C-B","path":"START-HERE.md",
                    "purpose":"Private rules","read_when":"start","version":"2","supersedes":"C-A"}))
        first, second = self.root/"first.sqlite", self.root/"second.sqlite"
        self.assertEqual(r.project_sqlite(self.workspace, first)["tip"],
                         r.project_sqlite(self.workspace, second)["tip"])
        for dest in (first, second):
            db = sqlite3.connect(dest)
            try:
                self.assertEqual(db.execute("SELECT id FROM ready").fetchall(), [("T-A",)])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM records").fetchone(), (5,))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM operations").fetchone(), (5,))
            finally:
                db.close()
        with self.assertRaisesRegex(ValueError,"already exists"):
            r.project_sqlite(self.workspace, first)

    def test_corrupted_history_fails_replay(self):
        self.put(create("T-A")); self.put(create("T-B"))
        path = sorted((self.workspace/"registry/events").glob("*.json"))[0]
        modified = r.read(path); modified["operation"]["data"]["outcome"] = "tampered"
        path.write_bytes(r.encoded(modified))
        with self.assertRaisesRegex(ValueError, "Broken event sequence"):
            self.state()

    def test_fresh_process_from_generated_workspace(self):
        self.put(create("T-A"))
        output = subprocess.check_output([sys.executable, ".start-here/registry.py", "export", "."],
                                         cwd=self.workspace, text=True)
        self.assertEqual(json.loads(output), self.state())
        self.assertTrue((self.workspace/".start-here/docs/git-registry.md").is_file())

    def test_recovery_requires_adopted_exact_claim_and_records_actual_actor(self):
        self.put(create("T-A"))
        self.put(op("claim-lost","claim","T-A",0,actor="lost-holder"))
        binding = {"task":"T-A","prior_owner":"lost-holder","claim_id":"claim-lost",
                   "expected_revision":1,"authorized_actor":"administrator"}
        decision = {"id":"D-Recovery","time":TIME,"owner_words":"Release this exact lost claim",
                    "scope":"T-A","status":"adopted","recovery":binding}
        recovery = op("recover-lost","recover_claim","T-A",1,"claim-lost",
                      {"decision_id":"D-Recovery",**handoff("recovery")},actor="administrator")
        with self.assertRaisesRegex(ValueError,"not found"):
            self.put(recovery)
        with self.assertRaisesRegex(ValueError,"exact active claim"):
            self.put(op("bad-decision","decision",data={**decision,"recovery":{**binding,"prior_owner":"wrong"}}))
        self.put(op("recovery-decision","decision",data=decision,actor="administrator"))
        with self.assertRaisesRegex(ValueError,"exact active claim and actor"):
            self.put({**recovery,"actor":"another-administrator"})
        with self.assertRaisesRegex(ValueError,"stale claim"):
            self.put({**recovery,"claim_id":"different"})
        self.put(recovery)
        state = self.state()
        self.assertEqual(state["tasks"][0]["status"],"not_started")
        self.assertEqual(state["tasks"][0]["revision"],2)
        self.assertEqual(state["handoffs"][-1]["actor"],"administrator")
        self.assertEqual(state["handoffs"][-1]["recovery"],{**binding,"decision_id":"D-Recovery"})
        self.assertTrue(self.put(recovery)["already_present"])
        with self.assertRaisesRegex(ValueError,"stale claim"):
            self.put(op("old-progress","progress","T-A",2,"claim-lost",handoff("late"),actor="lost-holder"))
        self.put(op("successor-claim","claim","T-A",2,actor="successor"))
        with self.assertRaisesRegex(ValueError,"stale claim"):
            self.put(op("old-complete","complete","T-A",3,"claim-lost",handoff("late-complete"),actor="lost-holder"))
        self.assertEqual(self.state()["tasks"][0]["owner"],"successor")

    def test_recovery_superseded_or_stale_decision_denied(self):
        self.put(create("T-A")); self.put(op("claim-a","claim","T-A",0))
        binding = {"task":"T-A","prior_owner":"session-a","claim_id":"claim-a","expected_revision":1,"authorized_actor":"administrator"}
        decision = {"id":"D-1","time":TIME,"owner_words":"Release exact claim","scope":"T-A","status":"adopted","recovery":binding}
        self.put(op("auth","decision",data=decision,actor="administrator"))
        self.put(op("deny","decision",data={"id":"D-2","time":TIME,"owner_words":"Withdraw recovery","scope":"T-A",
                    "status":"superseded","supersedes":"D-1"},actor="administrator"))
        with self.assertRaisesRegex(ValueError,"superseded"):
            self.put(op("recover","recover_claim","T-A",1,"claim-a",{"decision_id":"D-1",**handoff("recover")},actor="administrator"))
        self.put(op("auth2","decision",data={**decision,"id":"D-3"},actor="administrator"))
        self.put(op("holder-progress","progress","T-A",1,"claim-a",handoff("still-active")))
        with self.assertRaisesRegex(ValueError,"exact active claim"):
            self.put(op("recover-stale","recover_claim","T-A",2,"claim-a",{"decision_id":"D-3",**handoff("stale")},actor="administrator"))
        self.assertEqual(self.state()["tasks"][0]["owner"],"session-a")

    def test_recovery_adopted_proposal_chain_withdraws_grant(self):
        self.put(create("T-A")); self.put(op("claim-a","claim","T-A",0))
        binding = dict(task="T-A",prior_owner="session-a",claim_id="claim-a",expected_revision=1,authorized_actor="admin")
        def decision(id,status,**extra):
            return op("record-"+id,"decision",data=dict(id=id,time=TIME,owner_words="Synthetic decision",scope="T-A",status=status,**extra),actor="admin")
        self.put(decision("D-grant","adopted",recovery=binding))
        self.put(decision("D-proposal","proposed",supersedes="D-grant"))
        self.put(decision("D-decline","declined",supersedes="D-proposal"))
        recovery=op("recover","recover_claim","T-A",1,"claim-a",dict(decision_id="D-grant",**handoff("recover")),"admin")
        self.assertFalse(r.append_local(self.workspace,recovery,False)["applied"])
        self.put(decision("D-proposal2","proposed",supersedes="D-grant"))
        self.put(decision("D-adoption","adopted",supersedes="D-proposal2"))
        with self.assertRaisesRegex(ValueError,"superseded"): self.put(recovery)

    def test_invalid_time_and_data(self):
        invalid = create("T-A"); invalid["time"]="yesterday"
        with self.assertRaises(ValueError): self.put(invalid)
        invalid = create("T-A"); invalid["data"]["owner"]="fake"
        with self.assertRaises(ValueError): self.put(invalid)

class GitPublicationTests(RegistryFixture):
    def setUp(self):
        super().setUp()
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"GIT_AUTHOR_NAME":"Synthetic Tester","GIT_AUTHOR_EMAIL":"synthetic@invalid",
                                "GIT_COMMITTER_NAME":"Synthetic Tester","GIT_COMMITTER_EMAIL":"synthetic@invalid"}).start()
        self.remote = self.root/"private.git"
        r.git(self.root,"init","--bare",str(self.remote))
        r.git(self.workspace,"init","-b","main")
        r.git(self.workspace,"add",".")
        r.git(self.workspace,"commit","-m","Initialize synthetic private workspace")
        r.git(self.workspace,"push",str(self.remote),"main")
        self.remote_url=str(self.remote)

    def publish(self, operation):
        return r.publish(self.remote_url, "main", operation, True)

    def read_remote(self):
        path=Path(tempfile.mkdtemp(dir=self.root))/"clone"
        r.git(self.root,"clone","--branch","main","--",self.remote_url,str(path))
        return r.replay(path)

    def race(self, operations):
        # Each writer gets a disposable clone; synchronize their first actual pushes.
        original=r.git; barrier=threading.Barrier(2,timeout=10); thread_state=threading.local()
        def synchronized(root,*args,**kw):
            if args[0] == "push" and not getattr(thread_state,"pushed",False):
                thread_state.pushed=True
                barrier.wait()
            return original(root,*args,**kw)
        def send(operation):
            try: return self.publish(operation)
            except ValueError as e: return str(e)
        with patch.object(r,"git",side_effect=synchronized), ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(send,operations))

    def test_concurrent_independent_updates_survive(self):
        results=self.race([create("T-A"),create("T-B")])
        self.assertTrue(all(isinstance(x,dict) and x["status"]=="verified" for x in results),results)
        state,seen,_=self.read_remote()
        self.assertEqual({t["id"] for t in state["tasks"]},{"T-A","T-B"})
        self.assertEqual(len(seen),2)
        self.assertTrue(self.publish(create("T-A"))["already_present"])

    def test_concurrent_same_task_claim_one_wins(self):
        self.publish(create("T-A"))
        results=self.race([op("claim-a","claim","T-A",0),op("claim-b","claim","T-A",0,actor="session-b")])
        self.assertEqual(sum(isinstance(x,dict) for x in results),1,results)
        self.assertTrue(any(isinstance(x,str) and "Stale task revision" in x for x in results),results)
        state,seen,_=self.read_remote()
        self.assertIn(state["tasks"][0]["owner"],{"session-a","session-b"})
        self.assertEqual(len(seen),2)

    def test_uncertain_push_is_read_back_not_duplicated(self):
        original=r.git
        def reply_lost(root,*args,**kw):
            result=original(root,*args,**kw)
            if args[0]=="push":
                return subprocess.CompletedProcess(args,1,"","simulated lost response")
            return result
        with patch.object(r,"git",side_effect=reply_lost):
            self.assertEqual(self.publish(create("T-A"))["status"],"verified")
        self.assertEqual(len(self.read_remote()[1]),1)
        self.assertTrue(self.publish(create("T-A"))["already_present"])

    def test_persisted_anchor_allows_fast_forward_rejects_coherent_rewrite(self):
        first = self.publish(create("T-A"))
        path = self.root / "trusted-anchor.json"
        r.save_anchor(path, first["anchor"])
        self.assertEqual(r.read(path), first["anchor"])
        with self.assertRaises(FileExistsError):
            r.save_anchor(path, first["anchor"])
        # Independent legitimate writer extends remote; new publication accepts the pinned older ancestor.
        self.publish(create("T-B"))
        third = r.publish(self.remote_url,"main",create("T-C"),True,anchor=r.read(path))
        self.assertTrue(third["prior_anchor_checked"])
        self.assertEqual(len(third["anchor"]["history"]["events"]),3)
        # Coherent, valid replacement history in the local synthetic remote; no real destination harmed.
        clone = Path(tempfile.mkdtemp(dir=self.root))/"rewrite"
        r.git(self.root,"clone","--branch","main","--",self.remote_url,str(clone))
        r.git(clone,"reset","--hard","HEAD~3")
        r.append_local(clone,create("T-Replacement"),True)
        r.git(clone,"add","registry/events")
        r.git(clone,"commit","-m","Synthetic rewritten history")
        r.git(clone,"push","--force","origin","main")
        self.assertEqual([x["id"] for x in self.read_remote()[0]["tasks"]],["T-Replacement"])
        with self.assertRaisesRegex(ValueError,"moved backward or diverged"):
            r.publish(self.remote_url,"main",create("T-D"),True,anchor=r.read(path))
        self.assertEqual(len(self.read_remote()[1]),1)

    def test_persisted_anchor_refuses_changed_history_even_on_descendant(self):
        first = self.publish(create("T-A"))
        clone = Path(tempfile.mkdtemp(dir=self.root))/"rewrite"
        r.git(self.root,"clone","--branch","main","--",self.remote_url,str(clone))
        for event in (clone/"registry/events").glob("*.json"):
            event.unlink()
        r.append_local(clone,create("T-Replacement"),True)
        r.git(clone,"add","-A","registry/events")
        r.git(clone,"commit","-m","Synthetic rewrite of prefix")
        r.git(clone,"push","origin","main")
        with self.assertRaisesRegex(ValueError,"Published registry history changed"):
            r.publish(self.remote_url,"main",create("T-B"),True,anchor=first["anchor"])
        self.assertEqual(len(self.read_remote()[1]),1)
        with self.assertRaisesRegex(ValueError,"different destination"):
            r.publish(self.remote_url,"main",create("T-B"),True,anchor={**first["anchor"],"branch":"other"})

    def test_private_confirmation_required(self):
        with self.assertRaisesRegex(ValueError,"private"):
            r.publish(self.remote_url,"main",create("T-A"))

if __name__=="__main__":
    unittest.main()
