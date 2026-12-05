"""Read-only Groq access probe. Never print keys, response bodies or arbitrary headers."""
import json
import os
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError, URLError

URL="https://api.groq.com/openai/v1/models"
MODEL="openai/gpt-oss-120b"
KNOWN_CODES={"model_permission_blocked_org","model_permission_blocked_project",
             "invalid_api_key","permission_denied","insufficient_quota","rate_limit_exceeded",
             "organization_restricted","organization_disabled","project_restricted",
             "project_disabled","model_not_found","model_decommissioned","unsupported_country_region_territory"}
KNOWN_TYPES={"permissions_error","authentication_error","invalid_request_error","rate_limit_error","server_error","forbidden"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def error_detail(exc):
    """Report only fixed known identifiers; never log the raw provider payload."""
    try:
        raw=exc.read(65536)
        e=json.loads(raw).get("error",{})
        if not isinstance(e,dict):raise ValueError()
        code=e.get("code")
        kind=e.get("type")
        return {"code":code if isinstance(code,str) and code in KNOWN_CODES else "not_recognized",
                "type":kind if isinstance(kind,str) and kind in KNOWN_TYPES else "not_recognized",
                "format":"json"}
    except (ValueError,TypeError,AttributeError,OSError):
        return {"code":"not_recognized","type":"not_recognized","format":"non_json_or_unavailable"}

def probe(key,opener=None):
    opener=opener or build_opener(NoRedirect())
    req=Request(URL,headers={"Authorization":"Bearer "+key,"Accept":"application/json","User-Agent":"GENZONE-Groq-Access/1.0"})
    try:
        with opener.open(req,timeout=20) as r:
            raw=r.read(1_000_001)
            if len(raw)>1_000_000:raise ValueError("Oversized metadata")
            data=json.loads(raw)
            rows=data.get("data")
            if not isinstance(rows,list):raise ValueError("Invalid metadata")
            ids={r.get("id") for r in rows if isinstance(r,dict) and isinstance(r.get("id"),str)}
        return {"http":200,"model_list_readable":True,"target_listed":MODEL in ids,
                "alternate_listed":"openai/gpt-oss-20b" in ids,
                "generation_tested":False}
    except HTTPError as exc:
        return {"http":exc.code,"model_list_readable":False,"generation_tested":False,**error_detail(exc)}
    except (URLError,TimeoutError,ConnectionError,ValueError,TypeError,AttributeError,OSError):
        return {"http":None,"model_list_readable":False,"generation_tested":False,"code":"transport_or_response_error"}

def main():
    key=os.environ.get("GROQ_API_KEY","").strip()
    if not key or os.environ.get("GENZONE_GROQ_ENABLED")!="true" or os.environ.get("GENZONE_MULTI_AI_FREE_CONFIRMED")!="true":
        print("GROQ ACCESS PROBE: disabled or missing authorized configuration",flush=True)
        return 2
    result=probe(key)
    print("GROQ ACCESS PROBE:",json.dumps(result,sort_keys=True),flush=True)
    return 0 if result.get("model_list_readable") and result.get("target_listed") else 1

if __name__=="__main__":
    raise SystemExit(main())
