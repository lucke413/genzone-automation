"""Qualita automatica Gen Zone (31/12/2026, mandato Luca).

Audit pre-pubblicazione e post ogni 20 minuti nelle finestre
06/12/18 + slot social: duplicati tematici, copertine/interne,
social mancato, Amazon preventivo. Decisioni pure/testabili;
azioni live via Bridge/WordPress esistenti (hold bozza, sostituzione
media licenziata, dispatch Instagram) eseguite dal watchdog.
"""
import re, unicodedata
from datetime import datetime, timedelta, timezone
from html import unescape

STOP=set("il lo la di del della e in con per su che un una the and for articolo notizia genzone".split())
GENERIC_MEDIA=("genzone","gen-zone","grafica","illustrazione generica","contesto generico","stock","placeholder")
def norm(s):
    s=unicodedata.normalize("NFKD",unescape(str(s or "")))
    s="".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+"," ",s.casefold()).strip()
def tokens(s): return {t for t in norm(s).split() if len(t)>=3 and t not in STOP}
def _dt(v):
    if isinstance(v,datetime): return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try: return datetime.fromisoformat(str(v).replace("Z","+00:00"))
    except Exception: return None

def duplicate_decision(candidate, existing, window_hours=48):
    """Stesso lancio/prodotto/soggetto entro 48h: secondo in bozza."""
    ct=_dt(candidate.get("date")); ctok=tokens(candidate.get("title","")+" "+candidate.get("subject","")+" "+candidate.get("product",""))
    for old in existing:
        if old.get("id")==candidate.get("id") or old.get("status")=="draft": continue
        ot=_dt(old.get("date"))
        if ct and ot and abs(ct-ot)>timedelta(hours=window_hours): continue
        otok=tokens(old.get("title","")+" "+old.get("subject","")+" "+old.get("product",""))
        shared=ctok&otok; union=ctok|otok
        # codici prodotto/lancio (shai 002) o alta sovrapposizione
        codes={t for t in shared if any(ch.isdigit() for ch in t)}
        if codes and len(shared)>=3 or union and len(shared)/len(union)>=0.45 and len(shared)>=3:
            return {"action":"hold_draft","duplicate_of":old.get("id"),"shared":sorted(shared)}
    return {"action":"publish"}

def media_decision(article):
    """Identita soggetto da filename/categorie/depicts, mai mention."""
    subject=norm(article.get("subject","")); issues=[]
    for kind in ("cover","internals"):
        items=[article.get(kind)] if kind=="cover" else article.get(kind) or []
        for m in items:
            if not m: issues.append(f"{kind}:missing"); continue
            ev=norm(" ".join(str(m.get(k,"")) for k in ("filename","categories","depicts","alt")))
            if any(g in ev for g in GENERIC_MEDIA) and subject not in ev:
                issues.append(f"{kind}:generic")
            elif subject and subject not in ev and not m.get("declared_illustration"):
                issues.append(f"{kind}:identity_unproven")
            w,h=m.get("width") or 0,m.get("height") or 0
            if w and h:
                ratio=w/h; target=16/9 if kind=="cover" else 4/3
                if abs(ratio-target)>0.08: issues.append(f"{kind}:ratio")
    if issues:
        return {"action":"replace_licensed_or_hold","shareable":False,"issues":issues}
    return {"action":"ok","shareable":True,"issues":[]}

def social_decision(now_rome, posted_today, pending, slots=(8,13,19)):
    """Slot mancato +25m: dispatch recupero una volta, dedupe pending."""
    quota=sum(1 for s in slots if now_rome.hour>s or (now_rome.hour==s and now_rome.minute>=25) or (s==19 and now_rome.hour==19 and now_rome.minute>=55))
    # slot 19:30 -> recupero 19:55
    if pending: return {"action":"reconcile_pending","quota":quota}
    if posted_today<quota: return {"action":"dispatch_instagram_recovery","quota":quota,"missing":quota-posted_today}
    return {"action":"none","quota":quota}

def amazon_preventive(product, amazon_titles):
    """Query creator+nome+categoria; titolo Amazon deve corrispondere."""
    if not product: return {"action":"no_box"}
    q=" ".join(str(product.get(k,"")).strip() for k in ("creator","name","category")).strip()
    need=tokens(product.get("creator","")+" "+product.get("name",""))
    for title in amazon_titles or []:
        tt=tokens(title)
        if need and need<=tt:
            return {"action":"box_inline","query":q,"matched_title":title}
    return {"action":"no_box_no_inline","query":q,"alert":"amazon_mismatch"}

def audit(article, existing, amazon_titles=()):
    dup=duplicate_decision(article,existing)
    if dup["action"]!="publish": return {**dup,"shareable":False}
    media=media_decision(article)
    amazon=amazon_preventive(article.get("product"),amazon_titles)
    return {"action":"publish" if media["shareable"] else media["action"],
            "shareable":media["shareable"],"media":media,"amazon":amazon}
