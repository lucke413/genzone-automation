#!/usr/bin/env python3
"""Deploy only the already-created GENZONE recovery Worker, using its scoped Cloudflare credential.
Never print secrets, raw settings, API response bodies, or request headers.
No plan changes, AI calls, or credential minting.
"""
import json
import os
import re
import sys
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

WORKER = "genzone-recovery"
CRON = "*/5 * * * *"
ROOT = Path(__file__).resolve().parents[1]

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def dedicated_token():
    """Normalize clipboard wrappers, not the credential itself; never print it."""
    token=os.environ.get("GENZONE_RECOVERY_GITHUB_TOKEN","").strip().lstrip("\ufeff").strip()
    if len(token)>=2 and token[0]==token[-1] and token[0] in ("'", '"'):
        token=token[1:-1].strip()
    if token.lower().startswith("bearer "):
        token=token[7:].strip()
    if not token:
        raise RuntimeError("Dedicated GitHub credential absent from Actions secrets")
    if len(token)>1024 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in token):
        raise RuntimeError("Dedicated GitHub credential contains invalid characters; no transfer")
    if token.startswith(("ghp_","gho_","ghu_","ghs_","ghr_")):
        raise RuntimeError("Non-dedicated GitHub token type; persistent transfer prohibited")
    return token

def github_headers(token):
    return {"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
            "X-GitHub-Api-Version":"2022-11-28","User-Agent":"GENZONE-recovery-deploy"}

def validate_github(token,opener):
    root="https://api.github.com/repos/lucke413/genzone-automation/actions/workflows/genzone-social-batch.yml"
    try:
        with opener.open(Request(root,headers=github_headers(token)),timeout=20) as resp:
            check=json.loads(resp.read(65536))
            if resp.headers.get("X-OAuth-Scopes","").strip():
                raise RuntimeError("GitHub token exposes OAuth scopes; persistent transfer prohibited")
        if check.get("path")!=".github/workflows/genzone-social-batch.yml":
            raise RuntimeError("Dedicated GitHub credential did not confirm expected workflow")
    except HTTPError as exc:
        raise RuntimeError(f"Dedicated GitHub credential read HTTP {exc.code}; no transfer") from None
    except (URLError,TimeoutError,ValueError):
        raise RuntimeError("Dedicated GitHub credential read request failed; no transfer") from None
    print("GITHUB_RECOVERY_CREDENTIAL: API read verified; "+("fine-grained format" if token.startswith("github_pat_") else "opaque format")+"; no OAuth scopes reported",flush=True)
    return root

