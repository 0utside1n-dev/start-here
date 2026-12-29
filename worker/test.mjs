import test from "node:test";
import assert from "node:assert/strict";
import { webcrypto, timingSafeEqual } from "node:crypto";
import { readFileSync } from "node:fs";
globalThis.crypto ??= webcrypto;
// Cloudflare-specific Web Crypto extension; Node tests use the native constant-time equivalent.
if (!crypto.subtle.timingSafeEqual) Object.defineProperty(crypto.subtle,"timingSafeEqual",{value:(a,b)=>timingSafeEqual(a,b)});
import sourceWorker from "./worker.mjs";
import packagedWorker from "./package/worker.mjs";
import { applyOperation, normalizeBase, canonical } from "./records.mjs";
import { verifyHistory } from "./verify-history.mjs";
import { BASE_SQL, APPEND_SQL, TIP_SQL, RECEIPT_SQL, EVENT_SQL } from "./sql.mjs";

const stamp="2026-01-01T12:00:00Z";
const empty=()=>({schema_version:"0.1",workspace:"Synthetic registry",tasks:[],handoffs:[],decisions:[],context:[],extra:{retained:true}});
const operation=(kind,task,expected_revision,claim_id,data,op_id,actor="writer-one")=>({kind,task,expected_revision,claim_id,data,op_id,actor,time:stamp});
const create=(id,deps=[])=>operation("create",id,null,null,{outcome:"A synthetic task",done_when:"Receipt exists",next:"Check result",depends_on:deps},"create-"+id,"administrator");
const claim=(id,op_id,actor="writer-one",rev=0)=>operation("claim",id,rev,null,{},op_id,actor);
const handoff=(kind,rev,claimId,opId,actor="writer-one")=>operation(kind,"T-1",rev,claimId,{handoff:{id:"H-"+opId,time:stamp,verified:"Reviewed",evidence:"Synthetic receipt",open:"Nothing else",next:"Check next",authority:"Test only"}},opId,actor);

test("reducer validates dependencies, preserves unknown fields, and enforces own claim",()=>{
  let s=normalizeBase(empty());
  s=applyOperation(s,create("T-1"));
  s=applyOperation(s,create("T-2",["T-1"]));
  assert.throws(()=>applyOperation(s,claim("T-2","c2")),/not available/);
  s=applyOperation(s,claim("T-1","c1"));
  assert.throws(()=>applyOperation(s,handoff("progress",1,"c1","p1","writer-two")),/stale claim/);
  assert.throws(()=>applyOperation(s,handoff("progress",0,"c1","p1")),/stale revision/);
  s=applyOperation(s,handoff("complete",1,"c1","done1"));
  assert.equal(s.tasks[0].status,"done");
  assert.equal(s.handoffs[0].id,"H-done1");
  s=applyOperation(s,claim("T-2","c2"));
  assert.equal(s.tasks[1].owner,"writer-one");
  assert.deepEqual(s.extra,{retained:true});
});

test("initial import rejects active claims and missing dependencies",()=>{
  let s=applyOperation(empty(),create("T-1"));
  assert.throws(()=>applyOperation(s,create("T-2",["T-missing"])),/dependency/);
  s=applyOperation(s,create("T-2",["T-1"]));
  assert.throws(()=>applyOperation(s,operation("dependencies","T-1",0,null,{depends_on:["T-2"]},"cycle","administrator")),/cycle/);
  s=applyOperation(s,claim("T-1","c1"));
  assert.throws(()=>normalizeBase(s),/Release active claims/);
  assert.equal(canonical({z:1,a:2}),canonical({a:2,z:1}));
});

