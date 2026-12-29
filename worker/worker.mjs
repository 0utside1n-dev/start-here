// Minimal private registry HTTP candidate. No public route or cloud resource is created here.
import { Problem, check, identifier, canonical, normalizeBase, verifyState, validateOperation, applyOperation } from "./records.mjs";
import { BASE_SQL, APPEND_SQL, TIP_SQL, RECEIPT_SQL, EVENT_SQL } from "./sql.mjs";
const headers = {"content-type":"application/json; charset=utf-8","cache-control":"no-store","x-content-type-options":"nosniff"};
const json = (body, status=200) => new Response(JSON.stringify(body),{status,headers});
const fail = () => { throw new Problem(503,"Registry unavailable; retain staged input and reread before retrying"); };
const digest = async token => [...new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(token)))].map(b=>b.toString(16).padStart(2,"0")).join("");
const sameDigest = (a,b) => crypto.subtle.timingSafeEqual(new TextEncoder().encode(a),new TextEncoder().encode(b));

async function authenticate(request, env) {
  // Configuration contains SHA-256 digests of high-entropy bearer tokens, never tokens or account IDs.
  let actors;
  try {
    actors = JSON.parse(env.REGISTRY_ACTORS);
    if (!Array.isArray(actors) || !actors.length || actors.length > 100) fail();
    const names = new Set(), digests = new Set();
    for (const entry of actors) {
      if (!entry || !identifier(entry.actor) || !["admin","worker","reader"].includes(entry.role) ||
          typeof entry.token_sha256 !== "string" || !/^[0-9a-f]{64}$/.test(entry.token_sha256) ||
          names.has(entry.actor) || digests.has(entry.token_sha256) ||
          (entry.role === "worker" && !(entry.tasks === "*" || (Array.isArray(entry.tasks) &&
             entry.tasks.every(identifier) && new Set(entry.tasks).size === entry.tasks.length)))) fail();
      names.add(entry.actor); digests.add(entry.token_sha256);
    }
  } catch { fail(); }
  const header = request.headers.get("authorization") || "";
  const match = /^Bearer ([A-Za-z0-9_-]{43,128})$/i.exec(header);
  check(match,"Authentication required",401);
  if (typeof crypto.subtle.timingSafeEqual !== "function") fail();
  const hash = await digest(match[1]);
  let actor = null;
  for (const entry of actors) {
    if (sameDigest(hash,entry.token_sha256)) actor = entry;
  }
  check(actor,"Authentication required",401);
  return actor;
}
function authorizeOperation(actor, op) {
  check(op.actor === actor.actor,"Actor must match authenticated identity",403);
  if (actor.role === "admin") return;
  check(actor.role === "worker" && ["claim","progress","complete","block","release"].includes(op.kind) &&
    (actor.tasks === "*" || actor.tasks.includes(op.task)), "Operation outside role or task scope",403);
}
async function body(request, maxBytes) {
  check(request.headers.get("content-type")?.split(";")[0].trim().toLowerCase()==="application/json","Expected JSON body",415);
  const n = request.headers.get("content-length");
  if (n !== null) check(/^\d+$/.test(n) && Number(n) <= maxBytes,"Request too large",413);
  check(request.body,"Missing JSON body");
  const reader=request.body.getReader(), chunks=[];
  let size=0;
  try {
    while(true) {
      const result=await reader.read();
      if(result.done) break;
      size+=result.value.length;
      if(size>maxBytes) { await reader.cancel(); throw new Problem(413,"Request too large"); }
      chunks.push(result.value);
    }
  } finally { reader.releaseLock(); }
  const all=new Uint8Array(size); let offset=0;
  for(const chunk of chunks){all.set(chunk,offset);offset+=chunk.length;}
  try { return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(all)); }
  catch { throw new Problem(400,"Invalid JSON"); }
}
const get = (db, query, ...args) => args.length ? db.prepare(query).bind(...args).first() : db.prepare(query).first();
const receipt = (db,id) => get(db,RECEIPT_SQL,id);
function saved(row, payload, alreadyPresent) {
  check(row.operation === payload,"Operation ID reused with different contents",409);
  verifyState(JSON.parse(row.state));
  return json({verified:true,already_present:alreadyPresent,sequence:row.sequence,op_id:row.op_id},alreadyPresent?200:201);
}
async function current(db) {
  const row=await get(db,TIP_SQL);
  check(row,"Registry is not initialized",409);
  if (!Number.isSafeInteger(row.sequence) || row.sequence<0) fail();
  return {sequence:row.sequence,state:verifyState(JSON.parse(row.state))};
}
function soleParam(url, key) {
  const keys=[...url.searchParams.keys()];
  check(keys.length===1 && keys[0]===key, "Expected one query parameter");
  return url.searchParams.get(key);
}

