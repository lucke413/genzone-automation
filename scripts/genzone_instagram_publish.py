"""Instagram @genzone.news via Meta Graph API, independent of Muse.

Runs in GitHub Actions 08/13/19:30 Rome. Reads WP REST, dedupe state
state/instagram-posted.json (committed back by workflow), cover audit
gate, minimum 3/day with evening completion. Secrets only from env:
IG_ACCESS_TOKEN, IG_USER_ID. Never hardcode tokens.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from genzone_image_gate import audit_article, cover_shareable

ROME = ZoneInfo("Europe/Rome")
WP = "https://genzone.altervista.org/wp-json/wp/v2/posts?per_page=30&_embed=1"
STATE = os.path.join(os.path.dirname(__file__), "..", "state", "instagram-posted.json")
# Unified Login (Business Integration System User token) uses
# graph.facebook.com; graph.instagram.com is only for Instagram Login
# user tokens (instagram_business_*). Token configured 29/12 is Unified.
GRAPH = os.environ.get("GENZONE_IG_GRAPH", "https://graph.facebook.com/v23.0")

def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()

def cover(post):
    emb = (post.get("_embedded") or {}).get("wp:featuredmedia") or []
    if not emb:
        return "", "", ""
    m = emb[0]
    alt, cap = m.get("alt_text") or "", (m.get("caption") or {}).get("rendered") or ""
    # Meta fetches image_url server-side: external hotlinks (slay24.it
    # 30/12 HTTP400) may block/wrong format. Only WP-hosted JPEG, pick
    # generated size closest to 4:5 within feed aspect 0.8..1.91.
    cands=[]
    sizes=((m.get("media_details") or {}).get("sizes") or {})
    for v in sizes.values():
        u=v.get("source_url") or ""; w=v.get("width") or 0; h=v.get("height") or 0
        if u and w and h: cands.append((u,w,h))
    if m.get("source_url"):
        d=m.get("media_details") or {}; cands.append((m["source_url"],d.get("width") or 0,d.get("height") or 0))
    ok=[]
    for u,w,h in cands:
        host=urllib.parse.urlparse(u).netloc
        if host!="genzone.altervista.org": continue
        if not u.lower().split("?")[0].endswith((".jpg",".jpeg")): continue
        if w and h and not (0.8 <= w/h <= 1.91): continue
        if w and not (320 <= w <= 1440): continue
        ok.append((abs((w/h if h else 1)-0.8),u))
    if not ok: return "", alt, cap
    return sorted(ok)[0][1], alt, cap

def eligible(post, posted_ids):
    if post.get("id") in posted_ids:
        return False
    url, alt, cap = cover(post)
    if not url or not url.lower().split("?")[0].endswith((".jpg", ".jpeg")):
        return False
    if not cover_shareable(alt, strip_html(cap), (post.get("content") or {}).get("rendered") or ""):
        return False
    return audit_article(post, alt)["shareable"]

def caption(post):
    title = strip_html((post.get("title") or {}).get("rendered"))
    excerpt = strip_html((post.get("excerpt") or {}).get("rendered"))[:280]
    return (f"{title}\n\n{excerpt}\n\nLa notizia completa è su Gen Zone, link in bio.\n"
            "#GenZone #gossip #musica #cinema #trend")

SLOTS=(8*60,13*60,19*60+30)
def in_slot(now):
    m=now.astimezone(ROME).hour*60+now.astimezone(ROME).minute
    return any(0<=m-slot<55 for slot in SLOTS)
def needed_today(state, now):
    today = now.astimezone(ROME).date().isoformat()
    done = sum(1 for r in state.get("posts", []) if r.get("date") == today)
    hour = now.astimezone(ROME).hour
    # 08 slot ->1, 13 slot ->2, evening completes to 3
    target = 1 if hour < 12 else 2 if hour < 18 else 3
    return max(0, target - done), done

class GraphError(Exception):
    def __init__(self,status,err):
        self.status=status; self.code=err.get("code"); self.subcode=err.get("error_subcode")
        msg=re.sub(r"access_token=[^&\s]+","access_token=***",str(err.get("message","")))[:300]
        super().__init__(f"Graph HTTP{status} code={self.code} subcode={self.subcode} {msg}")
def graph_call(path, params, token, method="POST"):
    data=urllib.parse.urlencode({**params,"access_token":token}).encode() if method=="POST" else None
    url=f"{GRAPH}/{path}" + ("" if method=="POST" else "?"+urllib.parse.urlencode({**params,"access_token":token}))
    req=urllib.request.Request(url,data=data,method=method)
    try:
        with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: err=json.loads(e.read()).get("error",{})
        except Exception: err={"message":"non-JSON error body"}
        raise GraphError(e.code,err)
def graph_post(path,params,token): return graph_call(path,params,token)
def publish(post, token, user_id):
    url, _, _ = cover(post)
    print("INSTAGRAM container image",urllib.parse.urlparse(url).netloc,post["id"])
    container=graph_post(f"{user_id}/media",{"image_url":url,"caption":caption(post)},token)
    cid=container["id"]
    for _ in range(12):
        st=graph_call(cid,{"fields":"status_code"},token,"GET").get("status_code")
        if st=="FINISHED": break
        if st=="ERROR": raise GraphError(400,{"message":"container status ERROR"})
        time.sleep(5)
    result=graph_post(f"{user_id}/media_publish",{"creation_id":cid},token)
    return result["id"]

def main():
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    user_id = os.environ.get("IG_USER_ID", "").strip()
    if not token or not user_id:
        print("::error::IG_ACCESS_TOKEN/IG_USER_ID secrets missing; see MANIFEST setup")
        return 2
    state = {"posts": []}
    if os.path.exists(STATE):
        state = json.load(open(STATE))
    now = datetime.now(ROME)
    if os.environ.get("GENZONE_IG_FORCE")!="1" and not in_slot(now):
        print("INSTAGRAM outside Rome slot window; no-op");return 0
    # Pending marks from a crashed run block re-selection until a
    # live profile check (Muse safety net) clears them: no duplicates.
    pending={r["article_id"] for r in state.get("pending",[])}
    need, done = needed_today(state, now)
    print(f"INSTAGRAM done_today={done} need={need}")
    if need == 0:
        return 0
    posts = json.loads(urllib.request.urlopen(WP, timeout=60).read())
    posted = {r["article_id"] for r in state["posts"]} | pending
    # today first, then recent
    today = now.date().isoformat()
    posts.sort(key=lambda p: (not str(p.get("date", "")).startswith(today),), reverse=False)
    published = 0
    for post in posts:
        if published >= need:
            break
        if not eligible(post, posted):
            continue
        state.setdefault("pending",[]).append({"article_id":post["id"],"date":today})
        json.dump(state, open(STATE,"w"), indent=1)
        try:
            media_id = publish(post, token, user_id)
        except GraphError as e:
            # Definitive container rejection: nothing published, clear
            # pending and try next eligible article. Auth/permission
            # errors (190/200) abort: retrying articles cannot fix them.
            print("::error::",e,"article",post["id"])
            state["pending"]=[r for r in state["pending"] if r["article_id"]!=post["id"]]
            json.dump(state, open(STATE,"w"), indent=1)
            if e.code in (190,200,10): return 3
            posted.add(post["id"]); continue
        state["pending"]=[r for r in state["pending"] if r["article_id"]!=post["id"]]
        state["posts"].append({"article_id": post["id"], "date": today,
                                "instagram_media_id": media_id, "link": post.get("link")})
        posted.add(post["id"]); published += 1
        print("INSTAGRAM PUBLISHED", post["id"], media_id)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(state, open(STATE, "w"), indent=1)
    if published < need:
        print(f"::warning::Instagram {done+published}/3, no more eligible covers")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
