// Portable format 0.1; operation shape shared with tools/registry.py.
// Implementation is a candidate, not a claim of byte-identical Python parity.
export class Problem extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
export const check = (condition, message, status = 400) => {
  if (!condition) throw new Problem(status, message);
};
const ID = /^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/;
export const identifier = v => typeof v === "string" && ID.test(v) && !/[^A-Za-z0-9_-]/.test(v);
const text = v => typeof v === "string" && v.trim().length > 0;
const obj = v => v !== null && typeof v === "object" && !Array.isArray(v);
const safeInt = v => Number.isSafeInteger(v) && v >= 0;
const time = v => typeof v === "string" &&
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(v) &&
  Number.isFinite(Date.parse(v));
const collections = ["tasks", "handoffs", "decisions", "context"];
const statuses = ["not_started", "in_progress", "blocked", "done"];
const contextActive = ["adopted", "active", "in_use", "in use"];
const contextCandidate = ["candidate", "draft", "proposed"];
const contextInactive = [...contextCandidate, "superseded", "revoked"];
function verifyContext(records) {
  const previous = new Map(), replacements = new Set();
  for (const card of records) {
    check(["path","purpose","version"].every(k => text(card[k])), "Invalid context record");
    const triggers = typeof card.read_when === "string" ? [card.read_when] : card.read_when;
    check(Array.isArray(triggers) && triggers.length > 0 && triggers.every(text) &&
      new Set(triggers).size === triggers.length, "Invalid context triggers");
    const status = typeof card.status === "string" ? card.status.toLowerCase() : card.status;
    check(!Object.hasOwn(card,"status") || [...contextActive,...contextInactive].includes(status), "Invalid context status");
    const refs = typeof card.supersedes === "string" ? [card.supersedes] : (Object.hasOwn(card,"supersedes") ? card.supersedes : []);
    check(Array.isArray(refs) && refs.every(ref => typeof ref === "string" && previous.has(ref)) &&
      new Set(refs).size === refs.length, "Invalid context supersession");
    if (contextActive.includes(status)) {
      const pending = [...refs], seen = new Set();
      while (pending.length) {
        const ref = pending.pop();
        if (seen.has(ref)) continue;
        seen.add(ref);
        const prior = previous.get(ref);
        if (contextCandidate.includes(prior.status)) pending.push(...prior.refs);
        else if (contextActive.includes(prior.status)) check(refs.includes(ref), "Adoption must identify the proposed active predecessor");
      }
    }
    if ([...contextActive,"superseded","revoked"].includes(status)) {
      for (const ref of refs) {
        check(!replacements.has(ref), "Conflicting context replacement; reconcile source");
        replacements.add(ref);
      }
    }
    previous.set(card.id,{status,refs});
  }
}
const exactFields = (value, required, optional = []) =>
  obj(value) && required.every(k => Object.hasOwn(value, k)) &&
  Object.keys(value).every(k => required.includes(k) || optional.includes(k));

function concernTime(value) {
  if(!time(value)) return false;
  const m=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(?:Z|[+-](\d{2}):(\d{2}))$/.exec(value);
  if(!m) return false;
  const [year,month,day,hour,minute,second,offsetHour,offsetMinute]=m.slice(1).map(v=>Number(v??0));
  const leap=year%4===0 && (year%100!==0 || year%400===0);
  const days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
  return year>0 && month>=1 && month<=12 && day>=1 && day<=days[month-1] &&
    hour<24 && minute<60 && second<60 && offsetHour<24 && offsetMinute<60;
}
function verifyConcerns(records, tasks, occupied) {
  check(Array.isArray(records), "Concern events must be an array");
  const fields = ["id","concern","prior","task","actor","time","transition","issue","evidence","responsible","next"];
  const current = new Map(), ids = new Set(occupied);
  for (const e of records) {
    check(exactFields(e,fields) && fields.filter(k=>k!=="prior").every(k=>text(e[k])) &&
      typeof e.prior==="string" && identifier(e.id) && identifier(e.concern) && !ids.has(e.id) &&
      tasks.has(e.task) && concernTime(e.time), "Invalid concern event or duplicate ID");
    const prior=current.get(e.concern);
    let status;
    if(e.transition==="opened") {
      check(!prior && e.concern===e.id && e.prior==="", "Concern opening must establish a new stable ID");
      status="open";
    } else {
      check(prior && prior.last_event===e.prior && prior.task===e.task, "Concern transition has stale, missing or different-task predecessor");
      check((prior.status==="open" && ["updated","resolved"].includes(e.transition)) ||
        (prior.status==="resolved" && e.transition==="reopened"), "Invalid concern transition");
      status=e.transition==="resolved"?"resolved":"open";
    }
    ids.add(e.id);
    current.set(e.concern,{task:e.task,last_event:e.id,status});
  }
}