export default {
  async fetch(request, env) {
    try {
      const url=new URL(request.url);
      check(url.protocol==="https:" || (url.protocol==="http:" && ["localhost","127.0.0.1","[::1]"].includes(url.hostname)),"HTTPS required",400);
      const actor=await authenticate(request,env);
      const db=env.DB;
      if (!db || typeof db.prepare !== "function") fail();
      // D1 direct binding (no replica Sessions API): all reads/writes on primary.
      const method=request.method, path=url.pathname;
      if (!(method==="GET" && ["/v1/event","/v1/operation"].includes(path)))
        check(url.search === "","Unexpected query parameters");
      if (method==="GET" && path==="/v1/capabilities")
        return json({service:"portable-registry-worker",interface_version:"0.2",schema_version:"0.1",
          actor:actor.actor,role:actor.role,write_tasks:actor.role==="worker"?actor.tasks:(actor.role==="admin"?"*":[]),
          workspace_read_scope:"all_records",candidate:true});
      if (method==="GET" && path==="/v1/export") return json(await current(db));
      if (method==="GET" && path==="/v1/event") {
        const seq=soleParam(url,"sequence");
        check(/^(0|[1-9]\d{0,15})$/.test(seq) && Number.isSafeInteger(Number(seq)),"Invalid event sequence");
        const row=await get(db,EVENT_SQL,Number(seq));
        check(row,"Unknown event",404);
        return json({sequence:row.sequence,op_id:row.op_id,operation:JSON.parse(row.operation),state:verifyState(JSON.parse(row.state))});
      }
      if (method==="GET" && path==="/v1/operation") {
        const id=soleParam(url,"id");
        check(identifier(id),"Invalid operation ID");
        const row=await receipt(db,id);
        check(row,"Unknown operation",404);
        return json({sequence:row.sequence,op_id:row.op_id,operation:JSON.parse(row.operation)});
      }
      if (method==="POST" && path==="/v1/initialize") {
        check(actor.role==="admin","Administrator required",403);
        const state=canonical(normalizeBase(await body(request,262144)));
        const before=await get(db,EVENT_SQL,0);
        if (before) {
          check(before.state===state,"Registry already initialized with another base",409);
          return json({verified:true,already_present:true,sequence:0});
        }
        const result=await db.prepare(BASE_SQL).bind(state).run();
        if (!result.success) fail();
        const after=await get(db,EVENT_SQL,0);
        check(after && after.state===state,"Initialization conflict; inspect current registry",409);
        return json({verified:true,already_present:result.meta?.changes===0,sequence:0},result.meta?.changes===1?201:200);
      }
      if (method==="POST" && path==="/v1/operations") {
        const op=await body(request,65536);
        validateOperation(op);
        authorizeOperation(actor,op);
        const payload=canonical(op,65536);
        const before=await receipt(db,op.op_id);
        if (before) return saved(before,payload,true);
        const {sequence,state}=await current(db);
        check(Number.isSafeInteger(sequence+1),"Sequence limit reached",409);
        let next;
        try { next=canonical(applyOperation(state,op)); }
        catch (error) {
          // An identical competing request may commit between the first receipt read and
          // the tip read. Prefer the immutable receipt to a now-stale task revision.
          const retry=await receipt(db,op.op_id);
          if (retry) return saved(retry,payload,true);
          throw error;
        }
        const result=await db.prepare(APPEND_SQL).bind(sequence+1,op.op_id,payload,next,sequence,op.op_id).run();
        if (!result.success) fail();
        const after=await receipt(db,op.op_id);
        check(after,"Concurrent registry change; reread and revalidate staged operation",409);
        if (result.meta?.changes===1 &&
            (after.sequence!==sequence+1 || after.state!==next)) fail();
        return saved(after,payload,result.meta?.changes!==1);
      }
      return json({error:"Unknown route"},404);
    } catch(error) {
      if(error instanceof Problem) return json({error:error.message},error.status);
      // Never expose SQL, account metadata, config, token, request contents or stack trace.
      return json({error:"Registry unavailable; retain staged input and reread before retrying"},503);
    }
  }
};
