"""Facebook publisher: public WordPress inventory, durable reservations, no blind retries."""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from html import unescape
from html.parser import HTMLParser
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

def wordpress_json(path,query):
    # Some AlterVista frontends redirect /wp-json/ temporarily; try WordPress's
    # plain REST permalink on the same site. This helper only supports reads.
    try:
        return request_json(SITE+"/wp-json/wp/v2/"+path+"?"+query)
    except RemoteError as exc:
        if exc.status not in (301,302,307,308,502,503,504):raise
        route=urlencode({"rest_route":"/wp/v2/"+path})
        return request_json(SITE+"/index.php?"+route+"&"+query)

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
                     "featured_media":p.get("featured_media"), "message":title+"\n\n"+excerpt+"\n\nLeggi tutto su Gen-Zone 👇\n"+p["link"]})
    return sorted(rows, key=lambda x:x["date"])

def public_articles(since, now):
    all_posts = []
    for page in range(1,21):
        query = urlencode({"status":"publish","per_page":100,"page":page,"orderby":"date","order":"desc",
                           "after":(since-timedelta(days=1)).replace(tzinfo=None).isoformat(),
                           "_fields":"id,status,link,date_gmt,title,excerpt,featured_media"})
        data, headers = wordpress_json("posts",query)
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

class CoverLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.label = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.label = []
    def handle_data(self, data):
        if self.href:
            self.label.append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join(self.label).strip()))
            self.href = None

def cover_credit(html):
    # Signed GENZONE bridge prints a dedicated cover attribution, not an arbitrary image credit.
    block = re.search(r'<(?:details|section)\b[^>]*class=["\x27][^"\x27]*gzbr-photo-credits[^"\x27]*["\x27][^>]*>(.*?)</(?:details|section)>',html,re.I|re.S)
    if not block:
        return None
    cover = re.search(r'Copertina\s*:\s*(.*?)(?:Immagine\s+interna\s*:|$)',block.group(1),re.I|re.S)
    if not cover:
        return None
    parser = CoverLinks()
    parser.feed(cover.group(1))
    sources = [(u,n) for u,n in parser.links if urlsplit(u).scheme=="https" and urlsplit(u).hostname=="commons.wikimedia.org" and urlsplit(u).path.startswith("/wiki/File:") and n]
    licenses = [(u,n) for u,n in parser.links if u in ("https://creativecommons.org/licenses/by/4.0/","https://creativecommons.org/licenses/by-sa/4.0/") and n]
    if len(sources)!=1 or len(licenses)!=1:
        return None
    source, author = sources[0]
    license_url, label = licenses[0]
    return "Foto: "+author+" · "+label+"\n"+source+"\n"+license_url

def original_graphic_credit(html,media,slug):
    from html import unescape
    marker=r'<span\s+class=["\x27]gzbr-original-cover-credit["\x27]>Grafica editoriale originale GENZONE \(non fotografia dell[’\x27]evento\)</span>'
    if not re.search(marker,unescape(html or "")):return None
    if not isinstance(slug,str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):return None
    name=urlsplit(media.get("source_url","")).path.rsplit("/",1)[-1]
    if not re.fullmatch(r"gz-cover-"+re.escape(slug[:110])+r"-[0-9a-f]{12}(?:-[0-9]+)?\.jpg",name):return None
    if not str(media.get("alt_text","")).startswith("Grafica editoriale originale GENZONE"):return None
    return "Grafica editoriale originale GENZONE (non fotografia dell’evento)"

def valid_media_url(url):
    try:
        p = urlsplit(url)
        return p.scheme=="https" and p.netloc=="genzone.altervista.org" and p.path.startswith("/wp-content/uploads/") and not p.query and not p.fragment
    except (TypeError,ValueError):
        return False

def check_image(url):
    if not valid_media_url(url):
        raise RuntimeError("Copertina fuori dalla libreria WordPress")
    try:
        req = Request(url,headers={"User-Agent":"GENZONE cover verification","Accept":"image/jpeg,image/png"})
        with OPENER.open(req,timeout=20) as resp:
            kind=resp.headers.get_content_type()
            head=resp.read(32)
        if not ((kind=="image/jpeg" and head.startswith(b"\xff\xd8\xff")) or (kind=="image/png" and head.startswith(b"\x89PNG\r\n\x1a\n"))):
            raise RuntimeError("Copertina non JPEG/PNG valida")
    except (HTTPError,URLError,TimeoutError,ValueError):
        raise RuntimeError("Copertina non scaricabile") from None

