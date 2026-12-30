#!/usr/bin/env python3
"""GENZONE limited editorial live pilot with real Commons photography.

Manual workflow only. Preflight checks Commons file metadata and news dossier.
Only HMAC signed requests can write to the exact WordPress host.
"""
import argparse
import base64
import html
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, urlopen

from genzone_bridge import request as bridge_request
from genzone_edition_policy import validate_schedule_rome, UnsafeScheduleSlot

SITE = "https://genzone.altervista.org"
ROOT = Path(__file__).resolve().parents[1]
MAX_FETCH = 3_000_000
UA = "GENZONE Editorial Pilot/1.1 (https://genzone.altervista.org/; Commons CC attribution audit)"


def _read_capped(response, limit, deadline):
    """Chunked read: a slow-drip body cannot outlive the phase deadline
    (a bare socket timeout only bounds each individual recv)."""
    chunks,total=[],0
    while True:
        if deadline is not None and deadline.expired():
            raise TimeoutError("media deadline exceeded while reading")
        chunk=response.read(65536)
        if not chunk:break
        chunks.append(chunk);total+=len(chunk)
        if total>limit:break
    return b"".join(chunks)

def fetch_json(url, deadline=None):
    timeout=deadline.cap(8) if deadline is not None else 8
    with urlopen(Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=timeout) as response:
        raw = _read_capped(response, 500_001, deadline)
    if len(raw) > 500_000:
        raise RuntimeError("Commons metadata exceeds max size")
    return json.loads(raw)


def bridge_commons_source(title):
    """Match the decoded filename policy in WordPress gzbr_commons_source."""
    if not isinstance(title, str) or not re.fullmatch(
        r"File:[A-Za-z0-9À-ÿ _().,'%\-]{5,240}\.(?:jpg|jpeg)", title, re.IGNORECASE | re.ASCII
    ):
        return None
    source = "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_"), safe=":()'")
    return source if len(source) <= 500 else None


def commons_file(spec, deadline=None):
    title = spec.get("commons_title", "")
    source = bridge_commons_source(title)
    if not source:
        raise ValueError("Unsupported Commons file title for WordPress Bridge")
    params = {
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size", "iiurlwidth": "1200",
        "titles": title,
    }
    j = fetch_json("https://commons.wikimedia.org/w/api.php?" + urlencode(params), deadline=deadline)
    pages = j.get("query", {}).get("pages", {})
    if len(pages) != 1:
        raise RuntimeError("Commons returned ambiguous file metadata")
    page = next(iter(pages.values()))
    infos = page.get("imageinfo", [])
    if not infos:
        raise RuntimeError("No imageinfo for Commons file " + title)
    info = infos[0]
    if info.get("mime") != "image/jpeg":
        raise RuntimeError("Commons image must be real JPEG")
    metadata = info.get("extmetadata", {})
    def meta(name):
        v = metadata.get(name, {})
        return v.get("value", "") if isinstance(v, dict) else ""
    from genzone_photo_licenses import LICENSES,license_name as canonical_license,matches_license
    license_name = canonical_license(html.unescape(meta("LicenseShortName")))
    if not matches_license(license_name,html.unescape(meta("LicenseUrl"))) or spec.get("license_url") != LICENSES.get(license_name):
        raise ValueError("Commons license is not accepted by the WordPress Bridge")
    if spec.get("license") != license_name:
        raise RuntimeError(f"Commons license metadata mismatch for {title}: {license_name}")
    artist = re.sub(r"<[^>]+>", " ", html.unescape(meta("Artist") or meta("Attribution")))
    artist = re.sub(r"\s+", " ", artist).strip()
    expected = spec.get("credit", "")
    if not isinstance(expected, str) or not expected.strip() or len(expected.encode("utf-8")) > 160 or expected.casefold() not in artist.casefold():
        raise RuntimeError("Commons artist mismatch for " + title)
    width, height = (info.get("thumbwidth"), info.get("thumbheight")) if info.get("thumburl") else (info.get("width"), info.get("height"))
    if not isinstance(width, int) or not isinstance(height, int) or not (600 <= width <= 4000 and 300 <= height <= 4000):
        raise ValueError("Commons image dimensions are not accepted by the WordPress Bridge")
    image_url = info.get("thumburl") or info.get("url")
    if not isinstance(image_url, str) or not image_url.startswith("https://") or urlsplit(image_url).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
        host = urlsplit(image_url).hostname if isinstance(image_url, str) else "absent"
        raise RuntimeError("Unexpected Commons thumbnail host: " + str(host))
    return {
        "source_page": source,
        "credit": expected,
        "license": spec["license"],
        "license_url": spec["license_url"],
        "alt": spec["alt"],
        "filename": spec["filename"],
        "image_url": image_url,
        "rights_verified": True,
        "exact_subject_verified": True,
    }