test("decision/context/handoff audit records append",()=>{
  let s=applyOperation(empty(),create("T-1"));
  s=applyOperation(s,operation("decision",null,null,null,{id:"D-1",time:stamp,owner_words:"Use synthetic inputs",scope:"T-1",status:"adopted"},"decision1","administrator"));
  s=applyOperation(s,operation("context",null,null,null,{id:"C-1",path:"START-HERE.md",purpose:"Discover",read_when:"session_start",version:"0.1"},"context1","administrator"));
  s=applyOperation(s,claim("T-1","c1"));
  s=applyOperation(s,handoff("progress",1,"c1","p1"));
  s=applyOperation(s,handoff("block",2,"c1","b1"));
  s=applyOperation(s,operation("unblock","T-1",3,null,{reason:"Resolved",next:"Review"},"ub1","administrator"));
  assert.equal(s.tasks[0].status,"not_started");
  assert.equal(s.tasks[0].revision,4);
  assert.equal(s.decisions.length+s.context.length+s.handoffs.length,4);
});

// A deliberately small test double of the D1 binding; SQL itself is exercised with real SQLite separately.
class MemoryBinding {
  rows=[];
  prepare(query) {
    const store=this;
    const statement=(args=[])=>({
      bind:(...values)=>statement(values),
      async first(){
        if(query===TIP_SQL) return store.rows.at(-1)||null;
        if(query===EVENT_SQL) return store.rows.find(r=>r.sequence===args[0])||null;
        if(query===RECEIPT_SQL) return store.rows.find(r=>r.op_id===args[0])||null;
        throw Error("Unexpected query");
      },
      async run(){
        let changes=0;
        if(query===BASE_SQL && !store.rows.length) {
          store.rows.push({sequence:0,op_id:"__base__",operation:"{}",state:args[0]});changes=1;
        } else if(query===APPEND_SQL && store.rows.at(-1)?.sequence===args[4] &&
          !store.rows.some(r=>r.op_id===args[5])) {
          store.rows.push({sequence:args[0],op_id:args[1],operation:args[2],state:args[3]});changes=1;
        }
        return {success:true,meta:{changes}};
      }
    });
    return statement();
  }
}
let DatabaseSync;
try { ({DatabaseSync}=await import("node:sqlite")); } catch { /* unavailable on older Node; label skip */ }
class LocalSqliteBinding {
  constructor(){
    this.db=new DatabaseSync(":memory:");
    this.db.exec(readFileSync(new URL("./migrations/0001_registry.sql",import.meta.url),"utf8"));
  }
  prepare(query){
    const sql=this.db.prepare(query);
    const statement=(args=[])=>({bind:(...values)=>statement(values),
      async first(){return sql.get(...args)??null;},
      async run(){return {success:true,meta:{changes:Number(sql.run(...args).changes)}};}});
    return statement();
  }
  close(){this.db.close();}
}
for(const [implementation,worker] of [["source",sourceWorker],["package",packagedWorker]])
for(const [label,Binding] of [["in-memory D1-shaped double",MemoryBinding],["real local SQLite",LocalSqliteBinding]]) {
test("HTTP identity, task scope, retry and receipts: "+implementation+" / "+label,{skip:Binding===LocalSqliteBinding&&!DatabaseSync?"node:sqlite unavailable":false},async(t)=>{

  const fixtures=[
    ["administrator","admin",undefined],
    ["writer-one","worker",["T-1"]],
    ["writer-two","worker","*"],
    ["writer-three","worker","*"],
    ["reader","reader",undefined]
  ];
  const tokens=new Map(), actors=[];
  for (const [actor,role,tasks] of fixtures) {
    const token=Buffer.from(crypto.getRandomValues(new Uint8Array(32))).toString("base64url");
    tokens.set(actor,token);
    const hash=Buffer.from(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(token))).toString("hex");
    actors.push({actor,role,tasks,token_sha256:hash});
  }
  const env={REGISTRY_ACTORS:JSON.stringify(actors), DB:new Binding()};
  t.after(()=>env.DB.close?.());
  const call=async(actor,path,input)=>{
    const response=await worker.fetch(new Request("https://synthetic.invalid"+path,{
      method:input===undefined?"GET":"POST",
      headers:{...(actor?{authorization:"Bearer "+tokens.get(actor)}:{}),"content-type":"application/json"},
      body:input===undefined?undefined:JSON.stringify(input)
    }),env);
    assert.equal(response.headers.get("cache-control"),"no-store");
    return {status:response.status,result:await response.json()};
  };
  assert.equal((await call(null,"/v1/capabilities")).status,401);
  assert.equal((await call("reader","/v1/initialize",empty())).status,403);
  assert.equal((await call("administrator","/v1/initialize",empty())).status,201);
  assert.equal((await call("administrator","/v1/initialize",empty())).status,200);
  assert.equal((await call("administrator","/v1/operations",create("T-1"))).status,201);
  assert.equal((await call("administrator","/v1/operations",create("T-2"))).status,201);
  assert.equal((await call("writer-one","/v1/operations",claim("T-2","c2"))).status,403);
  assert.equal((await call("reader","/v1/operations",claim("T-1","c1","reader"))).status,403);
  assert.equal((await call("writer-two","/v1/operations",claim("T-1","c1"))).status,403);
  const op=claim("T-1","c1");
  assert.equal((await call("writer-one","/v1/operations",op)).status,201);
  const replay=await call("writer-one","/v1/operations",op);
  assert.equal(replay.status,200);assert.equal(replay.result.already_present,true);
  assert.equal((await call("writer-one","/v1/operations",{...op,time:"2026-01-02T12:00:00Z"})).status,409);
  assert.equal((await call("writer-two","/v1/operations",claim("T-1","other","writer-two"))).status,409);
  assert.equal((await call("writer-two","/v1/operations",handoff("progress",1,"c1","p1","writer-two"))).status,409);
  assert.equal((await call("writer-one","/v1/operations",handoff("complete",1,"c1","complete1"))).status,201);
  assert.equal((await call("writer-one","/v1/operations",op)).status,200);
  const reopened=await call("reader","/v1/export");
  assert.equal(reopened.result.state.tasks[0].status,"done");
  assert.equal((await call("reader","/v1/operation?id=c1")).result.op_id,"c1");
  assert.equal((await call("reader","/v1/event?sequence=0")).result.state.workspace,"Synthetic registry");
  assert.equal((await call("reader","/v1/event?sequence=50")).status,404);
  const competing=await Promise.all([
    call("writer-two","/v1/operations",claim("T-2","race-2","writer-two")),
    call("writer-three","/v1/operations",claim("T-2","race-3","writer-three"))
  ]);
  assert.deepEqual(competing.map(r=>r.status).sort(),[201,409]);
  assert.equal((await call("administrator","/v1/operations",create("T-3"))).status,201);
  const same=claim("T-3","same-race","writer-two");
  const sameResults=await Promise.all([call("writer-two","/v1/operations",same),call("writer-two","/v1/operations",same)]);
  assert.deepEqual(sameResults.map(r=>r.status).sort(),[200,201]);
  assert.equal(sameResults[0].result.sequence,sameResults[1].result.sequence);
  // Recovery is separately authorized by an exact adopted decision and the real admin identity.
  const recoveryBinding={task:"T-3",prior_owner:"writer-two",claim_id:"same-race",expected_revision:1,authorized_actor:"administrator"};
  const recoveryDecision=operation("decision",null,null,null,{id:"D-recover",time:stamp,owner_words:"Release the exact abandoned synthetic claim",scope:"T-3",status:"adopted",recovery:recoveryBinding},"decision-recover","administrator");
  const recoveryOp=operation("recover_claim","T-3",1,"same-race",{decision_id:"D-recover",handoff:{id:"H-recover",time:stamp,verified:"Reconciled abandoned claim",evidence:"Synthetic checkpoint receipt",open:"Continue work",next:"Reopen task",authority:"D-recover"}},"recover-three","administrator");
  assert.equal((await call("administrator","/v1/operations",recoveryOp)).status,409);
  assert.equal((await call("writer-two","/v1/operations",{...recoveryDecision,actor:"writer-two"})).status,403);
  assert.equal((await call("administrator","/v1/operations",recoveryDecision)).status,201);
  assert.equal((await call("writer-two","/v1/operations",{...recoveryOp,actor:"writer-two"})).status,403);
  assert.equal((await call("reader","/v1/operations",{...recoveryOp,actor:"reader"})).status,403);
  assert.equal((await call("administrator","/v1/operations",{...recoveryOp,claim_id:"wrong-claim"})).status,409);
  assert.equal((await call("administrator","/v1/operations",recoveryOp)).status,201);
  assert.equal((await call("administrator","/v1/operations",recoveryOp)).status,200);
  const recovered=(await call("reader","/v1/export")).result.state;
  assert.equal(recovered.tasks.find(t=>t.id==="T-3").status,"not_started");
  assert.equal(recovered.handoffs.at(-1).actor,"administrator");
  assert.deepEqual(recovered.handoffs.at(-1).recovery,{...recoveryBinding,decision_id:"D-recover"});
  const late=operation("progress","T-3",2,"same-race",{handoff:{...recoveryOp.data.handoff,id:"H-late"}},"stale-three","writer-two");
  assert.equal((await call("writer-two","/v1/operations",late)).status,409);
  assert.equal((await call("writer-three","/v1/operations",claim("T-3","new-claim","writer-three",2))).status,201);
  assert.equal((await call("writer-two","/v1/operations",{...late,expected_revision:3})).status,409);
  // Opt-in concern uses the existing progress permission, exact task scope and active holder.
  const concern={id:"Q-hours",concern:"Q-hours",prior:"",transition:"opened",issue:"Synthetic hours missing",evidence:"Synthetic listing",responsible:"writer-three",next:"Confirm hours"};
  const concernOp=operation("progress","T-3",3,"new-claim",{handoff:{...recoveryOp.data.handoff,id:"H-concern"},concern},"concern-open","writer-three");
  assert.equal((await call("reader","/v1/operations",{...concernOp,actor:"reader"})).status,403);
  assert.equal((await call("writer-one","/v1/operations",{...concernOp,actor:"writer-one"})).status,403);
  assert.equal((await call("writer-two","/v1/operations",{...concernOp,actor:"writer-two"})).status,409);
  assert.equal((await call("writer-three","/v1/operations",concernOp)).status,201);
  assert.equal((await call("writer-three","/v1/operations",concernOp)).status,200);
  const concernResolve=operation("progress","T-3",4,"new-claim",{handoff:{...recoveryOp.data.handoff,id:"H-concern-resolve"},concern:{...concern,id:"Q-hours-resolved",prior:concern.id,transition:"resolved",evidence:"Fictional hours confirmed"}},"concern-resolve","writer-three");
  assert.equal((await call("writer-three","/v1/operations",{...concernResolve,data:{...concernResolve.data,concern:{...concernResolve.data.concern,prior:"stale"}}})).status,400);
  assert.equal((await call("writer-three","/v1/operations",concernResolve)).status,201);
  const last=await call("reader","/v1/export");
  assert.equal(last.result.state.tasks.length,3);
  assert.equal(last.result.state.concern_events_v1.length,2);
  assert.equal(last.result.state.concern_events_v1.at(-1).transition,"resolved");
  assert.equal(last.result.state.tasks.find(t=>t.id==="T-3").status,"in_progress");
  const events=[];
  for(let seq=0;seq<=last.result.sequence;seq++){
    const event=await call("reader","/v1/event?sequence="+seq);
    assert.equal(event.status,200);events.push(event.result);
  }
  assert.equal(verifyHistory(events,last.result).verified,true);
  const corrupt=structuredClone(events);corrupt.at(-1).state.workspace="Changed history";
  assert.throws(()=>verifyHistory(corrupt,last.result),/does not match/);

  // Removing the identity from configured secrets denies its next request in this runtime harness.
  env.REGISTRY_ACTORS=JSON.stringify(actors.filter(a=>a.actor!=="reader"));
  assert.equal((await call("reader","/v1/export")).status,401);
});
}
