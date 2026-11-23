#!/usr/bin/env python3
"""Prioritize *research leads* in a Webboh-like, original GENZONE newsroom.

Only source metadata, dates and URLs. No copying text or media, no publishing.
"""
from __future__ import annotations
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

# Celebrity-first editorial weighting, not a substitute for checking a source.
PRIORITY={
 "People & Gossip": 5,
 "Cinema & TV": 4,
 "Trend & Viral": 3,
 "Musica": 2,
 "Amore & Vita": 2,
 "Moda": 1,
 "Beauty": 1,
 "Lifestyle": 1,
 "Game & Tech": 1,
 "Manga & Libri": 1,
 "Quiz & Curiosità": 1,
}
TARGETS={
 "People & Gossip": 7,
 "Cinema & TV": 4,
 "Trend & Viral": 3,
 "Musica": 2,
 "Amore & Vita": 2,
}
POP=re.compile(r"\b(?:amici|reality|grande fratello|creator|tiktoker|influencer|fidanzat|bacio|flirt|coppia|crisi|talent|festival|sanremo|cantante|vip)\b",re.I)
MAX_LEADS=180

def shortlist(queue):
    if not isinstance(queue,list):raise ValueError("Queue must be a list")
    valid=[]
    seen=set()
    for item in queue:
        if not isinstance(item,dict):continue
        url=str(item.get("source_url",""))
        u=urlparse(url)
        title=str(item.get("source_title",""))
        category=item.get("category")
        if (u.scheme!="https" or not u.hostname or not title or category not in PRIORITY
            or url in seen or not item.get("published_at")):continue
        seen.add(url)
        score=int(item.get("score",0)) + 5*PRIORITY[category] + (10 if POP.search(title) else 0)
        valid.append({**item,"editorial_priority_score":score,
             "media_requirements":["Foto principale: soggetto corretto e licenza verificata",
                                  "Video/Reel social: contenuto ufficiale esatto, se disponibile",
                                  "Audio: solo fonte originale autorizzata, se pertinente",
                                  "Amazon: solo prodotto pertinente, con disclosure, mai prezzi presunti"]})
    valid.sort(key=lambda item:(-item["editorial_priority_score"],str(item["id"])))
    out=[]
    for category,cap in TARGETS.items():
        for item in (v for v in valid if v["category"]==category):
            if sum(z["category"]==category for z in out)>=cap:break
            if len(out)>=MAX_LEADS:break
            out.append(item)
    for item in valid:
        if len(out)>=MAX_LEADS:break
        if item["id"] not in {x["id"] for x in out}:
            out.append(item)
    out.sort(key=lambda item:(-item["editorial_priority_score"],str(item["id"])))
    return out

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--input",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    x=a.parse_args()
    queue=json.loads(x.input.read_text(encoding="utf-8"))
    leads=shortlist(queue)
    x.output.mkdir(parents=True,exist_ok=True)
    (x.output/"v16-segnalazioni.json").write_text(json.dumps(leads,ensure_ascii=False,indent=2),encoding="utf-8")
    lines=["# GENZONE V16 — Redazione POP / solo proposte","","**Non sono articoli pubblicabili**. Verificare i fatti, distinguere rumors da conferme e ottenere licenze prima di scrivere e pubblicare.",""]
    for n,item in enumerate(leads,1):
        lines += [f"## {n}. {item['source_title']}",f"Rubrica: {item['category']}",
                  f"Fonte: {item['source_name']}",f"Data fonte: {item['published_at']}",
                  f"URL fonte: {item['source_url']}",
                  "Da verificare: fonte primaria, protagonisti, immagini autorizzate, eventuale video/Reel ufficiale e conferma indipendente.", ""]
    if not leads:lines.append("Nessuna notizia confermata o recente: non creare titoli inventati.")
    (x.output/"v16-piano-redazione.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"GENZONE V16: {len(leads)} segnalazioni candidate; zero articoli automaticamente pubblicati.")

if __name__=="__main__":main()
