#!/usr/bin/env python3
"""GENZONE V16: STRICT LocalWP publisher, with media-rich editorial gate."""
import argparse
import json
import os
from pathlib import Path
from v16_editorial_gate import fail_reasons
from localwp_publish import run

ROOT=Path(__file__).resolve().parents[1]
V16_DRAFTS=ROOT/"content/v16-drafts"

def validate_directory(folder):
    files=sorted(folder.glob("*.json")) if folder.exists() else []
    if not files:
        raise RuntimeError("No V16 editorial articles prepared: nothing can be published")
    approved=0
    failures=[]
    for path in files:
        try:
            article=json.loads(path.read_text(encoding="utf-8"))
            if article.get("publication",{}).get("status")!="approved":
                continue
            approved+=1
            errors=fail_reasons(article)
            if errors:failures.append(path.name+": "+"; ".join(errors))
        except (ValueError,TypeError) as err:
            failures.append(path.name+": "+str(err))
    if failures:
        raise RuntimeError("V16 publication gate blocked: "+" | ".join(failures))
    if not approved:
        raise RuntimeError("V16 has no fully approved articles ready for publication")
    return approved

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("check","draft","publish"),default="check")
    parser.add_argument("--confirm-live",action="store_true")
    parser.add_argument("--url",default=os.environ.get("WP_URL"))
    parser.add_argument("--username",default=os.environ.get("WP_USER"))
    parser.add_argument("--password",default=os.environ.get("WP_APP_PASSWORD"))
    args=parser.parse_args()
    args.drafts=str(V16_DRAFTS)
    args.offer_create_categories=False
    if args.mode in ("publish","draft"):
        validate_directory(V16_DRAFTS)
    else:
        files=list(V16_DRAFTS.glob("*.json")) if V16_DRAFTS.exists() else []
        print("V16 editorial dossiers prepared:",len(files))
        if not files:print("No publication can start before new factual/media-rich stories are prepared.")
    if args.mode!="check":
        run(args)

if __name__=="__main__":main()
