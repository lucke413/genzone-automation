// GENZONE trigger esterno primario. Dispatch slot+2, receipt verificata,
// retry, dedupe, alert. Mai Muse/manuale, mai provider AI/social da CF.
const ROOT="https://api.github.com/repos/lucke413/genzone-automation/actions/workflows/";
const plans=[
 {file:"genzone-gemini-editorial.yml",slots:[360,720,1080],inputs:{limit:"8",mode:"daily",recover_now:"true",private_research:"false"}},
 {file:"genzone-editorial-watchdog.yml",slots:[385,745,1105]},
 {file:"genzone-publish-now.yml",slots:[420,780,1140],inputs:{mode:"schedule"}},
 {file:"genzone-instagram.yml",slots:[480,780,1170]},
 {file:"genzone-quality-auto.yml",slots:[395,755,1115]}];
const fmt=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Rome",hourCycle:"h23",hour:"2-digit",minute:"2-digit",year:"numeric",month:"2-digit",day:"2-digit"});
export function romeMinute(now){const p=fmt.formatToParts(now);return Number(p.find(x=>x.type==="hour").value)*60+Number(p.find(x=>x.type==="minute").value);}
export function dueChecks(now){const m=romeMinute(now);return plans.flatMap(plan=>{const slot=plan.slots.find(s=>m-s>=2&&m-s<120);return slot===undefined?[]:[{...plan,slot,age:m-slot,since:new Date(Math.floor(now.getTime()/60000)*60000-(m-slot)*60000),key:now.toISOString().slice(0,10)+":"+plan.file+":"+slot}];});}
// Retry solo a +2,+7,+12,+22,+42,+72 (cron */5): niente dispatch a ogni giro.
export const RETRY_AGES=[2,7,12,22,42,72];
export function shouldAttempt(age){return RETRY_AGES.some(a=>age>=a&&age<a+2);}
const active=r=>["queued","in_progress","waiting","requested","pending"].includes(r.status);
// Run copre slot solo se attivo recente o concluso success; fallito/no-op
// schedulato NON copre: si ritenta (guard sessione downstream anti-duplicati).
export function coversSlot(r,since,now){const t=Date.parse(r.created_at);if(t<since.getTime())return false;if(active(r))return now.getTime()-t<90*60000;return r.conclusion==="success";}
export async function recover(now,env,send=fetch){
 const due=dueChecks(now).filter(p=>shouldAttempt(p.age));if(!due.length)return[];
 if(!env.GITHUB_TOKEN){console.error("GENZONE_TRIGGER_ALERT no_token");return[];}
 const headers={"Authorization":"Bearer "+env.GITHUB_TOKEN,"Accept":"application/vnd.github+json","User-Agent":"GENZONE-trigger","X-GitHub-Api-Version":"2022-11-28"};
 const actions=[];
 async function runs(file){const res=await send(ROOT+file+"/runs?branch=main&per_page=20",{headers,redirect:"error"});if(!res.ok)throw Error("lookup HTTP "+res.status+" "+file);const d=await res.json();if(!Array.isArray(d.workflow_runs))throw Error("bad runs "+file);return d.workflow_runs;}
 async function alert(plan,msg){console.error("GENZONE_TRIGGER_ALERT",plan.key,msg);
   if(env.ALERT_WEBHOOK){try{await send(env.ALERT_WEBHOOK,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:"Gen Zone trigger: "+plan.key+" "+msg})});}catch{}}}
 for(const plan of due){
  try{
   const current=await runs(plan.file);
   if(current.some(r=>coversSlot(r,plan.since,now))){console.log("GENZONE_TRIGGER_COVERED",plan.key);continue;}
   const t0=now.getTime();
   const res=await send(ROOT+plan.file+"/dispatches",{method:"POST",headers:{...headers,"Content-Type":"application/json"},redirect:"error",body:JSON.stringify({ref:"main",...(plan.inputs?{inputs:plan.inputs}:{})})});
   if(!res.ok)throw Error("dispatch HTTP "+res.status+" "+plan.file);
   // Receipt: run workflow_dispatch creato dopo t0-60s deve esistere.
   const after=await runs(plan.file);
   const receipt=after.find(r=>r.event==="workflow_dispatch"&&Date.parse(r.created_at)>=t0-60000);
   if(!receipt){await alert(plan,"dispatch senza receipt, retry prossimo giro");continue;}
   console.log("GENZONE_TRIGGER_RECEIPT",plan.key,receipt.id||receipt.html_url||"ok");
   actions.push(plan.file);
  }catch(e){await alert(plan,String(e?.message||"failed").slice(0,160));}
 }
 return actions;
}
export default{async scheduled(_c,env){await recover(new Date(),env);},fetch(){return new Response("Not found",{status:404});}};
