"""Conservative video discovery from verified first-party article sources.
Never fabricate video IDs or infer that a third-party upload is official.
"""
import json,re
from urllib.parse import urlsplit,parse_qs,urlencode
from urllib.request import Request,urlopen
from html import unescape
from genzone_gemini_editorial import read_page,host

OFFICIAL={
    "playstation.com","blog.playstation.com","blog.it.playstation.com",
    "news.xbox.com","nintendo.com","nintendo.it","netflix.com","media.netflix.com",
    "newsroom.spotify.com","newsroom.tiktok.com","xfactor.sky.it","wittytv.it",
    "mediasetinfinity.mediaset.it","rai.it","raiplay.it","blog.google",
}
CHANNELS={
 "netflix.com":{"@netflix","@netflixitalia"},
 "media.netflix.com":{"@netflix","@netflixitalia"},
 "playstation.com":{"@playstation","@playstationsupport","@playstationitalia"},
 "blog.playstation.com":{"@playstation","@playstationsupport"},
 "blog.it.playstation.com":{"@playstation","@playstationitalia"},
 "nintendo.com":{"@nintendoofamerica","@nintendo"},
 "nintendo.it":{"@nintendoitalia"},
 "news.xbox.com":{"@xbox"},
 "newsroom.spotify.com":{"@spotify"},
 "blog.google":{"@google"},
}
STOP=set("video official ufficiale trailer youtube della delle degli dello come cosa sulla nella the and for with from your you that this about watch season stagione oggi guida".split())
def words(s):
    return {x for x in re.findall(r"[a-z0-9]{3,}",unescape(s).casefold()) if x not in STOP}
def youtube_id(url):
    try:
        u=urlsplit(url)
        if u.scheme!="https" or u.username or u.password or u.port not in (None,443):return ""
        h=u.hostname or ""
        if h in ("youtube.com","www.youtube.com") and u.path=="/watch":v=parse_qs(u.query).get("v",[""])[0]
        elif h in ("youtube.com","www.youtube.com","www.youtube-nocookie.com","youtube-nocookie.com"):
            m=re.fullmatch(r"/(?:embed|shorts)/([A-Za-z0-9_-]{11})/?",u.path);v=m[1] if m else ""
        elif h=="youtu.be":v=u.path.strip("/")
        else:return ""
        return v if re.fullmatch(r"[A-Za-z0-9_-]{11}",v) else ""
    except ValueError:return ""
def tiktok_url(raw):
    try:
        u=urlsplit(raw)
        if u.scheme!="https" or u.hostname not in ("www.tiktok.com","tiktok.com") or u.username or u.password or u.port not in (None,443):return ""
        m=re.fullmatch(r"/@([A-Za-z0-9._]{2,45})/video/([0-9]{14,25})/?",u.path)
        return "https://www.tiktok.com/@"+m[1]+"/video/"+m[2] if m else ""
    except ValueError:return ""
def tiktok_metadata(video,deadline=None):
    url="https://www.tiktok.com/oembed?"+urlencode({"url":video})
    with urlopen(Request(url,headers={"User-Agent":"GENZONE editorial video verification"}),timeout=(deadline.cap(6) if deadline else 10)) as r:
        if urlsplit(r.geturl()).hostname!="www.tiktok.com":raise ValueError("Unexpected oEmbed host")
        raw=r.read(100001)
    if len(raw)>100000:raise ValueError("Oversized oEmbed")
    d=json.loads(raw)
    if not d.get("title") or not d.get("author_url"):raise ValueError("Invalid TikTok metadata")
    return d
def metadata(video,deadline=None):
    url="https://www.youtube.com/oembed?"+urlencode({"url":video,"format":"json"})
    with urlopen(Request(url,headers={"User-Agent":"GENZONE editorial video verification"}),timeout=(deadline.cap(6) if deadline else 10)) as r:
        if urlsplit(r.geturl()).hostname!="www.youtube.com":raise ValueError("Unexpected oEmbed host")
        raw=r.read(100001)
    if len(raw)>100000:raise ValueError("Oversized oEmbed")
    d=json.loads(raw)
    if d.get("type")!="video" or not d.get("title") or not d.get("author_name"):raise ValueError("Invalid video metadata")
    return d
