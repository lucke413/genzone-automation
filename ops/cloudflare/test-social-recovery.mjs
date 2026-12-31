import assert from "node:assert";
import {dueChecks,shouldAttempt,coversSlot,recover} from "../ops/cloudflare/social-recovery.mjs";
// 06:02 Roma CET = 05:02 UTC
let due=dueChecks(new Date("2026-12-31T05:02:00Z"));
assert.ok(due.some(p=>p.file.includes("editorial")&&p.age===2));
assert.ok(shouldAttempt(2)&&shouldAttempt(7)&&!shouldAttempt(4));
// run fallito non copre, success copre, attivo vecchio no
const since=new Date("2026-12-31T05:00:00Z"),now=new Date("2026-12-31T05:07:00Z");
assert.equal(coversSlot({created_at:"2026-12-31T05:01:00Z",status:"completed",conclusion:"failure"},since,now),false);
assert.equal(coversSlot({created_at:"2026-12-31T05:01:00Z",status:"completed",conclusion:"success"},since,now),true);
// dispatch+receipt
let calls=0;
const send=async(url,opt)=>{calls++;
 if(url.includes("/dispatches"))return{ok:true,status:204,json:async()=>({})};
 const dispatched=calls>2;
 return{ok:true,status:200,json:async()=>({workflow_runs:dispatched?[{id:99,event:"workflow_dispatch",created_at:"2026-12-31T05:02:30Z",status:"queued"}]:[]})};}
const acts=await recover(new Date("2026-12-31T05:02:00Z"),{GITHUB_TOKEN:"x"},send);
assert.ok(acts.length>=1);
console.log("trigger tests OK");
