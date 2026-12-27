import concurrent.futures
import importlib.util
from pathlib import Path
import sqlite3
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("inbox",ROOT/"tools/inbox.py")
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
STAMP="2026-06-06T10:00:00+00:00"

class InboxTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db=Path(self.folder.name)/"inbox.sqlite"
        q.init(self.db)
        self.msg={"id":"M-1","sender":"a","recipient":"b","kind":"note","time":STAMP,"task":"T-002","body":"Check draft only"}
        self.ack={"id":"R-1","message_id":"M-1","actor":"b","kind":"acknowledged","time":STAMP,"evidence":"Read M-1 and checked task scope"}
        self.action=dict(self.ack,id="R-2",kind="action_reported",evidence="H-002; draft reread, no send")

    def test_notes_and_wake_intents_never_dispatch(self):
        self.assertFalse(q.post(self.db,self.msg)["wake_dispatched"])
        self.assertFalse(q.post(self.db,dict(self.msg,id="M-2",kind="directed_wake_intent"))["wake_dispatched"])
        self.assertEqual(len(q.inbox(self.db,"b")["messages"]),2)
        self.assertEqual(q.inbox(self.db,"c")["messages"],[])
        self.assertEqual(q.inbox(self.db,"b")["messages"][0]["receipts"],[])

    def test_receipt_admission_and_reopen(self):
        q.post(self.db,self.msg)
        with self.assertRaises(ValueError): q.receipt(self.db,self.action)
        with self.assertRaises(ValueError): q.receipt(self.db,dict(self.ack,actor="c"))
        self.assertTrue(q.receipt(self.db,self.ack)["readback"])
        self.assertEqual(q.receipt(self.db,self.ack)["status"],"already_present")
        self.assertFalse(q.receipt(self.db,self.action)["authority_changed"])
        self.assertEqual(q.inbox(self.db,"b")["messages"][0]["receipts"],[self.ack,self.action])
        with self.assertRaises(ValueError): q.receipt(self.db,dict(self.action,evidence="different"))
        with self.assertRaises(ValueError): q.receipt(self.db,dict(self.action,id="R-3"))

    def test_competing_writers_and_history(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            statuses=sorted(pool.map(lambda _:q.post(self.db,self.msg)["status"],range(2)))
        self.assertEqual(statuses,["already_present","stored"])
        with self.assertRaises(ValueError): q.post(self.db,dict(self.msg,body="different"))
        with q.connect(self.db) as conn:
            with self.assertRaises(sqlite3.IntegrityError): conn.execute("DELETE FROM messages")
        self.assertEqual(len(q.inbox(self.db,"b")["messages"]),1)
        with self.assertRaises(FileExistsError): q.init(self.db)

if __name__=="__main__": unittest.main()