function canonicalValue(value, depth = 0) {
  check(depth < 40, "JSON nesting limit exceeded");
  if (value === null || typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  if (typeof value === "number") {
    check(Number.isFinite(value) && (!Number.isInteger(value) || Number.isSafeInteger(value)), "Unsupported JSON number");
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) return "[" + value.map(v => canonicalValue(v, depth + 1)).join(",") + "]";
  check(obj(value), "Expected JSON value");
  return "{" + Object.keys(value).sort().map(k => JSON.stringify(k) + ":" + canonicalValue(value[k], depth + 1)).join(",") + "}";
}
export function canonical(value, maxBytes = 262144) {
  const result = canonicalValue(value);
  check(new TextEncoder().encode(result).length <= maxBytes, "JSON size limit exceeded", 413);
  return result;
}
const copy = value => JSON.parse(canonical(value));
export function verifyState(state) {
  canonical(state);
  check(obj(state) && state.schema_version === "0.1" && text(state.workspace), "Invalid portable state");
  const ids = new Set();
  for (const c of collections) {
    check(Array.isArray(state[c]), "Missing record collection");
    for (const r of state[c]) {
      check(obj(r) && text(r.id) && !ids.has(r.id), "Missing or duplicate record ID");
      ids.add(r.id);
    }
  }
  const tasks = new Map(state.tasks.map(t => [t.id, t]));
  for (const t of tasks.values()) {
    check(identifier(t.id) && text(t.outcome) && text(t.done_when) && statuses.includes(t.status), "Invalid task");
    check(safeInt(t.revision), "Invalid task revision");
    check(t.status === "in_progress" ? text(t.owner) && identifier(t.claim_id) : t.owner === "" && t.claim_id === "", "Invalid task claim");
    check(Array.isArray(t.depends_on) && new Set(t.depends_on).size === t.depends_on.length &&
      t.depends_on.every(d => tasks.has(d)), "Missing or duplicate dependency");
    check(["blocker","receipt"].every(k => !Object.hasOwn(t,k) || typeof t[k] === "string"), "Invalid task blocker/receipt type");
    check(t.status !== "done" || text(t.receipt), "Done without receipt");
    check(!["done","in_progress"].includes(t.status) || t.depends_on.every(d => tasks.get(d).status === "done"),
      "Active or done task has unmet dependency");
    check(t.status === "blocked" ? text(t.blocker) : !t.blocker, "Invalid task blocker state");
  }
  // Iterative Kahn traversal: no stack overflow for a long dependency chain.
  const remaining = new Map(), dependents = new Map();
  for (const t of tasks.values()) {
    remaining.set(t.id, t.depends_on.length);
    for (const d of t.depends_on) {
      if (!dependents.has(d)) dependents.set(d, []);
      dependents.get(d).push(t.id);
    }
  }
  const queue = [...remaining].filter(([,n]) => n === 0).map(([id]) => id);
  for (let i = 0; i < queue.length; i++) {
    for (const id of dependents.get(queue[i]) || []) {
      const n = remaining.get(id) - 1;
      remaining.set(id, n);
      if (!n) queue.push(id);
    }
  }
  check(queue.length === tasks.size, "Dependency cycle");
  for (const h of state.handoffs) {
    check(tasks.has(h.task) && ["time","actor","event","next","authority"].every(k => text(h[k])), "Invalid handoff");
  }
  verifyContext(state.context);
  if(Object.hasOwn(state,"concern_events_v1")) verifyConcerns(state.concern_events_v1,tasks,ids);
  return state;
}

export function normalizeBase(input) {
  const s = copy(input);
  check(obj(s) && Array.isArray(s.tasks), "Invalid base");
  for (const t of s.tasks) {
    check(obj(t) && t.status !== "in_progress" && (t.owner === "" || t.owner === undefined) &&
      (t.claim_id === "" || t.claim_id === undefined), "Release active claims at source before initial import");
    t.owner ??= "";
    t.claim_id ??= "";
    t.revision ??= 0;
  }
  // Do not carry a different backend's authority marker into the new backend.
  if (s.registry_format === "git-events-0.1") delete s.registry_format;
  return verifyState(s);
}

export function validateOperation(op) {
  check(exactFields(op, ["op_id","actor","time","kind","task","expected_revision","claim_id","data"]), "Invalid operation fields");
  check(identifier(op.op_id) && text(op.actor) && time(op.time) && obj(op.data), "Invalid operation identity/time/data");
  check(op.claim_id === null || identifier(op.claim_id), "Invalid claim ID");
  check(["create","claim","progress","complete","block","release","unblock","dependencies","decision","context","recover_claim"].includes(op.kind), "Unknown operation kind");
  canonical(op, 65536);
}

const recoveryFields = ["task","prior_owner","claim_id","expected_revision","authorized_actor"];
function recoveryBinding(decision, task, actor) {
  const binding = decision.recovery;
  check(exactFields(binding,recoveryFields) && decision.status === "adopted" && text(decision.owner_words) && time(decision.time) &&
    decision.scope === task.id && task.status === "in_progress" && binding.task === task.id && binding.prior_owner === task.owner &&
    binding.claim_id === task.claim_id && safeInt(binding.expected_revision) && binding.expected_revision === task.revision &&
    text(binding.authorized_actor) && (actor === undefined || actor === binding.authorized_actor),
    "Recovery authorization does not match the exact active claim and actor",409);
  return binding;
}
function recoveryAuthorization(decisions, id, task, actor) {
  check(identifier(id), "Recovery requires an exact adopted decision ID");
  const decision = decisions.find(d => d.id === id);
  check(decision, "Recovery authorization not found",409);
  const byId = new Map(decisions.map(d=>[d.id,d]));
  const references = d => typeof d.supersedes === "string" ? [d.supersedes] :
    Array.isArray(d.supersedes) ? d.supersedes.filter(ref=>typeof ref==="string") : [];
  for (const replacement of decisions) {
    if (!["adopted","declined","superseded"].includes(replacement.status)) continue;
    const pending=references(replacement), seen=new Set();
    while (pending.length) {
      const ref=pending.pop();
      check(ref!==id,"Recovery authorization superseded",409);
      if (seen.has(ref)) continue;
      seen.add(ref);
      const prior=byId.get(ref);
      if (replacement.status==="adopted" && prior?.status==="proposed") pending.push(...references(prior));
    }
  }
  return recoveryBinding(decision,task,actor);
}
function checkedHandoff(h) {
  check(exactFields(h,["id","time","verified","evidence","open","next","authority"]) &&
    identifier(h.id) && time(h.time) && Object.values(h).every(text), "Incomplete handoff");
  return h;
}

export function applyOperation(source, op) {
  validateOperation(op);
  const s = copy(verifyState(source));
  const data = op.data, kind = op.kind;
  const tasks = new Map(s.tasks.map(t => [t.id,t]));
  const fields = (required, optional = []) => check(exactFields(data, required, optional), "Invalid operation data fields");
  const texts = (...keys) => check(keys.every(k => text(data[k])), "Missing operation text");
  if (kind === "create") {
    fields(["outcome","done_when","next","depends_on"]);
    texts("outcome","done_when","next");
    check(identifier(op.task) && !tasks.has(op.task) && op.expected_revision === null && op.claim_id === null, "Task exists or invalid create",409);
    s.tasks.push({id:op.task,...data,status:"not_started",owner:"",claim_id:"",revision:0,receipt:"",blocker:""});
  } else if (kind === "decision" || kind === "context") {
    check(op.task === null && op.expected_revision === null && op.claim_id === null, "Standalone record cannot change a task");
    if (kind === "decision") {
      fields(["id","time","owner_words","scope","status"],["supersedes","recovery"]);
      texts("id","time","owner_words","scope","status");
      check(time(data.time) && ["proposed","adopted","declined","superseded"].includes(data.status), "Invalid decision time/status");
      if (Object.hasOwn(data,"recovery")) {
        check(tasks.has(data.scope), "Recovery decision needs an existing task scope");
        recoveryBinding(data,tasks.get(data.scope));
      }
    } else {
      fields(["id","path","purpose","read_when","version"],["trust","status","supersedes"]);
      texts("id","path","purpose","version");
    }
    const collection = kind === "decision" ? "decisions" : "context";
    check(identifier(data.id), "Invalid record ID");
    if (kind === "decision" && Object.hasOwn(data,"supersedes")) check(s[collection].some(r => r.id === data.supersedes), "Unknown superseded record");
    s[collection].push(data);
  } else {
    const t = tasks.get(op.task);
    check(t && safeInt(op.expected_revision) && t.revision === op.expected_revision, "Missing task or stale revision",409);
    const ready = () => t.depends_on.every(id => tasks.get(id).status === "done");
    if (kind === "claim") {
      fields([]);
      check(t.status === "not_started" && !t.owner && !t.blocker && op.claim_id === null && ready(), "Task is not available",409);
      Object.assign(t,{status:"in_progress",owner:op.actor,claim_id:op.op_id});
    } else if (kind === "unblock" || kind === "dependencies") {
      check(op.claim_id === null && !t.owner, "Task has active claim",409);
      if (kind === "unblock") {
        fields(["reason","next"]); texts("reason","next");
        check(t.status === "blocked", "Task is not blocked",409);
        Object.assign(t,{status:"not_started",blocker:"",next:data.next});
      } else {
        fields(["depends_on"]);
        check(t.status === "not_started" && Array.isArray(data.depends_on), "Dependency edits require an unclaimed not-started task",409);
        t.depends_on = data.depends_on;
      }
    } else if (kind === "recover_claim") {
      fields(["decision_id","handoff"]);
      check(t.status === "in_progress" && op.claim_id === t.claim_id, "Missing or stale claim for recovery",409);
      const binding = recoveryAuthorization(s.decisions,data.decision_id,t,op.actor);
      const h = checkedHandoff(data.handoff);
      s.handoffs.push({...h,task:t.id,actor:op.actor,event:kind,recovery:{...binding,decision_id:data.decision_id}});
      Object.assign(t,{status:"not_started",owner:"",claim_id:"",next:h.next});
    } else {
      check(t.status === "in_progress" && t.owner === op.actor && t.claim_id === op.claim_id, "Missing or stale claim",409);
      fields(["handoff"], kind === "progress" ? ["concern"] : []);
      const h = checkedHandoff(data.handoff);
      if(Object.hasOwn(data,"concern")) {
        const e=data.concern;
        check(exactFields(e,["id","concern","prior","transition","issue","evidence","responsible","next"]), "Invalid concern fields");
        if(!Object.hasOwn(s,"concern_events_v1")) s.concern_events_v1=[];
        s.concern_events_v1.push({...e,task:t.id,actor:op.actor,time:op.time});
      }
      s.handoffs.push({...h,task:t.id,actor:op.actor,event:kind});
      t.next = h.next;
      if (kind === "complete") {
        check(ready(), "Dependency not complete",409);
        Object.assign(t,{status:"done",receipt:h.evidence,owner:"",claim_id:""});
      } else if (kind === "block") {
        Object.assign(t,{status:"blocked",blocker:h.open,owner:"",claim_id:""});
      } else if (kind === "release") Object.assign(t,{status:"not_started",owner:"",claim_id:""});
    }
    t.revision += 1;
  }
  return verifyState(s);
}
