"""Isolated migration rehearsal; no connected store or actual authority is changed."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import unittest
import zipfile

from test_registry import RegistryFixture, create, op, handoff, TIME, ROOT, r, w
import sheets_registry as sheets


class MigrationTests(RegistryFixture):
    def setup_source(self):
        base=self.workspace/"registry/base.json"
        data=r.read(base)
        data["custom"]={"nested":[None,False,{"retain":"✓"}]}
        base.write_bytes(r.encoded(data))
        self.put(create("T-A"))
        self.put(create("T-B", ["T-A"]))
        self.put(op("claim-a","claim","T-A",0))
        self.put(op("done-a","complete","T-A",1,"claim-a",handoff("done")))
        self.put(op("claim-b","claim","T-B",0,actor="missing-holder"))
        binding=dict(task="T-B",prior_owner="missing-holder",claim_id="claim-b",expected_revision=1,authorized_actor="recovery-admin")
        self.put(op("authorization","decision",data=dict(id="D-recovery",time=TIME,owner_words="Release this exact claim",
                    scope="T-B",status="adopted",recovery=binding),actor="recovery-admin"))
        with self.assertRaisesRegex(ValueError,"active claims"):
            w.migration_plan(self.state(),b"archive","git","source","revision","sheets","target")
        self.put(op("recover-b","recover_claim","T-B",1,"claim-b",dict(decision_id="D-recovery",**handoff("recover")),"recovery-admin"))
        self.put(op("context-one","context",data=dict(id="C-one",path="START-HERE.md",purpose="Discover",
                    version="1",read_when=["session_start","migrate"],status="adopted")))
        source,events,revision=r.replay(self.workspace)
        archive=self.root/"source.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for path in sorted((self.workspace/"registry").rglob("*.json")):
                z.write(path,path.relative_to(self.workspace))
        restored=self.root/"isolated-restore"
        with zipfile.ZipFile(archive) as z:
            z.extractall(restored)
        restored_state, restored_events, restored_revision=r.replay(restored)
        self.assertEqual((restored_state,restored_events,restored_revision),(source,events,revision))
        return source,restored_state,revision,archive

    def sheet_rows(self,candidate):
        rows=sheets.source_rows(candidate,20)
        tasks={t["id"]:t for t in candidate["tasks"]}
        ready=w.verify_records(candidate)["ready"]
        for row in rows["Dependencies"][1:]:
            row[2]="done" if tasks[row[1]]["status"]=="done" else "waiting"
        rows["Ready"] += [[t["id"],"ready" if t["id"] in ready else "not_ready"] for t in candidate["tasks"]]
        return rows

    def sheet_roundtrip(self,candidate):
        return sheets.export(self.sheet_rows(candidate),20)

    def test_git_archive_to_sheets_and_reverse_git_restore(self):
        source,restored,revision,archive=self.setup_source()
        plan=w.migration_plan(source,archive.read_bytes(),"git","source",revision,"sheets","isolated-sheet")
        target=self.sheet_roundtrip(plan["target_records"])
        def verify(**override):
            args=dict(plan=plan,current_source=source,restored_source=restored,archive=archive.read_bytes(),
                      target_snapshot=target,source_ref="source",source_revision=revision,target_ref="isolated-sheet",
                      target_import_revision="initial-sheet-version",target_revision="initial-sheet-version")
            return w.migration_verify(**(args|override))
        self.assertTrue(verify()["verified"])
        self.assertEqual(target["tasks"][1]["revision"],2)
        self.assertEqual(target["handoffs"][-1]["recovery"]["prior_owner"],"missing-holder")
        self.assertEqual(target["custom"],source["custom"])
        altered=copy.deepcopy(target); altered["custom"]["nested"]=[]
        for override in ({"target_snapshot":altered},{"archive":b"other"},{"source_revision":"changed"},
                         {"target_ref":"wrong"},{"target_revision":"changed-even-if-snapshot-same"},
                         {"restored_source":altered},{"current_source":dict(source,unknown=True)}):
            with self.subTest(override=override), self.assertRaises(ValueError): verify(**override)
        # A subsequent target write requires a new reverse migration, not restoration of stale source.
        advanced=copy.deepcopy(target)
        advanced["tasks"][1]["next"]="New work after cutover"
        with self.assertRaises(ValueError): verify(target_snapshot=advanced,target_revision="new-sheet-version")
        reverse_archive=json.dumps(self.sheet_rows(advanced)).encode()
        reverse=w.migration_plan(advanced,reverse_archive,"sheets","isolated-sheet","new-sheet-version","git","new-git")
        fresh=self.root/"new-git"
        w.generate(fresh,"Synthetic workspace",True,route="repo")
        (fresh/"registry/base.json").write_bytes(r.encoded(reverse["target_records"]))
        exported=r.replay(fresh)[0]
        self.assertEqual(exported["tasks"][1]["next"],"New work after cutover")
        restored_sheet=sheets.export(json.loads(reverse_archive),20)
        self.assertTrue(w.migration_verify(reverse,advanced,restored_sheet,reverse_archive,exported,
            source_ref="isolated-sheet",source_revision="new-sheet-version",target_ref="new-git",
            target_import_revision="base",target_revision="base")["verified"])
        self.assertEqual(r.replay(self.workspace)[0],source)

    def test_cli_from_installed_copy_and_strict_input(self):
        source,restored,revision,archive=self.setup_source()
        for name,data in (("source",source),("restore",restored)):
            (self.root/(name+".json")).write_bytes(r.encoded(data))
        cli=self.workspace/".start-here/workspace.py"
        args=["--source-ref","source","--source-revision",revision,"--target-ref","isolated-files"]
        cmd=["python3",str(cli)]
        run=subprocess.run(cmd+["migration-plan",str(self.root/"source.json"),str(archive),"--source-backend","git","--target-backend","files"]+args,
                           text=True,capture_output=True,check=True)
        plan=json.loads(run.stdout)
        (self.root/"plan.json").write_text(run.stdout)
        (self.root/"target.json").write_bytes(r.encoded(plan["target_records"]))
        verify=cmd+["migration-verify",str(self.root/"plan.json"),str(self.root/"source.json"),str(self.root/"restore.json"),
                    str(archive),str(self.root/"target.json")]+args+["--target-import-revision","base","--target-revision","base"]
        self.assertTrue(json.loads(subprocess.run(verify,text=True,capture_output=True,check=True).stdout)["verified"])
        (self.root/"target.json").write_text('{"duplicate":1,"duplicate":2}')
        self.assertNotEqual(subprocess.run(verify,text=True,capture_output=True).returncode,0)

    @unittest.skipUnless(shutil.which("node"),"Node runtime unavailable")
    def test_git_to_worker_sql_and_history_readback(self):
        source,restored,revision,archive=self.setup_source()
        plan=w.migration_plan(source,archive.read_bytes(),"git","source",revision,"worker","isolated-worker")
        # Actual Worker normalizer and history verifier, actual SQLite base INSERT and independent readback.
        program="""