class MissingCover(ValueError):
    """Public article has no suitable credited cover to upload."""

def prepare_photo(row):
    post,_ = wordpress_json("posts/"+row["id"],"_fields=id,status,link,slug,featured_media,content")
    media_id=post.get("featured_media")
    if post.get("status")!="publish" or post.get("link")!=row["url"] or str(post.get("id"))!=row["id"]:
        raise RuntimeError("Articolo pubblico non confermato")
    if not isinstance(media_id,int) or media_id<=0:
        raise MissingCover("Copertina assente")
    try:
        media,_ = wordpress_json("media/"+str(media_id),"_fields=id,source_url,mime_type,alt_text")
    except RemoteError as exc:
        raise MissingCover("Copertina non disponibile") from exc
    url=media.get("source_url")
    if media.get("id")!=media_id or media.get("mime_type") not in ("image/jpeg","image/png") or not valid_media_url(url):
        raise MissingCover("Copertina WordPress non valida")
    content=post.get("content",{}).get("rendered","")
    credit=cover_credit(content) or original_graphic_credit(content,media,post.get("slug"))
    if not credit:
        raise MissingCover("Attribuzione della copertina non verificabile: non riutilizzo la foto")
    try:
        check_image(url)
    except RuntimeError as exc:
        raise MissingCover("Copertina non utilizzabile") from exc
    return {"url":url,"caption":photo_caption(row["message"],credit),"published":"true"}

def photo_caption(message, credit):
    # Full Commons and license URLs remain in the linked article.
    if credit.startswith("Grafica editoriale originale GENZONE"):return message+"\n\n"+credit
    return message+"\n\n"+credit.splitlines()[0]+" — crediti completi e licenza nell’articolo."

def recent_candidates(rows, now):
    return [r for r in rows if now-timedelta(hours=24)<=datetime.fromisoformat(r["date"])<=now]

def refresh_preview(token,url):
    # This refreshes URL metadata, not the contents of an existing post.
    try:
        graph(token,"",data={"id":url,"scrape":"true"})
        print("Open Graph: richiesta di aggiornamento accettata",flush=True)
    except RemoteError:
        print("::warning::Aggiornamento Open Graph non riuscito; la foto allegata non ne dipende",flush=True)

def verify_photo(token,post_id,photo_id):
    try:
        post=graph(token,post_id,{"fields":"id,full_picture"})
        photo=graph(token,photo_id,{"fields":"id,images"})
        return bool(post.get("full_picture") and photo.get("images") and str(photo.get("id"))==photo_id)
    except RemoteError:
        return False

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

def select_rows(rows, entries, remote, verified, limit=3):
    eligible=[]
    for row in rows:
        prior=entries.get(row["id"],{})
        if row["url"] in remote or prior.get("status") in ("sent","external","pending","uncertain","held_metricool","exhausted"):
            continue
        if row["url"] == METRICOOL_TEST:
            continue
        if any(e.get("url")==row["url"] and e.get("status") in ("sent","external","pending","uncertain") for e in entries.values()):
            continue
        eligible.append(row)
    return eligible[:max(1, min(15, int(limit)))] if verified else eligible[-1:]