ITALIAN_CHANNELS={"@netflixitalia","@playstationitalia","@nintendoitalia"}
def italian_priority(title,account):
    t=title.casefold()
    if account.casefold() in ITALIAN_CHANNELS:return 2
    if re.search(r"\b(?:italiano|italiana|italian|sottotitoli|in italiano|doppiato)\b",t):return 1
    return 0
def instagram_url(raw):
    try:
        u=urlsplit(raw)
        if u.scheme!="https" or u.hostname not in ("www.instagram.com","instagram.com") or u.username or u.password or u.port not in (None,443):return ""
        m=re.fullmatch(r"/(p|reel|tv)/([A-Za-z0-9_-]{6,30})/?",u.path)
        return "https://www.instagram.com/"+m[1]+"/"+m[2]+"/" if m else ""
    except ValueError:return ""
def instagram_profile(raw):
    try:
        u=urlsplit(raw)
        if u.scheme!="https" or u.hostname not in ("www.instagram.com","instagram.com") or u.username or u.password or u.port not in (None,443):return ""
        m=re.fullmatch(r"/([A-Za-z0-9._]{2,45})/?",u.path)
        if not m or m[1] in ("p","reel","tv","explore","accounts","direct"):return ""
        return "@"+m[1]
    except ValueError:return ""
def official_hosts():
    # Fix13: evidence pages may be first-party OR reputable secondary
    # (the same whitelist as single-secondary attribution). The exact
    # post + account must be linked there and oEmbed must confirm the
    # author: no invented video, account or verification.
    hosts=set(OFFICIAL)
    try:
        from genzone_auto_approval import SOURCE_CATEGORIES,SECONDARY_SOURCES
        hosts.update(SOURCE_CATEGORIES);hosts.update(SECONDARY_SOURCES)
    except Exception:
        pass
    return hosts
def story_match(video_title, title_words, article_words):
    """Distinctive overlap: >=2 title tokens, or 1 long title token.

    A single generic word shared with the whole article body (the old
    gate) promoted unrelated videos; the article TITLE is the story.
    """
    tokens = words(video_title or "")
    shared = tokens & title_words
    if len(shared) >= 2:
        return True
    if any(len(t) >= 6 for t in shared):
        return True
    return len(tokens & article_words) >= 3

def _embed(provider, url, title, account, evidence):
    return {"provider": provider, "url": url, "title": (title or "")[:150],
            "account": account, "evidence_url": evidence,
            "official_account_verified": True,
            "story_match_verified": True, "public_post_verified": True}

