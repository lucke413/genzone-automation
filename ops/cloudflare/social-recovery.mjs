// GENZONE independent recovery. Only authenticated GitHub Actions dispatches.
// Never call the AI providers or social APIs from Cloudflare.
const ROOT = "https://api.github.com/repos/lucke413/genzone-automation/actions/workflows/";
const editorial = "genzone-gemini-editorial.yml";
const publisher = "genzone-publish-now.yml";
const social = "genzone-social-batch.yml";
const watchdog = "genzone-editorial-watchdog.yml";
const instagram = "genzone-instagram.yml";
// 30/12 regime: editorial 06/12/18 Rome limit 8, watchdog +25m,
// Instagram 08/13/19:30 Rome. Dispatch only if no run since slot.
const plans = [
  {file:editorial, slots:[360,720,1080], inputs:{limit:"8",mode:"daily",recover_now:"true",private_research:"false"}},
  {file:watchdog, slots:[385,745,1105]},
  {file:publisher, slots:[420,780,1140], upstream:[editorial], inputs:{mode:"schedule"}},
  {file:instagram, slots:[480,780,1170]},
  {file:social, slots:[643,913,1213], upstream:[publisher]}
];
const formatter = new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Rome",hourCycle:"h23",hour:"2-digit",minute:"2-digit"});
export function dueChecks(now) {
  const local=formatter.formatToParts(now);
  const minute=Number(local.find(x=>x.type==="hour").value)*60+Number(local.find(x=>x.type==="minute").value);
  return plans.flatMap(plan=>{
    const slot=plan.slots.find(s=>minute-s>=10 && minute-s<55);
    return slot===undefined?[]:[{...plan, since:new Date(Math.floor(now.getTime()/60000)*60000-(minute-slot)*60000)}];
  });
}
function active(run) {
  return ["queued","in_progress","waiting","requested","pending"].includes(run.status);
}
export async function recover(now,env,send=fetch) {
  const due=dueChecks(now);
  if (!due.length)return [];
  if (!env.GITHUB_TOKEN) {
    console.warn("GENZONE_RECOVERY: GITHUB_TOKEN not configured; no dispatch");
    return [];
  }
  const headers={"Authorization":"Bearer "+env.GITHUB_TOKEN,"Accept":"application/vnd.github+json","User-Agent":"GENZONE-recovery","X-GitHub-Api-Version":"2022-11-28"};
  const cache=new Map(), actions=[];
  async function runs(file) {
    if(cache.has(file))return cache.get(file);
    const res=await send(ROOT+file+"/runs?branch=main&per_page=10",{headers,redirect:"error"});
    if(!res.ok)throw Error("GitHub run lookup HTTP "+res.status+" "+file);
    const data=await res.json();
    if(!Array.isArray(data.workflow_runs)||!Number.isInteger(data.total_count)||data.workflow_runs.some(r=>!r||!Number.isFinite(Date.parse(r.created_at))||typeof r.status!=="string"))throw Error("Unexpected GitHub run response");
    if(data.total_count>0&&!data.workflow_runs.length)throw Error("Incomplete GitHub run response");
    cache.set(file,data.workflow_runs);
    return data.workflow_runs;
  }
  for(const plan of due) {
    try {
      const current=await runs(plan.file);
      if(current.some(r=>active(r)||Date.parse(r.created_at)>=plan.since.getTime()))continue;
      let upstreamBusy=false;
      for(const parent of plan.upstream||[])if((await runs(parent)).some(active))upstreamBusy=true;
      if(upstreamBusy)continue;
      // No blind retry on a completed failure. A later normal slot can recover.
      const res=await send(ROOT+plan.file+"/dispatches",{method:"POST",headers:{...headers,"Content-Type":"application/json"},redirect:"error",body:JSON.stringify({ref:"main",...(plan.inputs?{inputs:plan.inputs}:{})})});
      if(!res.ok)throw Error("GitHub dispatch HTTP "+res.status+" "+plan.file);
      // Avoid downstream duplication in the same invocation.
      cache.set(plan.file,[{status:"queued",created_at:now.toISOString()},...current]);
      actions.push(plan.file);
      console.log("GENZONE_RECOVERY_DISPATCH:",plan.file,plan.since.toISOString());
    } catch (e) {
      // Only controlled error summaries; do not log response bodies or headers.
      console.warn("GENZONE_RECOVERY_CHECK_FAILED:",plan.file,String(e?.message||"request failed").slice(0,160));
    }
  }
  return actions;
}
export default {
  async scheduled(_controller,env){await recover(new Date(),env);},
  fetch(){return new Response("Not found",{status:404});}
};
