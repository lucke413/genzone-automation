"""Facebook publisher: public WordPress inventory, durable reservations, no blind retries."""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, build_opener, HTTPRedirectHandler
from genzone_social_preview import plain, same_site_article, ROME, SITE

PAGE = "1502157899640565"
GRAPH = "https://graph.facebook.com/v27.0/"
START = datetime(2026, 11, 26, tzinfo=ROME)
STATE_BRANCH = "social-facebook-state"
# The first Metricool test was scheduled before the API integration; do not resend it blindly.
METRICOOL_TEST = SITE + "/amici-26-senza-cri-incontro-allievi-25-novembre/"

class StopRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

OPENER = build_opener(StopRedirect())

class RemoteError(RuntimeError):
    def __init__(self, service, status=None, code=None, subcode=None):
        self.status, self.code = status, code
        super().__init__(f"{service}: HTTP={status}, code={code}, subcode={subcode}")

def request_json(url, *, token=None, data=None, service="WordPress"):
    headers = {"Accept":"application/json","User-Agent":"GENZONE social distribution"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = urlencode(data).encode() if data is not None else None
    try:
        with OPENER.open(Request(url, data=body, headers=headers), timeout=30) as resp:
            raw = resp.read(4_000_001)
            if len(raw) > 4_000_000:
                raise RuntimeError(f"{service}: risposta troppo grande")
            return json.loads(raw), resp.headers
    except HTTPError as exc:
        code = sub = None
        try:
            error = json.loads(exc.read(65536)).get("error", {})
            code = error.get("code") if isinstance(error.get("code"), int) else None
            sub = error.get("error_subcode") if isinstance(error.get("error_subcode"), int) else None
        except Exception:
            pass
        raise RemoteError(service, exc.code, code, sub) from None
    except (URLError, TimeoutError, ValueError):
        raise RemoteError(service) from None

def graph(token, path, query=None, data=None):
    value, _ = request_json(GRAPH + path + ("?" + urlencode(query) if query else ""),
                            token=token, data=data, service="Meta")
    if not isinstance(value, dict) or "error" in value:
        raise RemoteError("Meta")
    return value

def page_token():
    system = os.environ.get("FACEBOOK_SYSTEM_USER_TOKEN", "").strip()
    if not system:
        raise RuntimeError("Secret utente di sistema mancante")
    page = graph(system, PAGE, {"fields":"id,access_token"})
    token = page.get("access_token")
    if str(page.get("id")) != PAGE or not isinstance(token, str) or not token:
        raise RuntimeError("Token pagina non ottenuto")
    print("::add-mask::" + token, flush=True)
    if str(graph(token, "me", {"fields":"id"}).get("id")) != PAGE:
        raise RuntimeError("Identità pagina errata")
    return token

def normalize_url(value):
    try:
        p = urlsplit(value)
        if p.hostname in ("l.facebook.com","lm.facebook.com") and p.path == "/l.php":
            value = parse_qs(p.query).get("u", [""])[0]
            p = urlsplit(value)
        if p.scheme in ("https","http") and p.hostname == "genzone.altervista.org":
            canonical = SITE + p.path.rstrip("/") + "/"
            if same_site_article(canonical):
                return canonical
    except (ValueError, TypeError):
        pass
    return None

def article_rows(posts, since, now):
    seen = set()
    rows = []
    for p in posts:
        if p.get("status") != "publish" or not same_site_article(p.get("link", "")):
            continue
        try:
            raw = datetime.fromisoformat(p["date_gmt"])
            date = (raw.replace(tzinfo=timezone.utc) if raw.tzinfo is None else raw).astimezone(ROME)
            pid = str(int(p["id"]))
        except (KeyError, ValueError, TypeError):
            continue
        if not since <= date <= now or pid in seen or int(pid) <= 0:
            continue
        title = plain(p.get("title",{}).get("rendered",""))
        excerpt = plain(p.get("excerpt",{}).get("rendered",""))
        if not title or not excerpt:
            raise RuntimeError(f"Articolo pubblico {pid}: titolo o riassunto assente")
        if len(excerpt) > 280:
            excerpt = excerpt[:277].rsplit(" ",1)[0] + "…"
        seen.add(pid)
        rows.append({"id":pid,"url":p["link"],"date":date.isoformat(),
                     "message":title+"\n\n"+excerpt+"\n\nLeggi tutto su Gen-Zone 👇\n"+p["link"]})
    return sorted(rows, key=lambda x:x["date"])

def public_articles(since, now):
    all_posts = []
    for page in range(1,21):
        query = urlencode({"status":"publish","per_page":100,"page":page,"orderby":"date","order":"desc",
                           "after":(since-timedelta(days=1)).replace(tzinfo=None).isoformat(),
                           "_fields":"id,status,link,date_gmt,title,excerpt"})
        data, headers = request_json(SITE+"/wp-json/wp/v2/posts?"+query)
        if not isinstance(data,list):
            raise RuntimeError("Inventario WordPress inatteso")
        all_posts.extend(data)
        total = int(headers.get("X-WP-TotalPages", "1" if len(data)<100 else str(page+1)))
        if page >= total:
            return article_rows(all_posts,since,now)
    raise RuntimeError("Inventario WordPress troppo esteso; nessun invio")

def remote_links(token, since):
    found, after = {}, None
    for _ in range(20):
        q = {"fields":"id,message,created_time","limit":100,"since":int(since.timestamp())}
        if after:
            q["after"] = after
        result = graph(token,PAGE+"/published_posts",q)
        posts = result.get("data")
        if not isinstance(posts,list):
            raise RuntimeError("Inventario Facebook inatteso")
        for post in posts:
            for u in re.findall(r"https?://[^\s<>]+",post.get("message") or ""):
                url = normalize_url(u.rstrip(".,;:!?)]"))
                if url and post.get("id"):
                    found[url] = str(post["id"])
        paging = result.get("paging",{})
        if not paging.get("next"):
            return found
        cursor = paging.get("cursors",{}).get("after")
        if not cursor or cursor == after:
            raise RuntimeError("Paginazione Facebook non verificabile")
        after = cursor
    raise RuntimeError("Inventario Facebook troppo esteso; nessun invio")

class Ledger:
    def __init__(self, directory):
        self.dir = Path(directory)
        self.file = self.dir/"facebook-distribution-state.json"
        if self.file.exists():
            self.data = json.loads(self.file.read_text(encoding="utf-8"))
            if self.data.get("version") != 1 or not isinstance(self.data.get("entries"),dict):
                raise RuntimeError("Registro non valido")
        else:
            self.data = {"version":1,"verified":False,"entries":{}}
    def git(self,*args):
        subprocess.run(["git","-C",str(self.dir),*args],check=True)
    def save(self):
        self.file.write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        self.git("add",self.file.name)
        self.git("-c","user.name=GenZone Automation","-c","user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit","-m","Record Facebook distribution state [skip ci]")
        self.git("push","origin","HEAD:refs/heads/"+STATE_BRANCH)
    def set(self,row,status,**extra):
        self.data["entries"][row["id"]] = {"url":row["url"],"status":status,
            "updated":datetime.now(timezone.utc).isoformat(),**extra}
        self.save()

def select_rows(rows, entries, remote, verified):
    eligible=[]
    for row in rows:
        prior=entries.get(row["id"],{})
        if row["url"] in remote or prior.get("status") in ("sent","external","pending","uncertain","held_metricool"):
            continue
        if row["url"] == METRICOOL_TEST:
            continue
        if any(e.get("url")==row["url"] and e.get("status") in ("sent","external","pending","uncertain") for e in entries.values()):
            continue
        eligible.append(row)
    return eligible[:3] if verified else eligible[-1:]

def run(directory):
    ledger=Ledger(directory)
    now=datetime.now(ROME)
    # A durable last scan lets the next run catch up after outages without scanning the whole archive.
    last=ledger.data.get("last_scan")
    since=max(START,now-timedelta(days=7))
    if last:
        since=max(START,min(since,datetime.fromisoformat(last)-timedelta(days=1)))
    rows=public_articles(since,now)
    token=page_token()
    links=remote_links(token,since)
    entries=ledger.data["entries"]
    for row in rows:
        prior=entries.get(row["id"],{})
        if row["url"] in links and prior.get("status") not in ("sent","external"):
            ledger.set(row,"external",facebook_id=links[row["url"]])
        elif row["url"]==METRICOOL_TEST and not prior:
            ledger.set(row,"held_metricool")
    # Ambiguous requests remain reserved; never retry automatically if Meta might have accepted them.
    outstanding=[k for k,e in entries.items() if e.get("status") in ("pending","uncertain")]
    if outstanding:
        raise RuntimeError("Invii non confermati da riconciliare prima di proseguire: "+",".join(outstanding))
    candidates=select_rows(rows,entries,links,ledger.data["verified"])
    print(f"Articoli pubblici verificati: {len(rows)}; candidati: {len(candidates)}")
    for row in candidates:
        prior=entries.get(row["id"],{})
        attempts=int(prior.get("attempts",0))+1
        if attempts>3:
            raise RuntimeError("Tre errori di pubblicazione: verificare articolo "+row["id"])
        # Commit + push the reservation before any remote write. Failed push means no POST.
        ledger.set(row,"pending",attempts=attempts)
        try:
            result=graph(token,PAGE+"/feed",data={"message":row["message"],"link":row["url"],"published":"true"})
            post_id=result.get("id")
            if not isinstance(post_id,str) or not post_id.startswith(PAGE+"_"):
                raise RemoteError("Meta")
        except RemoteError as exc:
            # Explicit validation/auth rejection is distinguishable from network/5xx uncertainty.
            status="rejected" if exc.status in (400,401,403) and exc.code in (10,100,190,200, OAuth_ERROR_CODE) else "uncertain"
            ledger.set(row,status,attempts=attempts)
            raise
        ledger.data["verified"]=True
        ledger.set(row,"sent",attempts=attempts,facebook_id=post_id)
        print("FACEBOOK OK: articolo "+row["id"]+"; post "+post_id,flush=True)
    if not ledger.data.get("last_scan") or datetime.fromisoformat(ledger.data["last_scan"]).date()!=now.date():
        ledger.data["last_scan"]=now.isoformat()
        ledger.save()
    print("Sincronizzazione Facebook completata. Nessun altro canale modificato.")
    if any(e.get("status")=="held_metricool" for e in entries.values()):
        print("::warning::Primo post Metricool non trovato: escluso per evitare duplicati; verifica manuale richiesta.")

# Explicit Graph permissions rejection code.
OAuth_ERROR_CODE= 104

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--state-dir",required=True)
    args=parser.parse_args()
    run(args.state_dir)