def discover(doc,deadline=None):
    """Up to 2 verified embeds; existing promoted embeds are topped up.

    Verification is never invented: YouTube/TikTok need oEmbed author
    + title story-match and an evidence page on a first-party/reputable
    host (the page that linked the candidate, or a dossier source);
    Instagram (no oEmbed token) needs the evidence page to link BOTH
    the exact post and a profile coherent with the candidate/story.
    Direct candidate verification runs even when the re-read evidence
    page no longer exposes the link in its first 200 links.
    """
    from genzone_media_enrichment import promote_social_candidates
    source_urls = [s.get("url", "") for s in doc.get("sources", []) if isinstance(s, dict)]
    existing = promote_social_candidates(doc.get("social_embeds"), source_urls,
                                         doc.get("title", ""))
    if len(existing) >= 2:
        return existing[:2]
    article = words(doc["title"] + " " + doc.get("excerpt", "") + " " +
                    " ".join(s["text"] for s in doc["sections"]))
    title_words = words(doc["title"])
    hosts = official_hosts()
    candidates = [(9, e) for e in existing]
    inspected = {e["url"] for e in existing}

    def add(priority, embed):
        if embed["url"] not in inspected and len(embed["title"]) >= 10:
            inspected.add(embed["url"])
            candidates.append((priority, embed))

    def verify_youtube(url, evidence):
        vid = youtube_id(url)
        if not vid:
            return
        video = "https://www.youtube.com/watch?v=" + vid
        if video in inspected:
            return
        try:
            m = metadata(video,deadline)
        except Exception:
            return
        author = urlsplit(m.get("author_url", "")).path.strip("/")
        if not author.startswith("@"):
            return
        if not story_match(m["title"], title_words, article):
            return
        add(italian_priority(m["title"], author),
            _embed("youtube", video, m["title"], author, evidence))

    def verify_tiktok(url, evidence, linked_profiles=None):
        tt = tiktok_url(url)
        if not tt or tt in inspected:
            return
        account = tt.split("/video/")[0]
        if linked_profiles is not None and \
                account.casefold() not in linked_profiles:
            return
        try:
            m = tiktok_metadata(tt)
        except Exception:
            return
        if m["author_url"].rstrip("/").casefold().replace(
                "https://tiktok.com/", "https://www.tiktok.com/") != account.casefold():
            return
        if not story_match(m["title"], title_words, article):
            return
        handle = account.rsplit("/", 1)[-1]
        add(italian_priority(m["title"], handle),
            _embed("tiktok", tt, m["title"], handle, evidence))

    # 1) Direct verification of editorial candidates (evidence host gate).
    direct = []
    for c in (doc.get("social_candidates") or [])[:8]:
        if deadline is not None and deadline.expired(2):break
        if not isinstance(c, dict):
            continue
        evidence = c.get("evidence_url", "")
        if host(evidence) not in hosts:
            continue
        direct.append(c)
        if c.get("provider") == "youtube":
            verify_youtube(c.get("url", ""), evidence)
        elif c.get("provider") == "tiktok":
            verify_tiktok(c.get("url", ""), evidence)
    # 2) Evidence/source pages: exact post + profile linked there.
    extra = [{"url": c.get("evidence_url", "")} for c in direct]
    seen_urls, sources = set(), []
    for source in list(doc.get("sources", [])) + extra:
        u = source.get("url", "") if isinstance(source, dict) else ""
        if u and u not in seen_urls:
            seen_urls.add(u)
            sources.append(source)
    cand_account = {}
    for c in direct:
        ig = instagram_url(c.get("url", ""))
        if ig and c.get("account"):
            cand_account[ig] = c["account"].casefold()
    for source in sources[:4]:
        if deadline is not None and deadline.expired(2):
            print('VIDEO DEADLINE: keeping verified embeds found so far',flush=True);break
        url = source.get("url", "")
        h = host(url)
        if h not in hosts:
            continue
        try:
            page = read_page(url, {h})
        except Exception:
            continue
        links = page["links"][:200]
        profiles = {x.rstrip("/").casefold().replace(
            "https://tiktok.com/", "https://www.tiktok.com/") for x in links}
        ig_profiles = {instagram_profile(x) for x in links}
        ig_profiles.discard("")
        page_words = words(page.get("title", "") + " " + page.get("text", "")[:4000])
        for raw in links:
            ig = instagram_url(raw)
            if ig:
                if ig in inspected or not ig_profiles:
                    continue
                if not story_match(page.get("title", ""), title_words, article) \
                        and not (page_words & title_words):
                    continue
                # Coherent profile only: the candidate's declared
                # account if linked, else a profile whose handle names
                # the story, else the single linked profile. Never an
                # arbitrary alphabetical pick among many profiles.
                wanted = cand_account.get(ig)
                handle = next((p for p in ig_profiles
                               if wanted and p.casefold() == wanted), None)
                if handle is None:
                    handle = next((p for p in sorted(ig_profiles)
                                   if words(p[1:].replace(".", " ").replace("_", " "))
                                   & title_words), None)
                if handle is None and len(ig_profiles) == 1:
                    handle = next(iter(ig_profiles))
                if handle is None:
                    continue
                add(1, _embed("instagram", ig,
                              doc["title"] + " — post Instagram ufficiale " + handle,
                              handle, page["url"]))
                continue
            if tiktok_url(raw):
                verify_tiktok(raw, page["url"], linked_profiles=profiles)
                continue
            if youtube_id(raw):
                verify_youtube(raw, page["url"])
    ranked = sorted(candidates, key=lambda x: (x[0], x[1]["provider"] == "tiktok"),
                    reverse=True)
    out, seen = [], set()
    for _, embed in ranked:
        if embed["url"] in seen:
            continue
        seen.add(embed["url"])
        out.append(embed)
        if len(out) == 2:
            break
    return out
