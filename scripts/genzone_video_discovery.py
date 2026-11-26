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
def discover(doc):
    if doc.get("social_embeds"):return doc["social_embeds"]
    article=words(doc["title"]+" "+doc.get("excerpt","")+" "+" ".join(s["text"] for s in doc["sections"]))
    title_words=words(doc["title"])
    candidates=[]
    inspected=set()
    for source in doc.get("sources",[])[:3]:
        url=source.get("url","");h=host(url)
        if h not in OFFICIAL:continue
        try:page=read_page(url,{h})
        except Exception:continue
        links=page["links"][:200]
        # A first-party source must link both the exact TikTok and its account.
        # Official oEmbed independently confirms the canonical author.
        profiles={x.rstrip("/").casefold().replace("https://tiktok.com/","https://www.tiktok.com/") for x in links}
        for raw in links[:100]:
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
                if len(tokens&article)<2 or not tokens&title_words:continue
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
            if len(tokens&article)<2 or not tokens&title_words:continue
            # First-party page explicitly references the original embeddable video.
            # The author identity is reported by YouTube, not guessed.
            author=urlsplit(m.get("author_url","")).path.strip("/")
            if author.casefold() not in CHANNELS.get(h,set()):continue
            candidates.append((italian_priority(m["title"],author),{"provider":"youtube","url":video,"title":m["title"][:150],
                "account":author,"evidence_url":page["url"],
                "official_account_verified":True,"story_match_verified":True,"public_post_verified":True}))
    return [max(candidates,key=lambda x:(x[0],x[1]['provider']=='tiktok'))[1]] if candidates else []