def run(directory):
    ledger=Ledger(directory)
    now=datetime.now(ROME)
    # A durable last scan lets the next run catch up after outages without scanning the whole archive.
    last=ledger.data.get("last_scan")
    since=max(START,now-timedelta(days=7))
    if last:
        since=max(START,min(since,datetime.fromisoformat(last)-timedelta(days=1)))
    rows=public_articles(since,now)
    limit=max(1,min(15,int(os.environ.get("GENZONE_SOCIAL_BATCH_LIMIT","3"))))
    today=[{"id":r["id"],"url":r["url"],"date":r["date"]} for r in rows if datetime.fromisoformat(r["date"]).date()==now.date()]
    print("PUBLIC WORDPRESS TODAY:",json.dumps(today,ensure_ascii=False),flush=True)
    entries=ledger.data["entries"]
    outstanding=any(e.get("status") in ("pending","uncertain","held_metricool","exhausted") for e in entries.values())
    if not outstanding and not select_rows(recent_candidates(rows,now),entries,{},ledger.data["verified"],limit):
        print("FACEBOOK: no new eligible public article; no Meta calls",flush=True)
        return
    token=page_token()
    links=remote_links(token,since)
    for row in rows:
        prior=entries.get(row["id"],{})
        if row["url"] in links and prior.get("status") not in ("sent","external"):
            ledger.set(row,"external",facebook_id=links[row["url"]])
        elif row["url"]==METRICOOL_TEST and not prior:
            ledger.set(row,"held_metricool")
    # Ambiguous requests remain reserved; never retry automatically if Meta might have accepted them.
    outstanding=[k for k,e in entries.items() if e.get("status") in ("pending","uncertain")]
    if outstanding:
        print("::warning::Invii sospesi per riconciliazione: "+",".join(outstanding),flush=True)
    candidates=select_rows(recent_candidates(rows,now),entries,links,ledger.data["verified"],limit)
    print(f"Articoli pubblici verificati: {len(rows)}; candidati: {len(candidates)}")
    media_blocked=[]
    for row in candidates:
        try:
            photo_data=prepare_photo(row)
        except MissingCover:
            photo_data=None
        except (RuntimeError, ValueError, TypeError) as exc:
            media_blocked.append(row["id"])
            print("::warning::Articolo "+row["id"]+": copertina o licenza non verificabile; rinviato",flush=True)
            continue
        refresh_preview(token,row["url"])
        prior=entries.get(row["id"],{})
        attempts=int(prior.get("attempts",0))+1
        if attempts>3:
            ledger.set(row,"exhausted",attempts=attempts-1)
            continue
        # Commit + push the reservation before any remote write. Failed push means no POST.
        ledger.set(row,"pending",attempts=attempts)
        try:
            if photo_data is None:
                result=graph(token,PAGE+"/feed",data={"message":row["message"],"link":row["url"]})
                post_id=result.get("id")
                photo_id=None
            else:
                result=graph(token,PAGE+"/photos",data=photo_data)
                post_id=result.get("post_id")
                photo_id=result.get("id")
                if not isinstance(photo_id,str) or not photo_id.isdigit():
                    raise RemoteError("Meta")
            if not isinstance(post_id,str) or not post_id.startswith(PAGE+"_"):
                raise RemoteError("Meta")
        except RemoteError as exc:
            # Explicit validation/auth rejection is distinguishable from network/5xx uncertainty.
            status="rejected" if exc.status in (400,401,403) and exc.code in (10,100,190,200, OAuth_ERROR_CODE) else "uncertain"
            ledger.set(row,status,attempts=attempts)
            raise
        ledger.data["verified"]=True
        if photo_id is None:
            ledger.set(row,"sent",attempts=attempts,facebook_id=post_id,format="link")
            print("FACEBOOK LINK OK:",row["id"],post_id,flush=True)
            continue
        ledger.set(row,"sent",attempts=attempts,facebook_id=post_id,photo_id=photo_id,format="photo_with_link")
        confirmed=verify_photo(token,post_id,photo_id)
        print("FACEBOOK FOTO OK: articolo "+row["id"]+"; post "+post_id+"; foto "+photo_id+"; immagine verificata="+str(confirmed),flush=True)
        if not confirmed:
            print("::warning::Foto pubblicata ma lettura dell’anteprima non confermata; nessun reinvio",flush=True)
    if not ledger.data.get("last_scan") or datetime.fromisoformat(ledger.data["last_scan"]).date()!=now.date():
        ledger.data["last_scan"]=now.isoformat()
        ledger.save()
    print("Sincronizzazione Facebook completata. Nessun altro canale modificato.")
    if media_blocked:
        raise RuntimeError("Articoli rinviati per verifica copertina: "+",".join(media_blocked))
    if any(e.get("status")=="held_metricool" for e in entries.values()):
        print("::warning::Primo post Metricool non trovato: escluso per evitare duplicati; verifica manuale richiesta.")

# Explicit Graph permissions rejection code.
OAuth_ERROR_CODE= 104

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--state-dir",required=True)
    args=parser.parse_args()
    run(args.state_dir)
