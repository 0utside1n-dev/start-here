// Offline verifier for a bounded event export; no credentials, network, or writes.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { applyOperation, canonical, check, verifyState, identifier } from "./records.mjs";

export function verifyHistory(events, expected) {
  check(Array.isArray(events) && events.length>0,"Expected event array containing base");
  const base=events[0];
  check(base.sequence===0 && base.op_id==="__base__" && canonical(base.operation)==="{}","Invalid base event");
  let state=verifyState(base.state);
  const ids=new Set();
  for(let i=1;i<events.length;i++){
    const row=events[i];
    check(row.sequence===i && identifier(row.op_id) && row.operation?.op_id===row.op_id && !ids.has(row.op_id),
      "Broken event sequence or duplicate operation ID");
    ids.add(row.op_id);
    state=applyOperation(state,row.operation);
    check(canonical(state)===canonical(row.state),"Successor state does not match replay");
  }
  if(expected!==undefined){
    check(expected.sequence===events.length-1 && canonical(expected.state)===canonical(state),"Export does not match replay");
  }
  return {verified:true,sequence:events.length-1,operations:ids.size,state};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    check(process.argv.length===4,"Usage: node worker/verify-history.mjs events.json export.json");
    const result=verifyHistory(JSON.parse(readFileSync(process.argv[2],"utf8")),JSON.parse(readFileSync(process.argv[3],"utf8")));
    console.log(JSON.stringify({verified:result.verified,sequence:result.sequence,operations:result.operations}));
  }catch(error){console.error("Not verified: "+error.message);process.exitCode=1;}
}
