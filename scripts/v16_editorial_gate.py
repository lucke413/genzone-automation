#!/usr/bin/env python3
"""GENZONE V16: fail-closed Webboh-like editorial/media acceptance gate.

Editorial *principles* only: direct youth-pop reporting, original writing,
actual subjects, source attribution, not a copy of Webboh articles/design.
Never publishes or generates unverified celebrity rumours.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from article_media import photo_issues, media_issues, supported_provider_url

GOSSIP_CATEGORIES={"People & Gossip","Amore & Vita"}
VALID_CONTENT={"news","evergreen"}
REQUIRED_MEDIA_TYPES={"official_video","official_social_post","inline_image","audio_clip",
                      "audio_interview","official_audio","video_file"}
GOSSIP_WORDS=re.compile(r"\b(?:flirt|coppia|fidanzat[oi]|crisi|bacio|amore|litigio|amici|reality|creator|vip|romance|relazione)\b",re.I)
COPY_PATTERNS=("secondo webboh", "webboh scrive", "webboh ha pubblicato")
AMAZON_DOMAINS={"amazon.it","www.amazon.it"}

def fail_reasons(article):
    issues=[]
    title=article.get("headline","")
    if article.get("type") not in VALID_CONTENT:issues.append("invalid editorial article type")
    if not isinstance(title,str) or len(title)<22 or len(title)>125:
        issues.append("headline must be direct, original and 22–125 characters")
    if title and (title.isupper() or title.count("!")>1):
        issues.append("headline cannot be all caps or sensational repetition")
    body=article.get("body","")
    if not isinstance(body,str) or len(re.findall(r"\b\w+\b",body))<200:
        issues.append("article text requires at least 200 meaningful words")
    if isinstance(body,str) and any(x in body.casefold() for x in COPY_PATTERNS):
        issues.append("do not reproduce another publisher's text")
    sources=article.get("sources")
    if not isinstance(sources,list) or not sources:
        issues.append("missing attributed sources")
    else:
        primary=0
        for src in sources:
            if not isinstance(src,dict):issues.append("invalid source object");continue
            u=urlsplit(str(src.get("url","")))
            if u.scheme!="https" or not u.hostname or u.username or u.password:
                issues.append("source URL must be a direct HTTPS public source")
            if src.get("role")=="primary":primary+=1
        if article.get("type")=="news" and not primary:
            issues.append("news requires an original/primary source")
    photo=article.get("photo",{})
    if not isinstance(photo,dict) or photo.get("status")!="cleared":
        issues.append("V16 production article needs a licensed real subject-specific cover; do not use generic placeholders")
    else:
        issues.extend(photo_issues(photo))
        if not str(photo.get("subject","")).strip():
            issues.append("licensed cover requires the exact depicted subject")
        if not str(photo.get("license_url","")).startswith("https://"):
            issues.append("cover requires a valid rights/permission source")
    media=article.get("media",[])
    issues.extend(media_issues(media))
    for item in media if isinstance(media,list) else []:
        if not isinstance(item,dict):continue
        if item.get("type") not in REQUIRED_MEDIA_TYPES:continue
        if item.get("status") not in ("cleared","reviewed"):
            issues.append("unreviewed media cannot be included in production")
        if item.get("type") in ("official_video","official_social_post","official_audio") and not item.get("official_account_confirmed"):
            issues.append("external official embeds need account verification")
    if article.get("category") in GOSSIP_CATEGORIES:
        if not article.get("subject_people"):
            issues.append("VIP/gossip article requires named subject_people")
        if article.get("rumor") and not article.get("rumor_disclaimer"):
            issues.append("unconfirmed relationship rumours must be clearly identified as unconfirmed")
    if article.get("publication",{}).get("status")!="approved":
        issues.append("editorial approval required")
    review=article.get("review",{})
    for key in ("facts_checked","rights_checked","originality_checked","editor_approved"):
        if review.get(key) is not True:issues.append(key+" is not approved")
    affiliate=article.get("amazon")
    if affiliate:
        if not isinstance(affiliate,list):issues.append("amazon must be a list")
        else:
            for offer in affiliate:
                if not isinstance(offer,dict):issues.append("invalid Amazon offer");continue
                asin=offer.get("asin","")
                if not isinstance(asin,str) or not re.fullmatch(r"[A-Z0-9]{10}",asin):
                    issues.append("Amazon requires a valid ten-character ASIN")
                if not offer.get("relevance_confirmed") or not offer.get("affiliate_disclosure"):
                    issues.append("Amazon must be relevant and clearly disclosed as sponsored")
                if offer.get("price") is not None or offer.get("discount") is not None:
                    issues.append("do not reproduce unverified Amazon prices or discounts")
    return issues

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,default=ROOT/"drafts")
    a=p.parse_args()
    bad=0
    items=list(a.directory.glob("*.json")) if a.directory.exists() else []
    for file in items:
        try:
            article=json.loads(file.read_text(encoding="utf-8"))
            errors=fail_reasons(article)
        except (ValueError,TypeError) as exc:
            errors=[str(exc)]
        if errors:
            bad+=1
            print("BLOCK",file.name,"; ".join(errors))
        else:print("READY",file.name)
    print(f"V16 reviewed {len(items)} articles; blocked {bad}")
    if bad:raise SystemExit(1)

if __name__=="__main__":main()
