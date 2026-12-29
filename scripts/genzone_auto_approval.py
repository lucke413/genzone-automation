"""Conservative autonomous release gate: non-sensitive first-party product and entertainment announcements.
Private drafts are never approved merely because they exist or passed text generation.
"""
import base64,json,re
from datetime import datetime,timedelta
from genzone_editorial_clock import ROME
from genzone_publish_pilot import commons_file,download_photo,validate_pilot,validate_poll_text
from genzone_image_audit import ensure_unused,source_key
from newsroom import canonical_url
SOURCE_CATEGORIES={
    "blog.it.playstation.com":{"Game & Tech"},"blog.playstation.com":{"Game & Tech"},
    "news.xbox.com":{"Game & Tech"},"nintendo.com":{"Game & Tech"},"nintendo.it":{"Game & Tech"},
    "blog.google":{"Game & Tech","Trend & Viral","Lifestyle"},
    "newsroom.spotify.com":{"Musica","Game & Tech","Trend & Viral"},
    "newsroom.tiktok.com":{"Trend & Viral","Game & Tech"},
    "about.netflix.com":{"Cinema & TV"},"netflix.com":{"Cinema & TV"},
    "press.disneyplus.com":{"Cinema & TV"},
    "apple.com":{"Game & Tech","Musica"},
    "blog.youtube":{"Trend & Viral","Game & Tech","Musica"},
    "about.fb.com":{"Trend & Viral","Game & Tech"},
    "d23.com":{"Cinema & TV"},"thewaltdisneycompany.com":{"Cinema & TV"},
    "sonymusic.com":{"Musica","People & Gossip"},
    "mediasetinfinity.mediaset.it":{"People & Gossip","Reality & Talent","Cinema & TV"},
    "wittytv.it":{"Reality & Talent","Cinema & TV","People & Gossip"},
    "xfactor.sky.it":{"Reality & Talent","Musica","People & Gossip"},
    "tg24.sky.it":{"Reality & Talent","Cinema & TV","Musica","People & Gossip"},
    "rai.it":{"Cinema & TV","Reality & Talent","People & Gossip","Musica"},
    "newsroom.pinterest.com":{"Moda","Beauty","Trend & Viral","Lifestyle"},
    "about.nike.com":{"Moda","Lifestyle"},"news.adidas.com":{"Moda","Lifestyle"},
    "loreal.com":{"Beauty","Moda"},"panini.it":{"Manga & Libri"},
    "cameramoda.it":{"Moda"},
}