def main():
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not re.fullmatch(r"[a-fA-F0-9]{32}", account) or not token:
        raise RuntimeError("Cloudflare account ID or API token unavailable")
    base = f"https://api.cloudflare.com/client/v4/accounts/{account}/workers/scripts/{WORKER}"
    opener = build_opener(NoRedirect())
    def api(method, path, body=None, content_type="application/json"):
        headers={"Authorization":"Bearer "+token,"Content-Type":content_type,"Accept":"application/json"}
        if isinstance(body,(dict,list)):
            body=json.dumps(body).encode()
        try:
            with opener.open(Request(base+path,data=body,method=method,headers=headers),timeout=30) as resp:
                data=json.loads(resp.read(2_000_001))
        except HTTPError as exc:
            codes=[]
            try:
                codes=[x.get("code") for x in json.loads(exc.read(65536)).get("errors",[]) if type(x.get("code")) is int]
            except (ValueError,TypeError,AttributeError):pass
            raise RuntimeError(f"Cloudflare {method} {path or 'worker'} HTTP {exc.code}; codes={codes}") from None
        except (URLError,TimeoutError,ValueError):
            raise RuntimeError(f"Cloudflare {method} {path or 'worker'} connection or response failed") from None
        if data.get("success") is not True:
            raise RuntimeError(f"Cloudflare {method} {path or 'worker'} not confirmed")
        return data.get("result")
    settings=api("GET","/settings")
    if not isinstance(settings,dict) or not isinstance(settings.get("bindings",[]),list):
        raise RuntimeError("Existing Worker settings not verified; no deployment")
    bindings=settings.get("bindings",[])
    if any(b.get("name")!="GITHUB_TOKEN" or b.get("type")!="secret_text" for b in bindings):
        raise RuntimeError("Unexpected existing Worker bindings; no overwrite")
    cron=api("GET","/schedules")
    if not isinstance(cron,dict) or not isinstance(cron.get("schedules"),list):
        raise RuntimeError("Existing Cron configuration not verified")
    if any(s.get("cron")!=CRON for s in cron["schedules"]):
        raise RuntimeError("Existing unexpected Cron configuration; no overwrite")
    # A staged fine-grained GitHub credential is optional if the Worker already has one.
    # It is sent only to this Worker via Cloudflare's secret API, never printed.
    # Always rotate: existing binding may hold revoked/expired token (30/12 bug)
    staged=dedicated_token()
    validate_github(staged,opener)
    print("CLOUDFLARE_WORKER_ACCESS: confirmed",flush=True)
    metadata={"main_module":"worker.mjs","compatibility_date":"2025-01-01",
              "bindings":[],"keep_bindings":["secret_text"],"observability":{"enabled":True}}
    boundary="genzone-"+uuid.uuid4().hex
    source=(ROOT/"ops/cloudflare/social-recovery.mjs").read_bytes()
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n".encode()
          +json.dumps(metadata).encode()
          +f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"worker.mjs\"; filename=\"worker.mjs\"\r\nContent-Type: application/javascript+module\r\n\r\n".encode()
          +source+f"\r\n--{boundary}--\r\n".encode())
    api("PUT","",body,"multipart/form-data; boundary="+boundary)
    print("CLOUDFLARE_WORKER_CODE: deployed",flush=True)
    api("PUT","/secrets",{"name":"GITHUB_TOKEN","type":"secret_text","text":staged})
    final=api("GET","/settings")
    present=any(b.get("name")=="GITHUB_TOKEN" and b.get("type")=="secret_text" for b in final.get("bindings",[]))
    if not present:
        raise RuntimeError("Persistent Worker secret not confirmed; Cron not configured")
    api("POST","/subdomain",{"enabled":False,"previews_enabled":False})
    visibility=api("GET","/subdomain")
    if not isinstance(visibility,dict) or visibility.get("enabled") is not False or visibility.get("previews_enabled") is not False:
        raise RuntimeError("Public Worker visibility not confirmed disabled")
    print("CLOUDFLARE_WORKER_PUBLIC_ENDPOINT: disabled",flush=True)
    api("PUT","/schedules",[{"cron":CRON}])
    confirmed=api("GET","/schedules")
    if not isinstance(confirmed,dict) or [x.get("cron") for x in confirmed.get("schedules",[])]!=[CRON]:
        raise RuntimeError("Cron configuration not confirmed")
    print("CLOUDFLARE_CRON: confirmed "+CRON,flush=True)
    print("CLOUDFLARE_GITHUB_SECRET: present; live dispatch still to verify",flush=True)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f:
            f.write("### Cloudflare recovery\n- Worker code deployed\n- Public endpoint disabled\n- Cron verified: every 5 minutes\n- GitHub persistent secret: "+("rotated and API-read verified" if present else "missing; no dispatch until configured")+"\n")

def verify_dispatch():
    # One real social recovery, not a synthetic publish. Its existing pause,
    # verified public-post gates, concurrency and ledgers remain authoritative.
    token=dedicated_token()
    opener=build_opener(NoRedirect())
    root=validate_github(token,opener)
    headers=github_headers(token)
    try:
        with opener.open(Request(root+"/runs?branch=main&per_page=10",headers=headers),timeout=20) as resp:
            recent=json.loads(resp.read(2_000_001))
        rows=recent.get("workflow_runs")
        if not isinstance(rows,list) or not isinstance(recent.get("total_count"),int):
            raise RuntimeError("Unexpected GitHub runs response")
        if any(x.get("status") in {"queued","in_progress","waiting","requested","pending"} for x in rows):
            print("GENZONE_LIVE_DISPATCH: deferred; social run already active",flush=True)
            return
        body=json.dumps({"ref":"main"}).encode()
        with opener.open(Request(root+"/dispatches",data=body,method="POST",
                                 headers={**headers,"Content-Type":"application/json"}),timeout=20) as resp:
            if resp.status not in (200,201,204):
                raise RuntimeError("GitHub dispatch response not confirmed")
        print("GENZONE_LIVE_DISPATCH: accepted; social outcome to verify separately",flush=True)
    except HTTPError as exc:
        raise RuntimeError(f"GitHub recovery dispatch HTTP {exc.code}") from None
    except (URLError,TimeoutError,ValueError):
        raise RuntimeError("GitHub recovery dispatch request failed") from None

if __name__=="__main__":
    try:
        if sys.argv[1:]==["--verify-dispatch"]:verify_dispatch()
        elif not sys.argv[1:]:main()
        else:raise RuntimeError("Unknown argument")
    except RuntimeError as exc:
        print("CLOUDFLARE_DEPLOY_BLOCKED:",str(exc),file=sys.stderr,flush=True)
        sys.exit(1)
