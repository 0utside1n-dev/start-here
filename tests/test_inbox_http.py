"""Loopback transport checks using the existing SQLite inbox contract."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import inbox
import inbox_http

TIME = "2026-01-01T12:00:00Z"
CLIENT = """
import json, sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
a=json.load(sys.stdin)
r=Request(a["url"],data=json.dumps(a["data"]).encode() if a["data"] is not None else None,
headers={"Authorization":"Bearer "+a["token"],"Content-Type":"application/json"})
try:
 with urlopen(r,timeout=5) as x: print(json.dumps([x.status,json.load(x)]))
except HTTPError as x:
 print(json.dumps([x.code,json.load(x)]))
"""

class TestAuthenticatedInbox(unittest.TestCase):
    def test_transport_scope_recipient_effect_retry_and_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db, auth = root/"ledger.db", root/"auth.json"
            inbox.init(db)
            token = {a: secrets.token_urlsafe(32) for a in ("sender","receiver","other","reader")}
            def make(a, tasks, send, receipts):
                return {"actor": a, "token_sha256": hashlib.sha256(token[a].encode()).hexdigest(),
                        "tasks": tasks, "send_to": send, "receipts": receipts}
            actors = [make("sender", ["T-1","T-2"], ["receiver","reader"], False),
                      make("receiver", ["T-1"], [], True), make("other", ["T-1"], [], True),
                      make("reader", ["T-1"], [], False)]
            auth.write_text(json.dumps(actors))
            def run(server):
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                return thread
            try:
                server = inbox_http.make_server(db, auth)
            except PermissionError:
                self.skipTest("Loopback bind unavailable")
            thread = run(server)
            def call(a,path,data=None):
                value = {"url": f"http://127.0.0.1:{server.server_port}"+path,
                         "token": token.get(a,"invalid"), "data": data}
                x = subprocess.run([sys.executable,"-c",CLIENT],input=json.dumps(value),
                                   capture_output=True,text=True,check=True,timeout=10)
                return json.loads(x.stdout)
            msg = {"id":"sender:T-1:M-1","sender":"sender","recipient":"receiver","kind":"note",
                   "time":TIME,"task":"T-1","body":"Review fictional draft; no external action"}
            receipt = {"id":"receiver:T-1:R-1","message_id":"sender:T-1:M-1","actor":"receiver",
                       "kind":"acknowledged","time":TIME,"evidence":"Exact message M-1 read"}
            action = {**receipt,"id":"receiver:T-1:R-2","kind":"action_reported","evidence":"Artifact check: fictional text matched"}
            try:
                self.assertEqual(call(None,"/v1/inbox")[0],401)
                self.assertEqual(call("sender","/v1/messages",{**msg,"sender":"receiver"})[0],403)
                self.assertEqual(call("sender","/v1/messages",{**msg,"task":"T-2"})[0],403)
                self.assertEqual(call("sender","/v1/messages",{**msg,"recipient":"other"})[0],403)
                # Reject attempts to probe global IDs in foreign actor/task namespaces,
                # including IDs that do not exist, before touching the ledger.
                self.assertEqual(call("sender","/v1/messages",{**msg,"id":"other:T-1:M-1"})[0],403)
                self.assertEqual(call("sender","/v1/messages",{**msg,"id":"sender:T-2:M-1"})[0],403)
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    pair = [pool.submit(call,"sender","/v1/messages",msg) for _ in range(2)]
                    results = [f.result() for f in pair]
                self.assertEqual(sorted(x[0] for x in results),[200,201])
                self.assertTrue(all(not x[1]["wake_dispatched"] and not x[1]["authority_changed"] for x in results))
                self.assertEqual(call("sender","/v1/messages",{**msg,"body":"different"})[0],409)
                self.assertEqual(call("other","/v1/inbox")[1]["messages"],[])
                self.assertEqual(call("sender","/v1/inbox")[1]["messages"],[])
                self.assertEqual(call("other","/v1/inbox?recipient=receiver")[0],404)
                self.assertEqual(call("other","/v1/receipts",{**receipt,"actor":"other"})[0],403)
                observed = call("receiver","/v1/inbox")[1]
                self.assertEqual(observed["messages"][0]["message"],msg)
                self.assertEqual(observed["messages"][0]["receipts"],[])
                self.assertEqual(call("receiver","/v1/receipts",action)[0],409)
                self.assertEqual(call("receiver","/v1/receipts",{**receipt,"id":"other:T-1:R-1"})[0],403)
                self.assertEqual(call("receiver","/v1/receipts",receipt)[0],201)
                self.assertEqual(call("receiver","/v1/receipts",receipt)[0],200)
                # A real local artifact effect, separate from the message ledger.
                draft = root/"draft.txt"; draft.write_text("fictional text matched")
                effect = subprocess.check_output([sys.executable,"-c","import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text())",str(draft)],text=True).strip()
                self.assertEqual(effect,"fictional text matched")
                self.assertEqual(call("receiver","/v1/receipts",action)[0],201)
                wake = {**msg,"id":"sender:T-1:M-2","kind":"directed_wake_intent"}
                reply = call("sender","/v1/messages",wake)
                self.assertEqual(reply[0],201); self.assertFalse(reply[1]["wake_dispatched"])
                reader_msg = {**msg,"id":"sender:T-1:M-3","recipient":"reader"}
                self.assertEqual(call("sender","/v1/messages",reader_msg)[0],201)
                self.assertEqual(call("reader","/v1/receipts",{**receipt,"message_id":"sender:T-1:M-3","actor":"reader"})[0],403)
                saved = call("receiver","/v1/inbox")[1]
                self.assertEqual(saved["messages"][0]["receipts"],[receipt,action])
                self.assertEqual(saved["messages"][1]["receipts"],[])
                # Scope change and revocation take effect on subsequent independent client calls.
                narrowed = [{**x,"tasks":[]} if x["actor"]=="receiver" else x for x in actors]
                auth.write_text(json.dumps(narrowed))
                self.assertEqual(call("receiver","/v1/inbox")[1]["messages"],[])
                revoked = [{**x,"send_to":["reader"]} if x["actor"]=="sender" else x for x in actors if x["actor"]!="receiver"]
                auth.write_text(json.dumps(revoked))
                self.assertEqual(call("receiver","/v1/inbox")[0],401)
                auth.write_text(json.dumps(actors))
            finally:
                server.shutdown(); server.server_close(); thread.join()
            backup = root/"backup.db"
            shutil.copyfile(db,backup)
            server = inbox_http.make_server(backup,auth); thread = run(server)
            try:
                self.assertEqual(call("receiver","/v1/inbox")[1],saved)
                self.assertEqual(call("receiver","/v1/receipts",action)[0],200)
            finally:
                server.shutdown(); server.server_close(); thread.join()

if __name__ == "__main__":
    unittest.main()