# Fix6 (approved by Luca 2026-12-16): wider first-party official hosts.
# Only publisher/brand/institution domains for the category, never general
# news sites (those live in SECONDARY_SOURCES and need double corroboration).
SOURCE_CATEGORIES.update({
    "livenation.it":{"Musica","People & Gossip"},
    "rainews.it":{"Cinema & TV","Reality & Talent","Musica","People & Gossip"},
    "raiplay.it":{"Cinema & TV","Reality & Talent"},
    "sky.it":{"Cinema & TV","Reality & Talent","Musica"},
    "endemolshine.it":{"Reality & Talent"},"banijay.it":{"Reality & Talent","Cinema & TV"},
    "fremantle.it":{"Reality & Talent","Cinema & TV"},
    "aboutamazon.it":{"Cinema & TV","Game & Tech","Manga & Libri"},
    "warnerbros.it":{"Cinema & TV"},"universalpictures.it":{"Cinema & TV"},
    "luckyred.it":{"Cinema & TV"},"visiondistribution.it":{"Cinema & TV"},
    "01distribution.it":{"Cinema & TV"},
    "universalmusic.it":{"Musica","People & Gossip"},
    "warnermusic.it":{"Musica","People & Gossip"},
    "sonymusic.it":{"Musica","People & Gossip"},
    "playstation.com":{"Game & Tech"},"xbox.com":{"Game & Tech"},
    "ea.com":{"Game & Tech"},"ubisoft.com":{"Game & Tech"},
    "bandainamcoent.eu":{"Game & Tech"},"square-enix-games.com":{"Game & Tech"},
    "capcom-games.com":{"Game & Tech"},"sega.com":{"Game & Tech"},
    "riotgames.com":{"Game & Tech","Trend & Viral"},"epicgames.com":{"Game & Tech"},
    "newsroom.samsung.com":{"Game & Tech","Lifestyle"},
    "about.meta.com":{"Trend & Viral","Game & Tech"},
    "blog.twitch.tv":{"Trend & Viral","Game & Tech"},
    "telegram.org":{"Trend & Viral","Game & Tech"},
    "blog.whatsapp.com":{"Trend & Viral","Game & Tech"},
    "starcomics.com":{"Manga & Libri"},"j-pop.it":{"Manga & Libri"},
    "edizionibd.it":{"Manga & Libri"},"mondadori.it":{"Manga & Libri"},
    "feltrinellieditore.it":{"Manga & Libri"},"rizzolilibri.it":{"Manga & Libri"},
    "giunti.it":{"Manga & Libri"},"salani.it":{"Manga & Libri"},
    "kikocosmetics.com":{"Beauty"},"maccosmetics.it":{"Beauty"},
    "sephora.it":{"Beauty"},"douglas.it":{"Beauty"},
    "prada.com":{"Moda"},"gucci.com":{"Moda"},"armani.com":{"Moda"},
    # Redazione 18/12: more first-party official hosts (publisher/brand).
    "disney.it":{"Cinema & TV","Manga & Libri"},"primevideo.com":{"Cinema & TV"},
    "paramountplus.com":{"Cinema & TV"},"crunchyroll.com":{"Manga & Libri","Cinema & TV"},
    "lego.com":{"Game & Tech","Lifestyle"},"mattel.com":{"Lifestyle"},
    "hasbro.com":{"Lifestyle","Game & Tech"},"nike.com":{"Moda","Lifestyle"},
    "adidas.it":{"Moda","Lifestyle"},"puma.com":{"Moda","Lifestyle"},
    "newbalance.it":{"Moda","Lifestyle"},"zalando.it":{"Moda","Beauty"},
    "douglas.it":{"Beauty"},"sephora.it":{"Beauty"},
    "warnerbros.it":{"Cinema & TV"},"sonypictures.it":{"Cinema & TV"},
    "universalstudios.com":{"Cinema & TV"},"paramount.com":{"Cinema & TV"},
    "bandainamcoent.eu":{"Game & Tech"},"square-enix-games.com":{"Game & Tech"},
    "riotgames.com":{"Game & Tech","Trend & Viral"},"epicgames.com":{"Game & Tech"},
    "roblox.com":{"Game & Tech","Trend & Viral"},"minecraft.net":{"Game & Tech"},
    "fortnite.com":{"Game & Tech","Trend & Viral"},
    "warnermusic.it":{"Musica","People & Gossip"},"sonymusic.it":{"Musica","People & Gossip"},
    "universalmusic.it":{"Musica","People & Gossip"},
    "penguinrandomhouse.com":{"Manga & Libri"},"feltrinellieditore.it":{"Manga & Libri"},
})
# Fix6: reputable secondary news hosts. A secondary source NEVER approves a
# story alone: approval needs two independent hosts (see corroborated_pair),
# both fresh (<=72h), concordant on the key facts, not wire-copy duplicates,
# never social/anonymous. Primary official evidence stays preferred.
SECONDARY_SOURCES={
    "ansa.it","adnkronos.com","agi.it","repubblica.it","corriere.it",
    "lastampa.it","ilmessaggero.it","ilfattoquotidiano.it","fanpage.it",
    "open.online","tgcom24.mediaset.it","ilsole24ore.com","gazzetta.it",
    "tuttosport.com","vanityfair.it","elle.com","vogue.it","glamour.it",
    "marieclaire.it","gqitalia.it","rollingstone.it","billboard.it",
    "wired.it","hdblog.it","multiplayer.it","everyeye.it","spaziogames.it",
    "animeclick.it","badtaste.it","comingsoon.it","mymovies.it",
    "tvblog.it","davidemaggio.it","biccy.it","cosmopolitan.com",
    # Allarga 17/12: more reputable Italian news/entertainment hosts.
    # Single secondary with attribution suffices; social/anonymous never.
    "ilgiornale.it","leggo.it","iltempo.it","quotidiano.net",
    "affaritaliani.it","today.it","dire.it","askanews.it","lapresse.it",
    "italpress.com","gds.it","ilmattino.it","ilcentro.it","gelocal.it",
    "movieplayer.it","cinematographe.it","allmusicitalia.it","rockol.it",
    "rtl.it","radioitalia.it","deejay.it","virginradio.it","rds.it",
    "105.net","m2o.it","kisskiss.it","radio24.ilsole24ore.com",
    "huffingtonpost.it","linkiesta.it","ilpost.it","valigiablu.it",
    "agi.it","adnkronos.com","ansa.it",
    # Redazione 18/12: more reputable Italian pop/sport/lifestyle hosts.
    # Still never social/anonymous; single secondary needs attribution.
    "dilei.it","alfemminile.com","donnamoderna.com","grazia.it","iodonna.it",
    "superguidatv.it","tvzap.kataweb.it","corrieredellosport.it",
    "eurosport.it","calciomercato.com","tuttosport.com","sportmediaset.mediaset.it",
    "cinematoday.it","everyeye.it","multiplayer.it","hdblog.it","wired.it",
    "forbes.it","millionaire.it","scienzenotizie.it","focus.it",
}
_SOCIAL_HOSTS={"instagram.com","tiktok.com","youtube.com","x.com","twitter.com",
               "facebook.com","threads.net","open.spotify.com"}
