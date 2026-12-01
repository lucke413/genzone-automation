// Optional independent recovery trigger for Cloudflare Workers Free.
// Deploy separately; GITHUB_TOKEN must be a scoped secret, never in source.
// No HTTP endpoint and no publishing credentials. GitHub retains the existing ledgers.
const REPO = "lucke413/genzone-automation";
const WORKFLOW = "genzone-social-batch.yml";
const SLOTS = [643, 773, 913, 1073, 1213, 1313]; // Rome local minute of day
export function recoverySlot(now) {
  const local = new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/Rome",hourCycle:"h23",hour:"2-digit",minute:"2-digit"}).formatToParts(now);
  const minute = Number(local.find(x=>x.type==="hour").value)*60+Number(local.find(x=>x.type==="minute").value);
  const slot = SLOTS.find(s=>minute-s>=20 && minute-s<50);
  return slot === undefined ? null : new Date(Math.floor(now.getTime()/60000)*60000-(minute-slot)*60000);
}
export default {
  async scheduled(controller, env) {
    const now = new Date();
    const slot = recoverySlot(now);
    if (!slot) return;
    if (!env.GITHUB_TOKEN) throw new Error("Missing scoped GitHub token");
    const headers = {"Authorization":"Bearer "+env.GITHUB_TOKEN,"Accept":"application/vnd.github+json","User-Agent":"GENZONE-recovery","X-GitHub-Api-Version":"2022-11-28"};
    const endpoint = "https://api.github.com/repos/"+REPO+"/actions/workflows/"+WORKFLOW;
    // Do not dispatch if GitHub already created a run for this slot, even a failed one.
    // Avoid blind retries, and let the next normal batch handle recoverable failures.
    const params = new URLSearchParams({branch:"main",created:">="+slot.toISOString(),per_page:"1"});
    const res = await fetch(endpoint+"/runs?"+params,{headers});
    if (!res.ok) throw new Error("GitHub run lookup HTTP "+res.status);
    const data = await res.json();
    if (!Array.isArray(data.workflow_runs) || typeof data.total_count !== "number") throw new Error("Unexpected GitHub response");
    if (data.total_count>0 || data.workflow_runs.length>0) return;
    // At most one dispatch request per invocation. A later check re-reads GitHub first.
    const sent = await fetch(endpoint+"/dispatches",{method:"POST",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify({ref:"main"})});
    if (!sent.ok) throw new Error("GitHub dispatch HTTP "+sent.status);
    console.log("Recovery requested for "+slot.toISOString());
  }
};
