"""Instagram @genzone.news via Meta Graph API, independent of Muse.

Runs in GitHub Actions 08/13/19:30 Rome. Reads WP REST, dedupe state
state/instagram-posted.json (committed back by workflow), cover audit
gate, minimum 3/day with evening completion. Secrets only from env:
IG_ACCESS_TOKEN, IG_USER_ID. Never hardcode tokens.
"""
import json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from genzone_image_gate import audit_article, cover_shareable

ROME = ZoneInfo("Europe/Rome")
WP = "https://genzone.altervista.org/wp-json/wp/v2/posts?per_page=30&_embed=1"
STATE = os.path.join(os.path.dirname(__file__), "..", "state", "instagram-posted.json")
GRAPH = "https://graph.facebook.com/v21.0"

def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()

def cover(post):
    emb = (post.get("_embedded") or {}).get("wp:featuredmedia") or []
    if emb:
        m = emb[0]
        return m.get("source_url") or "", m.get("alt_text") or "", (m.get("caption") or {}).get("rendered") or ""
    return "", "", ""

def eligible(post, posted_ids):
    if post.get("id") in posted_ids:
        return False
    url, alt, cap = cover(post)
    if not url or not url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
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

def graph_post(path, params, token):
    data = urllib.parse.urlencode({**params, "access_token": token}).encode()
    req = urllib.request.Request(f"{GRAPH}/{path}", data=data)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())

def publish(post, token, user_id):
    url, _, _ = cover(post)
    container = graph_post(f"{user_id}/media",
        {"image_url": url, "caption": caption(post)}, token)
    cid = container["id"]
    result = graph_post(f"{user_id}/media_publish", {"creation_id": cid}, token)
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
        media_id = publish(post, token, user_id)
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
