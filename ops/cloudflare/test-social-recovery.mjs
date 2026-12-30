import test from "node:test";
import assert from "node:assert/strict";
import {dueChecks,recover} from "./social-recovery.mjs";
const response=(rows=[])=>({ok:true,status:200,json:async()=>({total_count:rows.length,workflow_runs:rows})});
test("Rome schedules are DST-safe and no checks outside bounded windows",()=>{
  for(const time of ["2026-12-03T10:15:00Z","2027-07-01T09:15:00Z"]){
    const checks=dueChecks(new Date(time));
    assert.deepEqual(checks.map(x=>x.file),["genzone-social-batch.yml"]);
  }
  assert.equal(dueChecks(new Date("2026-12-03T03:00:00Z")).length,0);
});
test("missing secret cannot make requests",async()=>{
  assert.deepEqual(await recover(new Date("2026-12-03T10:15:00Z"),{},()=>{throw Error("unexpected network");}),[]);
});
test("dispatch only missing run; do not retry failed, queued, active or successful run",async()=>{
  const now=new Date("2026-12-03T10:15:00Z");
  const env={GITHUB_TOKEN:"test-only"};
  for(const status of ["completed","queued","in_progress"]){
    let writes=0;
    const out=await recover(now,env,async(url,init)=>{
      if(init.method==="POST"){writes++;return {ok:true,status:204};}
      return response([{status,created_at:"2026-12-03T09:44:00Z",conclusion:"failure"}]);
    });
    assert.equal(writes,0);assert.deepEqual(out,[]);
  }
  let posts=[];
  const out=await recover(now,env,async(url,init)=>{
    if(init.method==="POST"){posts.push({url,body:JSON.parse(init.body)});return {ok:true,status:204};}
    return response();
  });
  assert.deepEqual(out,["genzone-social-batch.yml"]);
  assert.equal(posts.length,1);
  assert.deepEqual(posts[0].body,{ref:"main"});
});
test("active upstream blocks a duplicate downstream recovery",async()=>{
  const out=await recover(new Date("2026-12-03T10:15:00Z"),{GITHUB_TOKEN:"test-only"},async(url,init)=>{
    assert.notEqual(init.method,"POST");
    return url.includes("genzone-publish-now.yml")?response([{status:"in_progress",created_at:"2026-12-03T09:20:00Z"}]):response();
  });
  assert.deepEqual(out,[]);
});
test("editorial and publisher use existing policy inputs",async()=>{
  const env={GITHUB_TOKEN:"test-only"};
  for(const [stamp,file,inputs] of [
    ["2026-12-03T05:45:00Z","genzone-gemini-editorial.yml",{limit:"8",mode:"daily",recover_now:"true",private_research:"false"}],
    ["2026-12-03T07:15:00Z","genzone-instagram.yml",undefined]
  ]){
    const writes=[];
    await recover(new Date(stamp),env,async(url,init)=>{
      if(init.method==="POST"){writes.push([url,JSON.parse(init.body)]);return {ok:true,status:204};}
      return response();
    });
    const hit=writes.find(w=>w[0].endsWith(file+"/dispatches"));
    assert.ok(hit,file+" dispatched");
    assert.deepEqual(hit[1].inputs,inputs);
  }
});
