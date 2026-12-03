#!/usr/bin/env python3
"""Signed SEO metadata inventory and missing-only repair; no title/text/date changes."""
import argparse
import json
import os
from collections import Counter
from pathlib import Path
from genzone_bridge import request

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("audit","repair"),default="audit")
    parser.add_argument("--daily",action="store_true")
    args=parser.parse_args()
    secret=os.environ.get("GENZONE_BRIDGE_SECRET","").strip()
    ping=request("ping",{},secret)
    print("SEO_KEYWORD_BRIDGE:",json.dumps({"seo_revision":ping.get("seo_revision"),"seo_provider":ping.get("seo_provider"),"authenticated":ping.get("ok") is True}),flush=True)
    if ping.get("ok") is not True or ping.get("seo_revision")!=1 or ping.get("seo_provider") not in {"yoast","rank_math"}:
        print("SEO_KEYWORD_AUDIT_BLOCKED: installed bridge lacks verified focus keyword support or a single supported SEO provider",flush=True)
        return 2
    all_rows=[];page=1
    while page is not None:
        if page>100:raise RuntimeError("SEO inventory exceeds bounded scope; report incomplete")
        result=request("seo-keyword-inventory",{"mode":args.mode,"page":page,"daily":args.daily},secret)
        if result.get("ok") is not True or result.get("provider")!=ping["seo_provider"] or not isinstance(result.get("rows"),list):
            raise RuntimeError("SEO inventory response not confirmed")
        if result.get("skipped_daily") is True:
            print("SEO_KEYWORD_AUDIT: already completed today",flush=True)
            return 0
        all_rows.extend(result["rows"])
        next_page=result.get("next_page")
        if next_page is not None and next_page!=page+1:raise RuntimeError("SEO pagination invalid")
        page=next_page
    if len({r["id"] for r in all_rows})!=len(all_rows):raise RuntimeError("SEO inventory duplicate IDs")
    counts=Counter(r["keyword_state"] for r in all_rows)
    report={"provider":ping["seo_provider"],"mode":args.mode,"checked":len(all_rows),"counts":dict(counts),"rows":all_rows}
    Path("build").mkdir(exist_ok=True)
    Path("build/seo-focus-keywords.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SEO_KEYWORD_SUMMARY:",json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False),flush=True)
    print("SEO_KEYWORD_NEEDS_REVIEW:",json.dumps([r for r in all_rows if r["keyword_state"] in {"missing","manual_review"}],ensure_ascii=False),flush=True)
    return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except (RuntimeError,ValueError,TypeError,KeyError) as e:
        print("SEO_KEYWORD_AUDIT_FAILED:",str(e),flush=True)
        raise SystemExit(1)