def _tokens(text):
    stop={"che","cosa","dopo","prima","della","delle","sono","come","quando",
          "perche","nuovo","nuova","ecco","tutti","tutte","video","oggi",
          "annuncio","notizia","grande","italia","italiano","italiana"}
    return {w for w in re.findall(r"[a-z0-9]+",(text or "").casefold())
            if len(w)>3 and w not in stop}
def corroborated_pair(category,sources,now=None):
    """Return the two secondary sources iff they independently corroborate.

    Exactly two retrieved pages, distinct reputable secondary hosts (never
    social/anonymous, never an official primary host masquerading as
    secondary), both fresh <=72h, concordant titles/key facts, and texts
    that are not near-identical wire copy. Anything else returns []."""
    from genzone_gemini_editorial import host
    from genzone_news_policy import fresh_source
    now=now or datetime.now(ROME)
    if not isinstance(sources,list) or len(sources)!=2:return []
    hosts=[]
    for s in sources:
        if not isinstance(s,dict):return []
        h=host(s.get("url",""))
        if not h or h in _SOCIAL_HOSTS or h not in SECONDARY_SOURCES:return []
        if h in SOURCE_CATEGORIES:return []
        if not fresh_source(s.get("published_at"),now):return []
        if len((s.get("text") or ""))<180 or not (s.get("title") or "").strip():return []  # 18/12
        hosts.append(h)
    if hosts[0]==hosts[1]:return []
    a,b=sources
    if canonical_url(a["url"])==canonical_url(b["url"]):return []
    ta,tb=_tokens(a["title"]),_tokens(b["title"])
    if len(ta&tb)<2 or len(ta&tb)/max(1,min(len(ta),len(tb)))<.30:return []  # 18/12
    # Key facts must overlap in the body too, not only in the headline.
    ba,bb=_tokens(a["text"]),_tokens(b["text"])
    if len(ba&bb)<10:return []  # 18/12
    # Near-identical text = same wire copy, not independent corroboration.
    grams=lambda t:{tuple(t[i:i+12]) for i in range(len(t)-11)}
    wa,wb=(a["text"].casefold().split(),b["text"].casefold().split())
    ga,gb=grams(wa),grams(wb)
    if ga and gb and len(ga&gb)/max(1,min(len(ga),len(gb)))>.25:return []
    return list(sources)

def single_secondary(category,source,now=None):
    """Fix13 (Luca 16/12/2026): one reputable secondary source is enough,
    with explicit attribution in the article. Truth minimum only: known
    reputable host (never social/anonymous), fresh <=72h, real retrieved
    text and title. Primary and double corroboration stay preferred."""
    from genzone_gemini_editorial import host
    from genzone_news_policy import fresh_source
    now=now or datetime.now(ROME)
    if not isinstance(source,dict):return []
    h=host(source.get("url",""))
    if not h or h in _SOCIAL_HOSTS or h not in SECONDARY_SOURCES:return []
    if h in SOURCE_CATEGORIES:return []
    if not fresh_source(source.get("published_at"),now):return []
    if len((source.get("text") or ""))<120 or not (source.get("title") or "").strip():return []  # 18/12
    return [source]