import {normalizeBase,canonical} from './worker/records.mjs';
import {verifyHistory} from './worker/verify-history.mjs';
import {BASE_SQL} from './worker/sql.mjs';
import {readFileSync} from 'node:fs';
const {DatabaseSync}=await import('node:sqlite');
let input='';for await(const c of process.stdin) input+=c;
const db=new DatabaseSync(':memory:');
db.exec(readFileSync('worker/migrations/0001_registry.sql','utf8'));
const normalized=normalizeBase(JSON.parse(input));
db.prepare(BASE_SQL).run(canonical(normalized));
const rows=db.prepare('SELECT * FROM registry_events ORDER BY sequence').all().map(r=>({...r,operation:JSON.parse(r.operation),state:JSON.parse(r.state)}));
const verified=verifyHistory(rows,{sequence:0,state:normalized});
console.log(JSON.stringify(verified.state));db.close();
"""
        probe=subprocess.run(["node","-e","import('node:sqlite')"],capture_output=True)
        if probe.returncode: self.skipTest("node:sqlite unavailable")
        result=subprocess.run(["node","--input-type=module","-e",program],cwd=ROOT,input=json.dumps(source),
                              text=True,capture_output=True,check=True)
        target=json.loads(result.stdout)
        self.assertTrue(w.migration_verify(plan,source,restored,archive.read_bytes(),target,
            source_ref="source",source_revision=revision,target_ref="isolated-worker",
            target_import_revision="0",target_revision="0")["verified"])
