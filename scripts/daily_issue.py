#!/usr/bin/env python3
"""Produce private editorial plans from draft articles. Never publishes."""
import argparse
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"Trend & Viral","People & Gossip","Musica","Cinema & TV","Moda","Beauty",
              "Lifestyle","Amore & Vita","Game & Tech","Manga & Libri","Quiz & Curiosità"}

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def check(article, rules):
    errors = []
    for field in rules["requires"]:
        if field not in article:
            errors.append("missing " + field)
    if errors:
        return errors
    if article["category"] not in CATEGORIES:
        errors.append("unknown category")
    if article["type"] not in ("news","evergreen"):
        errors.append("unknown type")
    if len(article["headline"]) < 18 or len(article["headline"]) > 140:
        errors.append("unacceptable title length")
    if len(article["headline_alternatives"]) < 2:
        errors.append("missing alternative headlines")
    words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", article["body"]))
    if words < rules["min_words_" + article["type"]]:
        errors.append("article body too short")
    if not isinstance(article["sources"], list) or not article["sources"]:
        errors.append("missing sources")
    if article["type"] == "news" and not any(s.get("role") == "primary" for s in article["sources"]):
        errors.append("news lacks primary source")
    for s in article["sources"]:
        if s.get("role") not in ("primary","secondary","context_only","original_advice"):
            errors.append("unrecognized source role")
        if s.get("role") != "original_advice":
            u = urlparse(s.get("url",""))
            if u.scheme != "https" or not u.hostname:
                errors.append("invalid source URL")
    if article["publication"]["status"] not in rules["review_states"]:
        errors.append("invalid publication status")
    if re.search(r"\b(?:ESCLUSIVA|SCOOP)\b",article["headline"],re.I) and not article.get("exclusive_evidence"):
        errors.append("false exclusive headline")
    if article["photo"]["status"] not in ("none","candidate","review_needed","cleared","rejected"):
        errors.append("invalid photograph state")
    for media in article.get("media",[]):
        u = urlparse(media.get("url",""))
        if media.get("status") != "reviewed" or u.scheme != "https" or not u.hostname:
            errors.append("unreviewed media")
    return errors

def approval(article, rules):
    errors = check(article, rules)
    if article.get("publication",{}).get("status") != "approved":
        errors.append("not approved")
    review = article.get("review",{})
    for key in ("facts_checked","originality_checked","rights_checked","title_checked","editor_approved"):
        if review.get(key) is not True:
            errors.append(key + " not checked")
    photo = article.get("photo",{})
    if photo.get("status") not in ("none","cleared"):
        errors.append("photograph not cleared")
    if photo.get("status") == "cleared" and not all(photo.get(k) for k in ("source_page","licence","credit")):
        errors.append("photo attribution/license incomplete")
    return len(errors) == 0, errors

def plan_issue(articles, leads, config, rules, day):
    results = []
    for a in articles:
        problems = check(a, rules)
        if problems:
            raise ValueError(a.get("id","?") + ": " + ", ".join(problems))
        ok, blockers = approval(a, rules)
        results.append({"id":a["id"],"headline":a["headline"],"category":a["category"],
                        "backup":bool(a.get("backup")),"publishable":ok,"blockers":blockers})
    slots = []
    used = set()
    for slot in config["daily_slots"]:
        relevant = [a for a in results if a["category"] in slot["categories"] and a["id"] not in used]
        approved = next((a for a in relevant if a["publishable"] and not a["backup"]), None)
        if not approved:
            approved = next((a for a in relevant if a["publishable"]), None)
        if approved:
            used.add(approved["id"])
        slots.append({"slot":slot["key"],"title":slot["label"],
                      "approved_article":approved,
                      "drafts":[a for a in relevant if not a["publishable"] and not a["backup"]],
                      "backups":[a for a in relevant if a["backup"] and a is not approved],
                      "needs_editor":approved is None})
    research = [{"title":l.get("source_title",""),"category":l.get("category",""),
                 "source":l.get("source_url",""),"status":"research_only"}
                for l in (leads if isinstance(leads,list) else []) if isinstance(l,dict)]
    return {"date":day,"published":0,"wordpress_sync":False,"ai_calls":0,
            "ready_to_publish":all(not s["needs_editor"] for s in slots),
            "draft_count":len(articles),"slots":slots,"research_leads":research[:16],
            "warning":"Nessuna pubblicazione o approvazione automatica. Il sito LocalWP non è raggiungibile."}

def markdown(plan):
    lines = ["# Gen-Zone — proposta di edizione " + plan["date"],"",
             "**NON PUBBLICATA.** Nessun articolo inviato a WordPress.", ""]
    for slot in plan["slots"]:
        lines.extend(["## " + slot["title"],""])
        if slot["approved_article"]:
            lines.append("Pronto per valutazione pubblicazione: **" + slot["approved_article"]["headline"] + "**")
        else:
            lines.append("**Spazio in attesa di approvazione editoriale.**")
        for a in slot["drafts"]:
            lines.append("- Bozza: " + a["headline"])
        for a in slot["backups"]:
            lines.append("- Riserva " + ("approvata" if a["publishable"] else "da revisionare") + ": " + a["headline"])
        lines.append("")
    lines.extend(["## Piste di ricerca (non sono articoli verificati)", ""])
    for item in plan["research_leads"]:
        lines.append("- [" + item["category"] + "] " + item["title"] + " — " + item["source"])
    lines.extend(["","**Regole:** non inventare gossip, non riciclare articoli già pubblicati, "
                  "usare soltanto fotografie autorizzate e media ufficiali. "
                  "Niente pubblicazione senza controllo delle fonti e dell'originalità.",""])
    return "\n".join(lines)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--drafts", default="content/drafts")
    p.add_argument("--queue", default="input/newsroom/queue.json")
    p.add_argument("--output", default="build/edition")
    p.add_argument("--date", default=datetime.now(ZoneInfo("Europe/Rome")).date().isoformat())
    a = p.parse_args()
    cfg = load(ROOT/"config/editions.json")
    rules = load(ROOT/"config/content_policy.json")
    articles = [load(path) for path in sorted(Path(a.drafts).glob("*.json"))]
    leads = load(a.queue) if Path(a.queue).is_file() else []
    result = plan_issue(articles, leads, cfg, rules, a.date)
    out = Path(a.output)
    out.mkdir(parents=True,exist_ok=True)
    (out/"edizione.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"edizione.md").write_text(markdown(result),encoding="utf-8")
    (out/"articoli_da_revisionare.json").write_text(json.dumps(
        [a for a in articles if a["publication"]["status"]!="approved"],
        ensure_ascii=False,indent=2),encoding="utf-8")
    print("Edizione proposta: %d bozze; %d slot; nessuna pubblicazione." %
          (len(articles),len(result["slots"])))

if __name__ == "__main__":
    main()