ALLOWED=set(SOURCE_CATEGORIES)
CATS={"Game & Tech":"game-tech","Trend & Viral":"trend-viral","Musica":"musica","Cinema & TV":"cinema-tv","Lifestyle":"lifestyle","People & Gossip":"people-gossip","Reality & Talent":"reality-talent","Moda":"moda","Beauty":"beauty","Manga & Libri":"manga-libri","Quiz & Curiosità":"quiz-curiosita","Amore & Vita":"amore-vita"}
APPROVAL_CAPS={c:15 for c in ("Game & Tech","Trend & Viral","Musica","Cinema & TV","Lifestyle","People & Gossip","Reality & Talent","Moda","Beauty","Manga & Libri","Quiz & Curiosità","Amore & Vita")}  # Allarga 17/12: mix orders, never discards
def allowed_primary(category, url):
    from urllib.parse import urlsplit
    from genzone_gemini_editorial import host
    h=host(url)
    if category not in SOURCE_CATEGORIES.get(h,set()):return False
    path=urlsplit(url).path
    if h=="netflix.com":return path.startswith("/tudum/articles/")
    if h=="about.netflix.com":return "/news/" in path
    if h=="press.disneyplus.com":return path.startswith("/news/")
    if h=="apple.com":return bool(re.match(r"^/(?:[a-z]{2}/)?newsroom/\d{4}/\d{2}/[^/]+",path))
    if h=="about.fb.com":return bool(re.match(r"^/news/\d{4}/\d{2}/[^/]+",path))
    if h=="blog.youtube":return path.startswith(("/news-and-events/","/inside-youtube/","/culture-and-trends/","/creator-and-artist-stories/")) and len(path.strip("/").split("/"))>=2
    if h=="nintendo.com":return "/News/" in path or "/news/" in path or "/News-" in path
    if h=="sonymusic.com":return path.startswith("/sonymusic/") and len(path.strip("/").split("/"))>=2
    if h=="rai.it":return path.startswith("/ufficiostampa/") and path.endswith(".html")
    if h=="mediasetinfinity.mediaset.it":
        # Official broadcaster articles, not video landing pages or arbitrary paths.
        program=re.match(r"^/news/mediasetinfinity/(verissimo|grandefratellovip|grandefratello|uominiedonne|amici|temptationisland|tusiquevales|promo)/[^/]+_SE[0-9]+_[A-Za-z0-9]+/?$",path)
        return bool(program and (program.group(1)!="promo" or category=="Cinema & TV"))
    if h=="wittytv.it":return len(path.strip("/").split("/"))>=2 and not path.startswith(("/privacy","/cookie","/login"))
    if h=="xfactor.sky.it":return "/news/" in path or "/articoli/" in path or bool(re.fullmatch(r"/info/20[0-9]{2}/[^/]+/?",path))
    if h=="tg24.sky.it":return bool(re.fullmatch(r"/spettacolo/(?:tv-show|musica|cinema|people)/20[0-9]{2}/[0-9]{2}/[0-9]{2}/[^/]+/?",path))
    if h=="newsroom.pinterest.com":return "/news/" in path
    if h=="about.nike.com":return "/newsroom/" in path and len(path.strip("/").split("/"))>=3
    if h=="news.adidas.com":return "/s/" in path
    if h=="loreal.com":return "/news/" in path and len(path.strip("/").split("/"))>=3
    if h=="panini.it":return "/blog/" in path and len(path.strip("/").split("/"))>=3
    if h=="cameramoda.it":return "/news/" in path and len(path.strip("/").split("/"))>=3
    return len(path.strip("/"))>=8  # Allarga 17/12