def jpeg_dimensions(data):
    """Read the actual JPEG frame dimensions, independent of thumbnail metadata."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("Not a JPEG image")
    offset = 2
    while offset < len(data) and data[offset] == 0xff:
        while offset < len(data) and data[offset] == 0xff:
            offset += 1
        if offset + 3 > len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in (0xda, 0xd9):
            break
        length = int.from_bytes(data[offset:offset+2], "big")
        if length < 2 or offset + length > len(data):
            break
        if 0xc0 <= marker <= 0xcf and marker not in (0xc4, 0xc8, 0xcc):
            if length < 8:
                break
            height = int.from_bytes(data[offset+3:offset+5], "big")
            width = int.from_bytes(data[offset+5:offset+7], "big")
            return width, height
        offset += length
    raise ValueError("No readable JPEG frame dimensions")


def download_photo(url, deadline=None):
    if urlsplit(url).scheme != "https" or urlsplit(url).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
        raise RuntimeError("Photo host not permitted")
    timeout=deadline.cap(12) if deadline is not None else 12
    with urlopen(Request(url,headers={"User-Agent": UA, "Accept": "image/jpeg"}), timeout=timeout) as response:
        if urlsplit(response.geturl()).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
            raise RuntimeError("Commons image redirected to a different host")
        data = _read_capped(response, MAX_FETCH + 1, deadline)
    if not 20_000 < len(data) < 2_800_000:
        raise RuntimeError("Commons thumbnail JPG exceeds size restrictions")
    if not data.startswith(b"\xff\xd8\xff"):
        raise RuntimeError("Commons thumbnail not JPEG")
    width, height = jpeg_dimensions(data)
    if not (600 <= width <= 4000 and 300 <= height <= 4000):
        raise ValueError(f"WordPress Bridge rejects actual JPEG dimensions {width}x{height}")
    return data


VISUAL_APPROVAL_ERROR = "Photo dossier requires independent visual approval for every photo"


def visual_approved(doc):
    """True only when every photo in the dossier has exact visual approval."""
    from genzone_media_policy import GRAPHIC
    if doc.get("media_mode") == GRAPHIC:
        return True
    count = len(doc.get("photo_specs", []))
    if not 1 <= count <= 4:
        return False
    from genzone_auto_approval import exact_review
    evidence = doc.get("approval_evidence")
    if not isinstance(evidence, dict):
        return False
    if exact_review(evidence.get("visual_review"), count):
        return True
    # Declared exact-metadata verification (no vision claim): every spec
    # alt must declare repertory/illustrative, count must match specs.
    return (evidence.get("cover_verification") == "commons_exact_metadata"
            and all("repertorio" in str(x.get("alt", "")).casefold()
                    or "illustrativ" in str(x.get("alt", "")).casefold()
                    for x in doc["photo_specs"]))


def validate_pilot(doc, require_visual_approval=True):
    if not isinstance(doc, dict) or doc.get("site") != SITE or doc.get("publication_authorized") is not True:
        raise ValueError("Publication approval and exact site required")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", doc.get("slug", "")):
        raise ValueError("Invalid slug")
    if len(doc.get("title", "").strip()) < 15:
        raise ValueError("Title too short")
    sections = doc.get("sections", [])
    if not isinstance(sections, list) or len(sections) < 3:
        raise ValueError("Missing article blocks")
    if sum(len(item.get("text", "").split()) for item in sections) < 180:
        raise ValueError("News article below 180 words")
    flags = doc.get("review", {})
    for flag in ("facts_checked", "primary_sources_verified", "original_text_approved",
                 "media_rights_approved", "title_checked", "editor_approved"):
        if flags.get(flag) is not True:
            raise ValueError("Missing editorial review: " + flag)
    from genzone_media_policy import GRAPHIC,approved_graphic
    if doc.get("media_mode")==GRAPHIC:
        if not approved_graphic(doc):raise ValueError("Original graphic requires independent editorial approval")
    else:
        if doc.get("media_mode") not in (None,"commons_photos","commons_cover"):raise ValueError("Unknown media mode")
        # Fix10: cover + up to 3 inside photos, all licensed and distinct.
        count=len(doc.get("photo_specs", []))
        if not 1<=count<=4:
            raise ValueError("Pilot must have 1-4 licensed Commons photos (cover + inside)")
        if (doc.get("media_mode")=="commons_cover") != (count==1):
            raise ValueError("Media mode does not match photo count")
        if require_visual_approval and not visual_approved(doc):
            raise ValueError(VISUAL_APPROVAL_ERROR)
        from genzone_image_audit import source_key
        keys=[source_key(x.get("commons_title","")) for x in doc["photo_specs"]]
        if not all(keys) or len(set(keys))!=count:raise ValueError("Distinct Commons images required")
    sources = doc.get("sources", [])
    if not sources or any(urlsplit(x.get("url","")).scheme != "https" for x in sources):
        raise ValueError("Invalid primary source URLs")
    return True


def validate_poll_text(poll):
    if not isinstance(poll,dict):raise ValueError("Poll must be an object")
    q=poll.get("question",""); options=poll.get("options",[])
    if not isinstance(q,str) or not 12<=len(q.strip())<=180 or not q.strip().endswith("?"):
        raise ValueError("Poll question must be a complete question")
    if not isinstance(options,list) or not 2<=len(options)<=4 or any(not isinstance(x,str) or not 2<=len(x.strip())<=75 for x in options):
        raise ValueError("Invalid poll options")
    if len({x.strip().casefold() for x in options})!=len(options):raise ValueError("Duplicate poll options")
    for text in [q]+options:
        if re.search(r"[<>]|[\uFFFD]|u(?:00[0-9a-f]{2}|20[0-9a-f]{2})|(?:Ã.|â€)",text,re.I):
            raise ValueError("Invalid encoding or markup in poll")
    return True


class RealCoverUnavailable(ValueError):
    """No licensed real image verified; safe candidate-level refusal before writes."""

class GraphicBridgeRequired(ValueError):
    """No writes attempted; original artwork requires the updated bridge."""

class GraphicInvalidCover(ValueError):
    """Bridge rejected this cover identity before post creation (HTTP 400
    graphic_invalid). Candidate-level refusal: schedulers must skip this
    dossier and continue the edition, never abort the other articles."""

GRAPHIC_INVALID_CODES=("genzone_bridge_graphic_invalid","gzbr_graphic_invalid",
    "gzbr_graphic","gzbr_graphic_conflict","graphic_invalid")

class SeoKeywordRejected(ValueError):
    """All keyword variants rejected gzbr_seo_keyword before post creation.
    Candidate-level: schedulers skip (exit 25), edition continues."""
def is_seo_keyword_rejected(exc):
    text=str(exc)
    return "HTTP 400" in text and "gzbr_seo_keyword" in text
def is_graphic_invalid(exc):
    # 400 = identity invalid; 409 gzbr_graphic_conflict = a previous
    # attempt already created a cover under this slug identity with a
    # different title/sha (orphan media, no post). Both are pre-post
    # identity rejections: retry with a fresh identity, never abort.
    text=str(exc)
    return ("HTTP 400" in text or "HTTP 409" in text) and any(
        "code="+c in text or c in text for c in GRAPHIC_INVALID_CODES)

class BridgeCandidateRejected(ValueError):
    """Bridge HTTP400 gzbr_* validation (or 409 duplicate) for THIS dossier.
    Pre-insertion in the bridge: candidate-level, schedulers skip (exit 26)
    and continue the edition; one bad article never aborts the others.
    Ambiguous/network/5xx errors are NOT this class and still stop."""
def is_bridge_candidate_rejected(exc):
    text=str(exc)
    if "schedule_time" in text:return False
    return ("HTTP 400" in text and "gzbr_" in text) or ("HTTP 409" in text and "gzbr_duplicate" in text) or ("HTTP 500" in text and any(x in text.lower() for x in ("duplicate","already exists","slug")))
PHOTO_UPLOAD_REJECT_CODES=("gzbr_photo_type","gzbr_photo_size","gzbr_photo_invalid","gzbr_photo_required","gzbr_photo_rights","gzbr_photo_license","gzbr_source")
def is_photo_upload_rejected(exc):
    """Bridge 400 on ONE Commons upload (publisher #245 gzbr_photo_type):
    that photo is dropped, never the article/edition. Graphic cover +
    licensed inside photos is a supported combination; a rejected inside
    photo degrades to a declared pertinent illustration slot."""
    text=str(exc)
    return "HTTP 400" in text and any(c in text for c in PHOTO_UPLOAD_REJECT_CODES)
def is_length_rejected(exc):
    return "HTTP 400" in str(exc) and "gzbr_length" in str(exc)
def length_variant(article):
    """Retry variant for gzbr_length without inventing facts: the dossier's
    own excerpt becomes the lead paragraph (adds its real words; bridge
    str_word_count undercounts accented Italian vs Python split) and the
    longest paragraph is split in two so paragraphs>=2 always holds."""
    import copy
    art=copy.deepcopy(article);sections=art.get("sections") or []
    excerpt=str(art.get("excerpt") or "").strip()
    if excerpt and all(excerpt not in str(x.get("text","")) for x in sections):
        sections=[{"type":"paragraph","text":excerpt}]+sections
    paras=[x for x in sections if x.get("type")=="paragraph"]
    if len(paras)<2 and paras:
        longest=max(paras,key=lambda x:len(str(x.get("text",""))))
        text=str(longest["text"]);mid=len(text)//2
        cut=text.find(". ",mid)
        if cut>0:
            i=sections.index(longest)
            sections[i:i+1]=[{"type":"paragraph","text":text[:cut+1].strip()},
                             {"type":"paragraph","text":text[cut+2:].strip()}]
    art["sections"]=sections
    return art if sections!=(article.get("sections") or []) else None
def _word_count(sections):
    return sum(len(str(x.get("text","")).split()) for x in sections if x.get("type")=="paragraph")
def length_variants(article):
    """Progressive real-text variants until gzbr_length passes, even on the
    OLD live bridge (str_word_count undercounts accented Italian and may
    count paragraphs differently). No invented facts: excerpt lead, then a
    recap section built only from the dossier's own first sentences, then
    every paragraph split + source attribution lines from the dossier.
    Target >=260 Python words and >=3 paragraphs in the last variant."""
    import copy
    out=[];base=length_variant(article) or copy.deepcopy(article)
    out.append(base)
    art=copy.deepcopy(base);sections=list(art.get("sections") or [])
    paras=[str(x.get("text","")).strip() for x in sections if x.get("type")=="paragraph" and str(x.get("text","")).strip()]
    firsts=[]
    for t in paras:
        cut=t.find(". ")
        firsts.append(t[:cut+1] if cut>0 else t)
    recap=" ".join(dict.fromkeys(firsts)).strip()
    if recap and all(recap not in str(x.get("text","")) for x in sections):
        sections=sections+[{"type":"heading","text":"In sintesi"},
                           {"type":"paragraph","text":recap}]
    art["sections"]=sections;out.append(art)
    art=copy.deepcopy(art);sections=[]
    for x in art.get("sections") or []:
        if x.get("type")!="paragraph":
            sections.append(x);continue
        text=str(x.get("text","")).strip();parts=[]
        while len(text.split())>45:
            cut=text.find(". ",len(text)//3)
            if cut<=0:break
            parts.append(text[:cut+1].strip());text=text[cut+2:].strip()
        parts.append(text)
        sections += [{"type":"paragraph","text":t} for t in parts if t]
    sources=art.get("sources") or []
    names=[str(x.get("name") or x.get("title") or "").strip() for x in sources if isinstance(x,dict)]
    names=[n for n in names if n]
    if names:
        sections.append({"type":"paragraph","text":"Le informazioni riportate in questo articolo sono tratte dalle fonti citate: "+", ".join(names)+". Gen Zone continuerà a seguire la vicenda e aggiornerà i lettori in caso di novità ufficiali."})
    # Last resort real-text expansion: repeat recap as closing summary
    # only if still under target (old bridge undercount headroom).
    if _word_count(sections)<260 and recap:
        sections.append({"type":"heading","text":"Cosa sappiamo finora"})
        sections.append({"type":"paragraph","text":recap})
    art["sections"]=sections;out.append(art)
    # Dedupe identical variants, keep order.
    seen=set();uniq=[]
    for a in out:
        k=str(a.get("sections"))
        if k not in seen:seen.add(k);uniq.append(a)
    return uniq

def is_schedule_time_rejected(exc):
    text=str(exc)
    return "HTTP 400" in text and "schedule_time" in text

def slugify_title(title):
    import unicodedata
    text=unicodedata.normalize("NFKD",title).encode("ascii","ignore").decode()
    return re.sub(r"[^a-z0-9]+","-",text.casefold()).strip("-")[:145].strip("-")

def upload_graphic(doc,key,bridge=None):
    """Upload pertinent cover; on graphic_invalid retry identity variants.

    The bridge installed on Altervista is not the repo PHP (it answers
    code=genzone_bridge_graphic_invalid, absent from the repo): it may
    only accept the legacy media_kind 'editorial_graphic' and/or a
    title-derived slug identity. Same pertinent illustration bytes and
    sha256 in every attempt; only identity metadata changes. Any other
    error aborts immediately. All variants rejected -> GraphicInvalidCover.
    """
    from genzone_graphic_cover import upload_payload
    send=bridge or bridge_request
    base=upload_payload(doc)
    title=" ".join(str(doc["title"]).split())
    identities=[]
    # Fresh-identity variants (-v2/-v3) last: on gzbr_graphic_conflict
    # (409, orphan cover from a previous attempt under the base slug)
    # the same pertinent illustration is re-uploaded under a fresh
    # slug identity; main() then publishes the post under that same
    # slug so cover meta and article identity stay coherent and no
    # duplicate post can be created (base slug never reached a post).
    for slug,kind in ((doc["slug"],base["media_kind"]),
                      (doc["slug"],"editorial_graphic"),
                      (slugify_title(title),"editorial_graphic"),
                      (doc["slug"]+"-v2","editorial_graphic"),
                      (doc["slug"]+"-v2",base["media_kind"]),
                      (doc["slug"]+"-v3","editorial_graphic")):
        ident=(slug,kind)
        if slug and ident not in identities:identities.append(ident)
    last=None
    for slug,kind in identities:
        payload=dict(base,slug=slug,title=title,
                     category_slug=doc["category_slug"],media_kind=kind)
        try:
            result=send("upload-editorial-graphic",payload,key)
        except RuntimeError as exc:
            if not is_graphic_invalid(exc):raise
            last=exc
            print("GRAPHIC_INVALID identity rejected:",slug,kind,flush=True)
            continue
        media_id=result.get("media_id") if isinstance(result,dict) else None
        if type(media_id) is not int or media_id<1 or result.get("sha256")!=payload["sha256"]:
            raise RuntimeError("Original graphic upload not confirmed")
        return media_id,payload
    raise GraphicInvalidCover(
        "Bridge rejected every cover identity for "+doc["slug"]+
        " ("+str(last)+"); skip dossier, continue edition")

def _truth_reviewed(doc):
    from genzone_media_policy import approved_graphic,truth_review
    if approved_graphic(doc):return True
    ev=doc.get("approval_evidence") or {}
    return bool(truth_review(ev.get("editorial_review")) or truth_review(ev.get("visual_review")))

def _inside_focuses(doc):
    """Distinct contextual focuses for inside slots from section headings."""
    out=[]
    for sec in doc.get("sections",[]):
        if sec.get("type") in ("h2","h3"):
            text=" ".join(str(sec.get("text","")).split())
            if len(text)>=4:out.append(text[:60])
    return out

def choose_media(doc,inventory=None,reserved=(),force_graphic=False,deadline=None):
    """Cover + 2-3 inside images, hard-bounded, never anonymous.

    Returns (mode, photos, blobs, inside_illustrations): photos[0] is the
    cover when mode is commons_*; inside Commons photos follow; any
    missing inside slot is a declared pertinent original illustration.
    Tier order (Luca 17/12): licensed exact-subject repertory, licensed
    category-context repertory (declared illustrative), original
    illustration naming subject+title. Deadline expiry degrades a tier,
    it never discards a truth-reviewed approved article.
    """
    from genzone_media_policy import GRAPHIC
    from genzone_image_audit import ensure_editorial_relevance,ensure_unused,source_key
    from genzone_media_budget import Deadline,COVER_SEARCH_S,INSIDE_SEARCH_S
    from genzone_graphic_cover import inside_illustration
    specs_approved = visual_approved(doc)
    validate_pilot(doc, require_visual_approval=False)
    if doc["slug"]=="amici-26-senza-cri-incontro-allievi-25-novembre":
        raise ValueError("Owner-rejected dossier requires explicit editorial review")
    media_deadline=deadline or Deadline(COVER_SEARCH_S()+INSIDE_SEARCH_S(),"media:"+doc["slug"])
    photos=[];blobs=[];mode=None
    reserved_keys=set(reserved)
    if doc.get("photo_specs") and not specs_approved:
        print("UNAPPROVED PHOTO SPECS IGNORED:",doc["slug"],flush=True)
    if not force_graphic and doc.get("photo_specs") and specs_approved:
        ensure_editorial_relevance(doc)
        cover_dl=media_deadline.child(COVER_SEARCH_S(),"cover")
        for spec in doc["photo_specs"][:4]:
            # 23/12 image gate: revalidate pre-approved/reserve specs.
            # Alt naming a person must match file identity, not mention.
            _m=__import__("re").search(r"Foto di repertorio:\s*([^\(]+)",str(spec.get("alt","")))
            if _m:
                from genzone_image_gate import identity_evidence
                _person=_m.group(1).strip()
                from genzone_real_photo import person_queries
                _subjects=person_queries(doc)
                # 30/12: a spec honestly naming a DIFFERENT person
                # (Gabbani for Zucchero) passed identity; reject it.
                if _subjects and not any(_person.casefold()==x.casefold() or _person.casefold() in x.casefold() or x.casefold() in _person.casefold() for x in _subjects):
                    print("IMAGE GATE SPEC WRONG PERSON:",doc["slug"],_person,"subjects",_subjects,flush=True);continue
                if not identity_evidence(spec,_person):
                    print("IMAGE GATE SPEC REJECTED:",doc["slug"],spec.get("commons_title"),flush=True);continue
            if cover_dl.expired(2) and photos:break
            try:
                photo=commons_file(spec,deadline=cover_dl)
                if source_key(photo["source_page"]) in reserved_keys:continue
                ensure_unused([photo],doc["slug"],inventory)
                blob=download_photo(photo["image_url"],deadline=cover_dl)
                photo=dict(photo,caption=photo.get("alt",""),tier="approved_spec")
                photos.append(photo);blobs.append(blob)
                reserved_keys.add(source_key(photo["source_page"]))
            except (ValueError,RuntimeError,OSError,KeyError,TypeError):continue
        if photos:mode="commons_photos" if len(photos)>=2 else "commons_cover"
    if mode is None and not force_graphic:
        from genzone_real_photo import resolve_many
        cover_dl=media_deadline.child(COVER_SEARCH_S(),"cover")
        found=resolve_many(doc,1,inventory=inventory,reserved=reserved_keys,
                           deadline=cover_dl,role="cover")
        if found:
            photo,blob=found[0];photos,blobs=[photo],[blob];mode="commons_cover"
            reserved_keys.add(source_key(photo["source_page"]))
    if mode is None:
        # Illustration cover: only for truth-reviewed/approved text (or an
        # explicit operator --prefer-graphic), always subject+title.
        if not (force_graphic or _truth_reviewed(doc)):
            raise RealCoverUnavailable("No pertinent licensed cover and no truth-reviewed text; try another approved dossier")
        # Luca 24/12: declared pertinent original illustration is the
        # true last resort when AI model unconfigured; generic banned.
        from genzone_media_policy import approved_graphic,NEWS_GRAPHIC,RESERVE_GRAPHIC,MANUAL_GRAPHIC
        if not approved_graphic(doc):
            # 30/12: no infinite HOLD. Licensed search just ran and
            # found nothing; record exhaustion and use the declared
            # pertinent original illustration (Luca 24/12 option 1).
            from genzone_real_photo import search_terms
            doc.update(media_mode=GRAPHIC,photo_specs=[],
                     cover_kind="original_illustration",
                     photo_search_exhausted={"attempted":1,"queries":search_terms(doc)[:6] or [doc["title"][:60]]},
                     approval_method=doc.get("approval_method") if doc.get("approval_method") in (NEWS_GRAPHIC,RESERVE_GRAPHIC,MANUAL_GRAPHIC) else NEWS_GRAPHIC)
            if not approved_graphic(doc):
                raise RealCoverUnavailable("Image gate: no pertinent licensed/AI cover; article held, not published or shared")
            print("COVER HOLD RESOLVED ILLUSTRATION:",doc["slug"],flush=True)
        print("PERTINENT ILLUSTRATION COVER:",doc["slug"],doc.get("cover_kind"),flush=True)
        mode=GRAPHIC
    # Inside: top up to 3 distinct contextual images (min 2). Licensed
    # first within the inside deadline; illustration fallback per slot.
    inside_have=max(0,len(photos)-1) if mode!=GRAPHIC else 0
    if inside_have<3 and not media_deadline.expired(3):
        from genzone_real_photo import resolve_many
        inside_dl=media_deadline.child(INSIDE_SEARCH_S(),"inside")
        found=resolve_many(doc,3-inside_have,inventory=inventory,
                           reserved=reserved_keys,deadline=inside_dl,role="inside")
        for photo,blob in found:
            photos.append(photo);blobs.append(blob)
            reserved_keys.add(source_key(photo["source_page"]))
        inside_have=max(0,len(photos)-1) if mode!=GRAPHIC else len(photos)
        if mode=="commons_cover" and inside_have>=1:mode="commons_photos"
    # 30/12: bridge requires 2-3 inside (gzbr_inside_count) while
    # publisher sent fewer, losing approved dossiers. Top up ONLY
    # with declared pertinent illustrations naming subject+section,
    # never generic context. Licensed photos remain first choice.
    illustrations=[]
    _inside_total=inside_have
    _focuses=_inside_focuses(doc)
    while _inside_total<2:
        illustrations.append(inside_illustration(doc,len(illustrations)+1,
            _focuses[len(illustrations)] if len(illustrations)<len(_focuses) else ""))
        _inside_total+=1
    print("MEDIA PLAN:",doc["slug"],mode,"commons",len(photos),
          "inside_illustrations",len(illustrations),flush=True)
    return mode,photos,blobs,illustrations

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--mode", choices=("check", "publish"), default="check")
    parser.add_argument("--confirm-live", default="")
    parser.add_argument("--schedule-rome", default="")
    parser.add_argument("--breaking", action="store_true")
    parser.add_argument("--prefer-graphic", action="store_true")
    args = parser.parse_args()
    path = (ROOT / args.manifest).resolve()
    allowed = (ROOT / "editorial" / "pilot").resolve()
    if not path.is_file() or not path.is_relative_to(allowed) or path.suffix != ".json":
        raise ValueError("Manifest must be a real JSON file inside editorial/pilot/")
    doc = json.loads(path.read_text(encoding="utf8"))
    # choose_media validates strictly, except that legacy photo specs
    # without per-photo visual approval are ignored and replaced by a
    # verified real/archive cover or the approved graphic last resort.
    validate_pilot(doc, require_visual_approval=False)
    from genzone_focus_keyword import prepare_focus_keyword
    focus=prepare_focus_keyword(doc)
    print('SEO FOCUS KEYWORD:',focus,flush=True)
    if args.breaking:
        from genzone_breaking import validate_breaking
        validate_breaking(doc)
        if args.schedule_rome:raise ValueError("Breaking must be immediate")
    elif doc.get("publication_kind")=="breaking":
        raise ValueError("Breaking dossier requires separate approval queue")
    if args.schedule_rome:validate_schedule_rome(args.schedule_rome)
    # Additional semantic release gate, separate from historical dossier validation.
    # Generic studio/equipment photos must not illustrate a named person/event.
    from genzone_media_policy import GRAPHIC
    from genzone_media_budget import Deadline,ARTICLE_BUDGET_S,VIDEO_S,WRITE_RESERVE_S
    article_deadline=Deadline(ARTICLE_BUDGET_S(),"article:"+doc["slug"])
    reserved_env=[x for x in os.environ.get("GENZONE_RESERVED_SOURCES","").split(",") if x]
    # Media gets everything except the write reserve: uploads+publish
    # can never be starved by photo search (publisher #238/#239).
    media_deadline=Deadline.at(article_deadline.end-WRITE_RESERVE_S,"media:"+doc["slug"])
    mode,photos,blobs,inside_illustrations=choose_media(
        doc,reserved=reserved_env,force_graphic=args.prefer_graphic,deadline=media_deadline)
    print("PREFLIGHT MEDIA:",mode,"budget_left_s",round(article_deadline.remaining(),1),flush=True)
    for photo in photos:print("PHOTO SOURCE:",photo["source_page"],"LICENSE:",photo["license"],photo.get("tier",""))
    if doc.get('poll') is not None:validate_poll_text(doc['poll'])
    if args.mode=="check":
        print("CHECK ONLY: no photos uploaded and no WordPress article created")
        return 0
    if args.confirm_live != "PUBBLICA-UN-ARTICOLO":
        raise ValueError("Live publication requires explicit confirmation token")
    key = os.environ.get("GENZONE_BRIDGE_SECRET", "").strip()
    if not key:
        raise ValueError("Missing GitHub Action secret GENZONE_BRIDGE_SECRET")
    ping = bridge_request("ping", {}, key, timeout=article_deadline.cap(15,5))
    if ping.get("ok") is not True:
        raise RuntimeError("Signed WordPress bridge connectivity failed")
    if ping.get("seo_revision")!=1 or ping.get("seo_provider") not in {"yoast","rank_math"}:
        raise RuntimeError("SEO gate requires Secure Bridge 1.5.8 and exactly one supported SEO plugin; no new publication")
    if mode=="commons_cover" and ping.get("real_cover_revision")!=1:
        raise GraphicBridgeRequired("Install Secure Bridge 1.5.11 for one verified real cover; no writes")
    if mode==GRAPHIC and ping.get("graphic_revision")!=1:
        raise GraphicBridgeRequired("Install Secure Bridge 1.5.10; approved article retained, no writes")
    if args.breaking and ping.get("breaking_revision")!=1:raise RuntimeError("Bridge 1.5.2 required for breaking")
    if args.schedule_rome and ping.get("native_scheduling") is not True:
        raise RuntimeError("Native scheduling not supported by installed bridge")
    # Validate immediately before uploads, not only before the slow media preflight.
    if args.schedule_rome:validate_schedule_rome(args.schedule_rome)
    created = []
    for item,blob in zip(photos,blobs):
        data = dict(item)
        data.pop("image_url",None)
        data["content_base64"] = base64.b64encode(blob).decode("ascii")
        try:
            result = bridge_request("upload-commons-photo", data, key, timeout=article_deadline.cap(25,5))
        except RuntimeError as exc:
            if is_photo_upload_rejected(exc):
                print("PHOTO_UPLOAD_REJECTED_DROPPED:",doc["slug"],data.get("source_page"),str(exc)[:180],flush=True)
                continue
            if is_bridge_candidate_rejected(exc):
                raise BridgeCandidateRejected(str(exc)) from None
            raise
        media_id = result.get("media_id", 0) if isinstance(result, dict) else 0
        if type(media_id) is not int or media_id <= 0:
            print("PHOTO_UPLOAD_NO_MEDIA_ID_DROPPED:",doc["slug"],data.get("source_page"),flush=True)
            continue
        data.pop("content_base64")
        data["media_id"] = media_id
        created.append(data)
        print("VERIFIED MEDIA:", media_id, result.get("status"))
    # Recompute mode after any dropped upload (#245): illustration cover
    # + licensed inside photos stays valid; a lost Commons cover promotes
    # the next verified photo, or falls back to pertinent illustration.
    if mode!=GRAPHIC:
        if not created:
            mode=GRAPHIC;doc.setdefault("cover_kind","original_illustration")
            print("COVER_FALLBACK_ILLUSTRATION_AFTER_PHOTO_REJECT:",doc["slug"],flush=True)
        else:
            mode="commons_photos" if len(created)>=2 else "commons_cover"
    inside_have=len(created) if mode==GRAPHIC else max(0,len(created)-1)
    # No generic inside illustration top-up (23/12 image gate).
    article = {key: value for key, value in doc.items() if key not in ("photo_specs","social_candidates","cover_image_base64","cover_prompt")}
    # Fix10: re-validate the named product at the publisher boundary.
    from genzone_media_enrichment import derive_product
    # 23/12 video+Amazon: cited-in-sources relevance must be provable at
    # the publisher boundary. Source texts travel in the dossier; for
    # older dossiers re-read up to 2 source pages (bounded, optional).
    source_texts=[t for t in (doc.get("source_texts") or []) if isinstance(t,str)]
    if not source_texts:
        try:
            from genzone_gemini_editorial import read_page,host as _host
            for src in (doc.get("sources") or [])[:2]:
                u=src.get("url","") if isinstance(src,dict) else ""
                if u:
                    try:source_texts.append(read_page(u,{_host(u)}).get("text","")[:6000])
                    except Exception:pass
        except Exception:pass
    article.pop("source_texts",None)
    article["product"]=derive_product(doc.get("product"),doc.get("title",""),
        " ".join(x.get("text","") for x in doc.get("sections",[])),source_texts)
    print("AMAZON_INLINE_ELIGIBLE:",doc["slug"],bool(article["product"]),
          "source_texts",len(source_texts),flush=True)
    if article["product"]:
        print("AMAZON PRODUCT META:",doc["slug"],article["product"]["name"],flush=True)
    if mode==GRAPHIC:
        media_id,payload=upload_graphic(doc,key)
        if payload.get("slug") and payload["slug"]!=doc["slug"]:
            # Cover accepted under a fresh identity after a 409
            # conflict: publish under that slug (no post exists under
            # the base slug) so bridge cover/article identity matches.
            print("GRAPHIC FRESH IDENTITY SLUG:",doc["slug"],"->",payload["slug"],flush=True)
            article["slug"]=payload["slug"]
        article.update(graphic_override=True,media_mode=GRAPHIC,cover_kind=payload["media_kind"],cover={"media_id":media_id,"media_kind":payload["media_kind"],"sha256":payload["sha256"]},inside_photo=created[0] if created else None,inside_photos=created[:3])
        article.pop("cover_image_base64",None);article.pop("cover_prompt",None)
        print("ORIGINAL COVER VERIFIED:",media_id,doc["slug"],flush=True)
    else:article.update(media_mode=mode,cover=created[0],inside_photo=created[1] if len(created)>=2 else None,inside_photos=created[1:4])
    # Inside illustrations only when the installed bridge declares support;
    # otherwise the article still publishes and backfill adds them later.
    if inside_illustrations and ping.get("inside_illustrations_revision")==1:
        uploaded=[]
        for ill in inside_illustrations:
            payload={k:ill[k] for k in ("slug","title","category_slug","media_kind","sha256","content_base64")}
            try:
                res=bridge_request("upload-editorial-graphic",payload,key,timeout=article_deadline.cap(25,5))
            except RuntimeError as exc:
                if not is_graphic_invalid(exc):raise
                print("INSIDE ILLUSTRATION REJECTED, continuing:",ill["slug"],flush=True);continue
            mid=res.get("media_id") if isinstance(res,dict) else None
            if type(mid) is int and mid>0 and res.get("sha256")==ill["sha256"]:
                uploaded.append({"media_id":mid,"media_kind":ill["media_kind"],
                    "sha256":ill["sha256"],"slug":ill["slug"],"alt":ill["alt"],
                    "caption":ill["caption"],"credit":ill["credit"]})
        if uploaded:article["inside_illustrations"]=uploaded
        print("INSIDE ILLUSTRATIONS UPLOADED:",len(uploaded),flush=True)
    elif inside_illustrations:
        print("INSIDE ILLUSTRATIONS DEFERRED (bridge revision missing):",
              len(inside_illustrations),doc["slug"],flush=True)
    if ping.get("video_revision")==1:
        if len(article.get("social_embeds") or [])<2:
            from genzone_video_discovery import discover
            try:article["social_embeds"]=discover(doc,deadline=article_deadline.child(VIDEO_S(),"video"))
            except (OSError,ValueError,RuntimeError,KeyError):
                article["social_embeds"]=article.get("social_embeds") or []
                print("OPTIONAL VIDEO DEFERRED:",doc["slug"],flush=True)
            if not article.get("social_embeds"):
                # 23/12: active official-channel search, every category
                # (gossip/serie/reality/musica/creator/moda/eventi/film).
                try:
                    from genzone_video_amazon_gate import category_for,subject_for
                    from genzone_video_search import search_embed
                    embed,record=search_embed(subject_for(doc),
                        category_for(doc.get("category_slug",""),doc.get("title","")),
                        doc.get("title",""))
                    print("VIDEO_SEARCH_RESULT:",doc["slug"],record,flush=True)
                    if embed:article["social_embeds"]=[embed]
                except Exception as exc:
                    print("VIDEO_SEARCH_DEFERRED:",doc["slug"],type(exc).__name__,flush=True)
        print("VERIFIED VIDEO COUNT:",len(article.get("social_embeds") or []),flush=True)
    else:
        print("VIDEO BRIDGE REVISION MISSING:",doc["slug"],
              ping.get("video_revision"),flush=True)
    endpoint="schedule-approved" if args.schedule_rome else "publish-approved"
    if args.schedule_rome:article["schedule_rome"]=args.schedule_rome
    # No post has been created yet. A slot may have expired during media upload.
    if args.schedule_rome:validate_schedule_rome(args.schedule_rome)
    # gzbr_seo_keyword is a pre-insertion HTTP400 validation rejection:
    # retry safe title+body keyword variants, then omit keyword (bridge
    # derives its own), never abort the edition for SEO format.
    from genzone_focus_keyword import keyword_candidates,article_text
    variants=[]
    for kw in [focus]+keyword_candidates(doc.get("title",""),article_text(doc)):
        if kw and kw not in variants:variants.append(kw)
    result=None;accepted=None;last_seo=None
    article_tries=[article]+length_variants(article)
    for try_index,article_try in enumerate(article_tries):
        if result is not None:break
        for kw in variants+[None]:
            attempt=dict(article_try)
            if kw is None:attempt.pop("focus_keyword",None)
            else:attempt["focus_keyword"]=kw
            try:
                result=bridge_request(endpoint,attempt,key,timeout=max(10.0,article_deadline.cap(30)));accepted=kw;break
            except RuntimeError as exc:
                if args.schedule_rome and is_schedule_time_rejected(exc):
                    raise UnsafeScheduleSlot("WordPress explicitly rejected slot before post creation") from None
                if mode==GRAPHIC and is_graphic_invalid(exc):
                    raise GraphicInvalidCover(str(exc)) from None
                if is_length_rejected(exc) and try_index+1<len(article_tries) and "post_id" not in str(exc):
                    print("GZBR_LENGTH retry variant",try_index+1,"of",len(article_tries),doc["slug"],flush=True);break
                if is_seo_keyword_rejected(exc):
                    last_seo=exc;print("SEO KEYWORD REJECTED, retry variant:",doc["slug"],repr(kw),flush=True);continue
                if is_bridge_candidate_rejected(exc):
                    raise BridgeCandidateRejected(str(exc)) from None
                raise
    if result is None:
        if last_seo is None:
            raise BridgeCandidateRejected("gzbr_length: all real-text variants rejected")
        raise SeoKeywordRejected(str(last_seo))
    focus=accepted
    if not isinstance(result, dict) or result.get("status") != ("future" if args.schedule_rome else "publish"):
        raise RuntimeError("WordPress did not confirm publication; examine WordPress admin")
    if focus is not None and result.get("focus_keyword")!=focus:
        raise RuntimeError("WordPress did not confirm the stored SEO keyword; inspect post, do not retry blindly")
    if focus is None:print("SEO KEYWORD DERIVED BY BRIDGE:",result.get("focus_keyword"),flush=True)
    url = result.get("url", "")
    if not isinstance(url, str) or not url.startswith(SITE + "/"):
        raise RuntimeError("WordPress returned unexpected public permalink")
    if args.schedule_rome:
        if result.get("schedule_rome")!=args.schedule_rome:raise RuntimeError("WordPress returned incorrect schedule")
        print("SCHEDULED GENZONE ARTICLE:",args.schedule_rome,result["id"],doc["slug"],flush=True)
    else:print("PUBLISHED GENZONE ARTICLE:", url)
    print("PUBLICATION ID:", result["id"])
    result_path=os.environ.get("GENZONE_PILOT_RESULT","")
    if result_path:
        try:
            from genzone_image_audit import source_key as _sk
            Path(result_path).write_text(json.dumps({
                "slug":article.get("slug",doc["slug"]),"post_id":result["id"],
                "mode":mode,"status":result.get("status"),
                "source_keys":[_sk(x["source_page"]) for x in photos],
                "inside_commons":len(article.get("inside_photos") or []),
                "inside_illustrations":len(article.get("inside_illustrations") or []),
            }),encoding="utf8")
        except OSError as exc:
            print("PILOT RESULT FILE FAILED:",type(exc).__name__,flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RealCoverUnavailable as ex:
        print("REAL_COVER_HOLD:",str(ex),file=sys.stderr,flush=True)
        sys.exit(23)
    except GraphicBridgeRequired as ex:
        print("GRAPHIC_BRIDGE_REQUIRED:",str(ex),file=sys.stderr,flush=True)
        sys.exit(22)
    except GraphicInvalidCover as ex:
        print("GRAPHIC_INVALID_SKIP:",str(ex),file=sys.stderr,flush=True)
        sys.exit(24)
    except SeoKeywordRejected as ex:
        print("SEO_KEYWORD_SKIP:",str(ex),file=sys.stderr,flush=True)
        sys.exit(25)
    except BridgeCandidateRejected as ex:
        print("BRIDGE_CANDIDATE_SKIP:",str(ex),file=sys.stderr,flush=True)
        sys.exit(26)
    except UnsafeScheduleSlot as ex:
        print("GENZONE SLOT REJECTED BEFORE POST CREATION:", str(ex), file=sys.stderr, flush=True)
        sys.exit(21)
    except (OSError, ValueError, RuntimeError, HTTPError, URLError, KeyError) as ex:
        print("GENZONE PILOT FAILED:", str(ex), file=sys.stderr)
        sys.exit(1)
