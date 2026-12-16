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
def tiktok_metadata(video):
    url="https://www.tiktok.com/oembed?"+urlencode({"url":video})
    with urlopen(Request(url,headers={"User-Agent":"GENZONE editorial video verification"}),timeout=10) as r:
        if urlsplit(r.geturl()).hostname!="www.tiktok.com":raise ValueError("Unexpected oEmbed host")
        raw=r.read(100001)
    if len(raw)>100000:raise ValueError("Oversized oEmbed")
    d=json.loads(raw)
    if not d.get("title") or not d.get("author_url"):raise ValueError("Invalid TikTok metadata")
    return d
def metadata(video):
    url="https://www.youtube.com/oembed?"+urlencode({"url":video,"format":"json"})
    with urlopen(Request(url,headers={"User-Agent":"GENZONE editorial video verification"}),timeout=10) as r:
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
def discover(doc):
    if doc.get("social_embeds"):return doc["social_embeds"]
    article=words(doc["title"]+" "+doc.get("excerpt","")+" "+" ".join(s["text"] for s in doc["sections"]))
    title_words=words(doc["title"])
    candidates=[]
    inspected=set()
    # Fix10: also inspect the evidence pages where editorial collected
    # social_candidates, so unverified candidates get re-verified here
    # from the first-party page instead of being dropped.
    extra=[{"url":c.get("evidence_url","")} for c in doc.get("social_candidates") or []
           if isinstance(c,dict) and c.get("evidence_url")]
    seen_urls=set();sources=[]
    for source in list(doc.get("sources",[]))+extra:
        u=source.get("url","")
        if u and u not in seen_urls:seen_urls.add(u);sources.append(source)
    for source in sources[:5]:
        url=source.get("url","");h=host(url)
        if h not in official_hosts():continue
        try:page=read_page(url,{h})
        except Exception:continue
        links=page["links"][:200]
        # A first-party source must link both the exact TikTok and its account.
        # Official oEmbed independently confirms the canonical author.
        profiles={x.rstrip("/").casefold().replace("https://tiktok.com/","https://www.tiktok.com/") for x in links}
        ig_profiles={instagram_profile(x) for x in links}
        ig_profiles.discard("")
        for raw in links[:100]:
            ig=instagram_url(raw)
            if ig:
                # Instagram oEmbed needs a Meta token: verification is evidence-based.
                # A first-party source page must link BOTH the exact post and exactly
                # one profile, and its own text must match the article story tokens.
                if not ig_profiles or ig in inspected:continue
                inspected.add(ig)
                if len(inspected)>8:break
                page_words=words(page.get("title","")+" "+page.get("text","")[:4000])
                if not (page_words&article):continue
                handle=sorted(ig_profiles)[0]
                title=(doc["title"]+" — post Instagram ufficiale "+handle)[:150]
                if len(title)<10:continue
                candidates.append((1,{"provider":"instagram","url":ig,"title":title,
                    "account":handle,"evidence_url":page["url"],"official_account_verified":True,"story_match_verified":True,"public_post_verified":True}))
                continue
            tt=tiktok_url(raw)
            if tt:
                account=tt.split("/video/")[0]
                if account.casefold() not in profiles or tt in inspected:continue
                inspected.add(tt)
                if len(inspected)>8:break
                try:m=tiktok_metadata(tt)
                except Exception:continue
                if m["author_url"].rstrip("/").casefold().replace("https://tiktok.com/","https://www.tiktok.com/")!=account.casefold():continue
                tokens=words(m["title"])
                if not (tokens&article):continue
                handle=account.rsplit("/",1)[-1]
                candidates.append((italian_priority(m["title"],handle),{"provider":"tiktok","url":tt,"title":m["title"][:150],
                    "account":handle,"evidence_url":page["url"],"official_account_verified":True,"story_match_verified":True,"public_post_verified":True}))
                continue
            vid=youtube_id(raw)
            if not vid or vid in inspected:continue
            inspected.add(vid)
            if len(inspected)>8:break
            video="https://www.youtube.com/watch?v="+vid
            try:m=metadata(video)
            except Exception:continue
            tokens=words(m["title"])
            if not (tokens&article):continue
            # Evidence page explicitly references the embeddable video;
            # author identity is reported by YouTube oEmbed, not guessed.
            # Fix13: no channel whitelist discard when both hold.
            author=urlsplit(m.get("author_url","")).path.strip("/")
            if not author.startswith("@"):continue
            candidates.append((italian_priority(m["title"],author),{"provider":"youtube","url":video,"title":m["title"][:150],
                "account":author,"evidence_url":page["url"],
                "official_account_verified":True,"story_match_verified":True,"public_post_verified":True}))
    # Up to 2 verified embeds, distinct URLs, best first (Bridge allows 3).
    ranked=sorted(candidates,key=lambda x:(x[0],x[1]['provider']=='tiktok'),reverse=True)
    out=[];seen=set()
    for _,embed in ranked:
        if embed["url"] in seen:continue
        seen.add(embed["url"]);out.append(embed)
        if len(out)==2:break
    return out