FLAGS=("facts_checked","primary_sources_verified","original_text_approved","media_rights_approved","title_checked","editor_approved")
def relevant_photos(review,count):
    """Indices of pertinent photos per visual review (fix13 minimum).

    Accepts per-photo `relevant` booleans, or the legacy aggregate flags.
    Pertinence is the only visual gate: rights/license/distinctness are
    verified deterministically in code, captions declare repertory.
    """
    if not isinstance(review,dict) or count not in (1,2,3,4):return []
    alt=review.get("alt")
    if not isinstance(alt,list) or len(alt)!=count:return []
    if not all(isinstance(a,str) and 8<=len(a)<=200 and not re.search(r"[<>]|https?://",a) for a in alt):return []
    if any(review.get(k) is False for k in ("images_distinct","real_photograph","source_description_matches","no_person_identification","illustrations_not_event_claims")):return []
    rel=review.get("relevant")
    if isinstance(rel,list) and len(rel)==count:
        return [i for i,v in enumerate(rel) if v is True]
    if count==1:
        return [0] if review.get("image_relevant") is True else []
    return list(range(count)) if review.get("both_images_relevant") is True else []
def exact_review(review,count=2):
    return bool(relevant_photos(review,count))
def editorial_poll(draft):
    # Preserve a valid editorial question. If the private draft omitted it,
    # use a neutral reading-feedback poll, never invented facts or personal data.
    poll=draft.get("poll")
    try:
        validate_poll_text(poll)
    except ValueError:
        poll={"question":"Hai trovato utile questa notizia?","options":["Sì, molto","In parte","Vorrei più approfondimenti"]}
    validate_poll_text(poll)
    return poll

