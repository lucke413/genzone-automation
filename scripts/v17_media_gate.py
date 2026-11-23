#!/usr/bin/env python3
"""Release gate for Gen-Zone media-first prospective news.

Only editorially verified photo licenses, subject identity and tested official
inline embed playback make a lead eligible. A partial corpus may yield fewer
than 15 posts; never fill gaps with generic art or unrelated links.
"""
import argparse
import json
from pathlib import Path

def is_ready(lead, dossier):
    if not isinstance(dossier,dict):return False
    image=dossier.get("cover",{})
    inside=dossier.get("inside",{})
    social=dossier.get("social",{})
    # Two actual images, or one photograph plus a TESTED playable official embed.
    photo_ok=(isinstance(image,dict)
         and image.get("license_verified") is True
         and image.get("exact_subject_verified") is True
         and image.get("local_wp_media_id",0)>0
         and bool(image.get("credit")) and bool(image.get("source_url")))
    inline_ok=(isinstance(inside,dict)
         and inside.get("license_verified") is True
         and inside.get("exact_subject_verified") is True
         and inside.get("local_wp_media_id",0)>0
         and bool(inside.get("credit")) and bool(inside.get("source_url")))
    player_ok=(isinstance(social,dict)
         and social.get("official_account_verified") is True
         and social.get("relevant_to_story") is True
         and social.get("embed_tested_on_localwp") is True
         and social.get("playable_inline") is True
         and social.get("url","").startswith("https://"))
    checks=dossier.get("review",{})
    editorial_ok=(isinstance(checks,dict) and
          all(checks.get(key) is True for key in ("primary_sources_verified",
              "original_text_approved","media_rights_approved","facts_checked",
              "editor_approved")))
    return photo_ok and (inline_ok or player_ok) and editorial_ok

def choose(pool,approved,limit=15):
    output=[]
    missing=[]
    for item in pool:
        dossier=approved.get(item.get("id"),{})
        if is_ready(item,dossier):
            output.append({"candidate":item,"media_dossier":dossier})
        else:
            missing.append({"id":item.get("id"),"headline":item.get("source_title"),
                "state":"awaiting_verified_multimedia"})
        if len(output)>=limit:break
    return output,missing

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--pool",required=True,type=Path)
    parser.add_argument("--approvals",type=Path,default=Path("config/v17_media_approvals.json"))
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    pool=json.loads(args.pool.read_text(encoding="utf-8"))
    if not isinstance(pool,list):parser.error("pool must be a JSON list")
    approvals=json.loads(args.approvals.read_text(encoding="utf-8")) if args.approvals.is_file() else {}
    if not isinstance(approvals,dict):parser.error("approvals must be a mapping")
    selected,blocked=choose(pool,approvals)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"verified-for-editorial-production.json").write_text(
      json.dumps(selected,ensure_ascii=False,indent=2),encoding="utf-8")
    (args.output/"awaiting-multimedia.json").write_text(
      json.dumps(blocked,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Candidates:",len(pool),"verified media-first production leads:",len(selected),
          "awaiting media/rights:",len(blocked))
    print("This tool prepares research leads. It NEVER creates or publishes posts.")

if __name__=="__main__":main()