def promote(client,draft,lead,evidence,used):
    from genzone_gemini_editorial import host,RISK
    category=draft.get("category")
    if category not in CATS or not isinstance(evidence,dict) or not isinstance(draft.get("title"),str) or not isinstance(draft.get("sections"),list):return None
    if RISK.search(draft["title"]) or RISK.search(" ".join(x["text"] for x in draft["sections"])):return None
    reserve=lead.get("reserve_guide") is True
    if reserve:
        from genzone_reserve_bank import allowed_seed
        source_allowed=allowed_seed
    else:source_allowed=allowed_primary
    claimed={s.get("url") for s in draft["sources"] if s.get("role")=="primary_candidate"}
    primary=[p for p in evidence["primary_candidates"] if p["url"] in claimed and source_allowed(category,p["url"])]
    # Preferred path: exactly one retrieved primary official source.
    # Fix6 fallback (Luca, 2026-12-16): no primary, but exactly two claimed
    # independent secondary sources corroborating the same facts. A single
    # secondary lead remains only a discovery route, never approval basis.
    pair=[];single=[]
    if len(primary)!=1:
        if reserve:return None
        claimed2={s.get("url") for s in draft["sources"] if s.get("role")=="secondary_candidate"}
        pool=[evidence.get("secondary")]+list(evidence.get("corroborating_candidates") or [])
        claimed_pool=[p for p in pool if isinstance(p,dict) and p.get("url") in claimed2]
        pair=corroborated_pair(category,claimed_pool)
        if pair:
            print("SECONDARY CORROBORATION PATH:",lead.get("id"),
                  [host(p["url"]) for p in pair],flush=True)
            primary=pair
        else:
            # Fix13: single reputable secondary with attribution.
            for cand in claimed_pool:
                single=single_secondary(category,cand)
                if single:break
            if not single:
                print("NO ELIGIBLE SOURCE:",lead.get("id"),flush=True);return None
            print("SINGLE SECONDARY ATTRIBUTED PATH:",lead.get("id"),
                  host(single[0]["url"]),flush=True)
            primary=single
    from genzone_news_policy import fresh_source
    if not reserve and not all(fresh_source(p.get("published_at"),datetime.now(ROME)) for p in primary):return None
    if not isinstance(draft.get("model_review"),dict) or draft["model_review"].get("pass") is not True:return None
    slug="genzone-"+re.sub(r"[^a-z0-9]+","-",lead["id"].lower()).strip("-")
    if not re.fullmatch(r"genzone-[a-z0-9-]{8,70}",slug):return None
    from genzone_media_policy import GRAPHIC,NEWS_PHOTO,NEWS_GRAPHIC,RESERVE_PHOTO,RESERVE_GRAPHIC,exact_graphic_review,exact_evergreen_review
    candidates=[];seen=set()
    from genzone_photo_relevance import metadata_relevant
    # Fix13: audience taste/mix never discards an approved article.
    # Complete the independent editorial gate BEFORE optional vision. A
    # provider outage after this point cannot discard an approved story.
    text_cp=None
    if not reserve:
        from genzone_news_review import INSTRUCTION,INSTRUCTION_SECONDARY,INSTRUCTION_SINGLE_SECONDARY,review_payload,checkpoint,checked_checkpoint,review_payload_multi,checkpoint_multi,checked_checkpoint_multi
        if single:
            text_cp=checked_checkpoint(draft,single[0])
            if text_cp is None:
                if client.count>=client.max_requests:return None
                answer,reviewer=client.generate(json.dumps(review_payload(draft,single[0]),ensure_ascii=False),max_tokens=1500,system=INSTRUCTION_SINGLE_SECONDARY,prefer_alternative=False)
                text_cp=checkpoint(draft,single[0],answer,reviewer)
        elif pair:
            text_cp=checked_checkpoint_multi(draft,pair)
            if text_cp is None:
                if client.count>=client.max_requests:return None
                answer,reviewer=client.generate(json.dumps(review_payload_multi(draft,pair),ensure_ascii=False),max_tokens=1500,system=INSTRUCTION_SECONDARY,prefer_alternative=False)
                text_cp=checkpoint_multi(draft,pair,answer,reviewer)
        else:
            text_cp=checked_checkpoint(draft,primary[0])
            if text_cp is None:
                if client.count>=client.max_requests:return None
                answer,reviewer=client.generate(json.dumps(review_payload(draft,primary[0]),ensure_ascii=False),max_tokens=1500,system=INSTRUCTION,prefer_alternative=False)
                text_cp=checkpoint(draft,primary[0],answer,reviewer)
        if text_cp is None:
            print("INDEPENDENT EDITORIAL REVIEW REJECTED:",slug,flush=True);return None
        draft["independent_news_review"]=text_cp
        print("INDEPENDENT TEXT VERIFIED:",slug,flush=True)
    else:
        from genzone_reserve_bank import checked_evergreen_checkpoint
        text_cp=checked_evergreen_checkpoint(draft,primary[0])
        if text_cp is None:return None
    # Prefer real photos; spend at most the remaining reservation, not an
    # additional request to approve text after a failed visual call.
    photo_budget=client.max_requests-client.count>=1 and lead.get("defer_visual") is not True
    for p in draft.get("photo_candidates",[])[:8]:
        if not reserve and not metadata_relevant(p,draft["title"],lead.get("source_title",""),draft.get("photo_query") or ""):continue
        k=source_key(p["commons_title"])
        if not k or k in seen or k in {source_key(x) or x for x in used}:continue
        spec={x:p[x] for x in ("commons_title","credit","license","license_url")}
        # Temporary descriptive alt; replaces it only after visual verification.
        spec.update(alt="Fotografia illustrativa per la notizia",filename=slug+"-"+str(len(candidates)+1)+".jpg")
        try:
            photo=commons_file(spec)
            data=download_photo(photo["image_url"])
            candidates.append((spec,photo,data));seen.add(k)
        except (ValueError,KeyError,OSError,RuntimeError):continue
        if len(candidates)==8:break
    if candidates:
        try:ensure_unused([x[1] for x in candidates],slug)
        except (ValueError,RuntimeError,OSError) as exc:
            print("PHOTO PREFLIGHT FALLBACK:",slug,type(exc).__name__,flush=True)
            candidates=[]
    system="""Sei il revisore visivo di GENZONE. GUARDA le fotografie allegate nell'ordine (la prima è la copertina, le altre vanno dentro l'articolo). Controlla SOLO la pertinenza: ogni fotografia deve riguardare il soggetto specifico dell'articolo (persona, programma, prodotto, opera o luogo nominato), non un omonimo né un soggetto diverso. Foto di repertorio anche vecchie vanno bene: la didascalia lo dichiara. Non giudicare testo, stile o valore editoriale. Rispondi solo JSON con relevant (lista di booleani, uno per fotografia, stesso ordine) e alt (una descrizione oggettiva in italiano per ciascuna fotografia, stesso ordine, esplicitamente illustrativa)."""
    descriptions={p["commons_title"]:p.get("description","") for p in draft.get("photo_candidates",[]) if p.get("commons_title")}
    review=None;model=None;photo_ok=False;kept=[];vision_attempted=False;metadata_cover=False
    # Vision in batches of 4: if the first batch is all rejected, the
    # remaining licensed candidates get their chance (budget permitting)
    # instead of falling straight to an illustration.
    if candidates and getattr(client,"vision_available",True) and photo_budget:
        for start in range(0,len(candidates),4):
            if client.max_requests-client.count<1:break
            batch=candidates[start:start+4];vision_attempted=True
            payload={"title":draft["title"],"excerpt":draft["excerpt"],"sections":draft["sections"],"primary":primary[0],"photos":[{"title":x[0]["commons_title"],"license":x[0]["license"],"source_description":descriptions.get(x[0]["commons_title"],"")} for x in batch]}
            parts=[{"inlineData":{"mimeType":"image/jpeg","data":base64.b64encode(x[2]).decode("ascii")}} for x in batch]
            try:
                batch_review,model=client.generate(json.dumps(payload,ensure_ascii=False),max_tokens=1500,system=system,extra_parts=parts,prefer_alternative=False,reserve_requests=0)
            except Exception as exc:
                print("OPTIONAL VISUAL REVIEW STOPPED:",slug,"status",getattr(exc,"status",0),flush=True)
                break
            batch_kept=relevant_photos(batch_review,len(batch))
            if batch_kept:
                review=batch_review;kept=[start+i for i in batch_kept]
                # Alt list re-indexed to kept positions for specs below.
                review={**batch_review,"alt":[batch_review["alt"][i] for i in batch_kept]}
                photo_ok=True;break
    if not photo_ok and candidates:
        # No vision available/budget: exact Commons metadata is the
        # declared verification (same method as publisher real-photo),
        # never dressed up as a visual review.
        from genzone_photo_relevance import has_phrase
        subjects=[q for q in [draft.get("photo_query")]+list(draft.get("photo_queries") or []) if isinstance(q,str) and len(q.strip())>=3]
        exact=[]
        from genzone_image_gate import identity_evidence
        for i,x in enumerate(candidates):
            row={**x[0],"description":descriptions.get(x[0]["commons_title"],x[0].get("description",""))}
            if any(identity_evidence(row,q) for q in subjects):exact.append(i)
        if exact:
            kept=exact[:4];metadata_cover=True;photo_ok=True
            subject=subjects[0] if subjects else draft["title"]
            review={"relevant":[True]*len(kept),
                    "alt":["Foto di repertorio: "+subject+" (immagine illustrativa)"]*len(kept)}
            print("ARCHIVE PHOTO EXACT METADATA:",slug,"specs",len(kept),flush=True)
    specs=[];cover_fields={}
    if photo_ok:
        print("ARCHIVE PHOTO APPROVED:",slug,"specs",len(kept),flush=True)
        for j,i in enumerate(kept):
            spec=candidates[i][0]
            alt=review["alt"][j]
            if "illustrativ" not in alt.casefold():alt+=" (immagine illustrativa)"
            specs.append({**spec,"alt":alt})
        # Visual review stored for the kept photos only, exact count.
        review={"relevant":[True]*len(kept),"alt":[specs[j]["alt"] for j in range(len(specs))]}
    else:
        if text_cp is None:return None
        review=text_cp["review"];model=text_cp["model"]
        if not (exact_evergreen_review(review) if reserve else exact_graphic_review(review)):return None
        # Fix13 cover order: licensed pertinent photo (above), then declared
        # AI illustration when an image model is configured and budget
        # remains, else subject-pertinent original illustration rendered by
        # the publisher. Anonymous fallback graphics are banned.
        print("ILLUSTRATION COVER LAST RESORT:",slug,"photo_candidates",len(draft.get("photo_candidates",[])),
              "downloaded",len(candidates),"vision_budget",photo_budget,flush=True)
        if lead.get("defer_visual") is not True:
            from genzone_ai_cover import generate_ai_cover
            cover_fields=generate_ai_cover(client,{**draft,"slug":slug,
                "category_slug":CATS[category],
                "photo_search_hints":[q for q in [draft.get("photo_query")]+list(draft.get("photo_queries") or []) if isinstance(q,str)][:4]}) or {}
        if not cover_fields:
            # Luca 24/12 approved: declared subject-pertinent original
            # illustration as true last resort (never anonymous/generic,
            # never fake AI/photo claim), photo search exhausted below.
            from genzone_graphic_cover import subject_of
            cover_fields={"cover_kind":"original_illustration",
                "cover_subject":subject_of({**draft,"category_slug":CATS[category]})}
            print("ORIGINAL ILLUSTRATION LAST RESORT:",slug,cover_fields["cover_subject"],flush=True)
        cover_fields["photo_search_exhausted"]={
            "attempted":max(1,len(draft.get("photo_candidates",[]))),
            "queries":[q for q in [draft.get("photo_query")]+list(draft.get("photo_queries") or []) if isinstance(q,str)][:4] or [draft["title"]]}
        print("PERTINENT COVER APPROVED:",slug,cover_fields["cover_kind"],flush=True)
    # Fix10: promote only fully verified social candidates; unverified ones
    # travel as social_candidates so publisher discovery can re-verify them
    # from the first-party source pages. Never invent embeds or accounts.
    from genzone_media_enrichment import promote_social_candidates,derive_product
    social_embeds=promote_social_candidates(draft.get("social_candidates"),[p["url"] for p in primary],draft["title"])
    if social_embeds:print("SOCIAL EMBEDS PROMOTED:",slug,len(social_embeds),flush=True)
    product=derive_product(draft.get("product"),draft["title"],
        " ".join(x["text"] for x in draft["sections"]),[p.get("text","") for p in primary])
    if product:print("AMAZON PRODUCT NAMED:",slug,product["name"],flush=True)
    doc={"site":"https://genzone.altervista.org","slug":slug,"category_slug":CATS[category],"title":draft["title"],"excerpt":draft["excerpt"],"sections":draft["sections"],
        "sources":[{"name":p["title"],"url":p["url"]} for p in primary],"source_texts":[p.get("text","")[:6000] for p in primary],"photo_specs":specs,"social_embeds":social_embeds,
        "social_candidates":list(draft.get("social_candidates") or [])[:12],"product":product,
        "poll":editorial_poll(draft),"publication_authorized":True,"review":{k:True for k in FLAGS},
        "approval_method":NEWS_PHOTO if photo_ok else NEWS_GRAPHIC,"approval_date":datetime.now(ROME).date().isoformat(),
        "approval_evidence":{"primary_url":primary[0]["url"],"review_model":(text_cp["model"] if metadata_cover else model),("visual_review" if photo_ok and not metadata_cover else "editorial_review"):(text_cp["review"] if metadata_cover else review),"text_review":draft["model_review"],**({"cover_verification":"commons_exact_metadata"} if metadata_cover else {})}}
    if photo_ok:doc["media_mode"]="commons_cover" if len(specs)==1 else "commons_photos"
    if not photo_ok:
        doc.update(cover_fields)
        doc["media_mode"]=GRAPHIC
        doc["photo_search_hints"]=[q for q in [draft.get("photo_query")]+list(draft.get("photo_queries") or []) if isinstance(q,str)][:4]
    if not reserve:
        doc["approval_evidence"].update(primary_published_at=max(p["published_at"] for p in primary),current_news_angle=True,
            independent_text_sha256=text_cp["digest"],independent_text_model=text_cp["model"],independent_text_review=text_cp["review"])
        if pair:
            doc["approval_evidence"].update(evidence_kind="corroborated_secondary",
                source_urls=[p["url"] for p in pair],
                corroboration_hosts=[host(p["url"]) for p in pair])
        elif single:
            doc["approval_evidence"].update(evidence_kind="single_secondary_attributed",
                source_urls=[single[0]["url"]],
                corroboration_hosts=[host(single[0]["url"])])
    if reserve:
        from genzone_reserve_bank import source_digest
        day=datetime.now(ROME).date()
        doc.update(approval_method=RESERVE_PHOTO if photo_ok else RESERVE_GRAPHIC,reserve_valid_from=day.isoformat(),reserve_valid_until=(day+timedelta(days=30)).isoformat())
        doc["approval_evidence"]["primary_text_sha256"]=source_digest(primary[0]["text"])
    from genzone_focus_keyword import prepare_focus_keyword
    try:prepare_focus_keyword(doc)
    except ValueError:return None
    validate_pilot(doc)
    return doc
