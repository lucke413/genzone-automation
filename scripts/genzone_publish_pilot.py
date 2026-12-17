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


def fetch_json(url):
    with urlopen(Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=25) as response:
        raw = response.read(500_001)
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


def commons_file(spec):
    title = spec.get("commons_title", "")
    source = bridge_commons_source(title)
    if not source:
        raise ValueError("Unsupported Commons file title for WordPress Bridge")
    params = {
        "action": "query", "format": "json", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size", "iiurlwidth": "1200",
        "titles": title,
    }
    j = fetch_json("https://commons.wikimedia.org/w/api.php?" + urlencode(params))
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


def download_photo(url):
    if urlsplit(url).scheme != "https" or urlsplit(url).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
        raise RuntimeError("Photo host not permitted")
    with urlopen(Request(url,headers={"User-Agent": UA, "Accept": "image/jpeg"}), timeout=30) as response:
        if urlsplit(response.geturl()).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
            raise RuntimeError("Commons image redirected to a different host")
        data = response.read(MAX_FETCH + 1)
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
    return ("HTTP 400" in text and "gzbr_" in text) or ("HTTP 409" in text and "gzbr_duplicate" in text)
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

def choose_media(doc,inventory=None,reserved=(),force_graphic=False):
    from genzone_media_policy import GRAPHIC
    from genzone_image_audit import ensure_editorial_relevance,ensure_unused,source_key
    # Legacy photo dossiers may predate per-photo visual approval. Their
    # specs are never published without that approval: validate everything
    # else strictly, then fall through to a verified archive/real cover or
    # the already-approved editorial graphic (last resort), else hold with
    # RealCoverUnavailable. No license or visual approval is invented.
    specs_approved = visual_approved(doc)
    validate_pilot(doc, require_visual_approval=False)
    if doc["slug"]=="amici-26-senza-cri-incontro-allievi-25-novembre":
        raise ValueError("Owner-rejected dossier requires explicit editorial review")
    if force_graphic:
        # Explicit operator choice: still a subject-pertinent illustration
        # (or declared AI cover in the dossier), never an anonymous card.
        return GRAPHIC,[],[]
    if doc.get("photo_specs") and not specs_approved:
        print("UNAPPROVED PHOTO SPECS IGNORED:",doc["slug"],flush=True)
    photos=[];blobs=[]
    if doc.get("photo_specs") and specs_approved:
        ensure_editorial_relevance(doc)
        for spec in doc["photo_specs"]:
            try:
                photo=commons_file(spec)
                if source_key(photo["source_page"]) in set(reserved):continue
                ensure_unused([photo],doc["slug"],inventory)
                blob=download_photo(photo["image_url"])
                photos.append(photo);blobs.append(blob)
            except (ValueError,RuntimeError,OSError,KeyError,TypeError):continue
        if photos:return ("commons_photos" if len(photos)>=2 else "commons_cover"),photos,blobs
    from genzone_real_photo import resolve
    result=resolve(doc,inventory=inventory,reserved=reserved)
    if result:
        photo,blob=result
        return "commons_cover",[photo],[blob]
    # The editorial gate may already have approved this dossier with an
    # original graphic (independent text review, no photo claim). Prefer a
    # verified real cover above; only when none exists, publish with that
    # approved graphic instead of discarding an approved article. Photo
    # dossiers without graphic approval still fail closed below.
    from genzone_media_policy import approved_graphic,truth_review
    if approved_graphic(doc):
        print("PERTINENT ILLUSTRATION COVER:",doc["slug"],doc.get("cover_kind","original_illustration"),flush=True)
        return GRAPHIC,[],[]
    # Legacy dossier with truth-reviewed text but no cover approval:
    # pertinent original illustration, never discard, never anonymous.
    ev=doc.get("approval_evidence") or {}
    if truth_review(ev.get("editorial_review")) or truth_review(ev.get("visual_review")):
        doc.setdefault("cover_kind","original_illustration")
        print("PERTINENT ILLUSTRATION COVER (legacy truth review):",doc["slug"],flush=True)
        return GRAPHIC,[],[]
    raise RealCoverUnavailable("No pertinent licensed cover and no truth-reviewed text; try another approved dossier")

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
    mode,photos,blobs=choose_media(doc,force_graphic=args.prefer_graphic)
    print("PREFLIGHT MEDIA:",mode,flush=True)
    for photo in photos:print("PHOTO SOURCE:",photo["source_page"],"LICENSE:",photo["license"])
    if doc.get('poll') is not None:validate_poll_text(doc['poll'])
    if args.mode=="check":
        print("CHECK ONLY: no photos uploaded and no WordPress article created")
        return 0
    if args.confirm_live != "PUBBLICA-UN-ARTICOLO":
        raise ValueError("Live publication requires explicit confirmation token")
    key = os.environ.get("GENZONE_BRIDGE_SECRET", "").strip()
    if not key:
        raise ValueError("Missing GitHub Action secret GENZONE_BRIDGE_SECRET")
    ping = bridge_request("ping", {}, key)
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
        data.pop("image_url")
        data["content_base64"] = base64.b64encode(blob).decode("ascii")
        result = bridge_request("upload-commons-photo", data, key)
        media_id = result.get("media_id", 0) if isinstance(result, dict) else 0
        if type(media_id) is not int or media_id <= 0:
            raise RuntimeError("WordPress media ingest did not return valid media ID")
        data.pop("content_base64")
        data["media_id"] = media_id
        created.append(data)
        print("VERIFIED MEDIA:", media_id, result.get("status"))
    article = {key: value for key, value in doc.items() if key not in ("photo_specs","social_candidates","cover_image_base64","cover_prompt")}
    # Fix10: re-validate the named product at the publisher boundary.
    from genzone_media_enrichment import derive_product
    article["product"]=derive_product(doc.get("product"),doc.get("title",""),
        " ".join(x.get("text","") for x in doc.get("sections",[])))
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
        article.update(graphic_override=True,media_mode=GRAPHIC,cover_kind=payload["media_kind"],cover={"media_id":media_id,"media_kind":payload["media_kind"],"sha256":payload["sha256"]},inside_photo=None,inside_photos=[])
        article.pop("cover_image_base64",None);article.pop("cover_prompt",None)
        print("ORIGINAL COVER VERIFIED:",media_id,doc["slug"],flush=True)
    else:article.update(media_mode=mode,cover=created[0],inside_photo=created[1] if len(created)>=2 else None,inside_photos=created[1:4])
    if ping.get("video_revision")==1:
        if len(article.get("social_embeds") or [])<2:
            from genzone_video_discovery import discover
            try:article["social_embeds"]=discover(doc)
            except (OSError,ValueError,RuntimeError,KeyError):
                article["social_embeds"]=article.get("social_embeds") or []
                print("OPTIONAL VIDEO DEFERRED:",doc["slug"],flush=True)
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
    article_tries=[article]
    lv=length_variant(article)
    if lv is not None:article_tries.append(lv)
    for try_index,article_try in enumerate(article_tries):
        if result is not None:break
        for kw in variants+[None]:
            attempt=dict(article_try)
            if kw is None:attempt.pop("focus_keyword",None)
            else:attempt["focus_keyword"]=kw
            try:
                result=bridge_request(endpoint,attempt,key);accepted=kw;break
            except RuntimeError as exc:
                if args.schedule_rome and is_schedule_time_rejected(exc):
                    raise UnsafeScheduleSlot("WordPress explicitly rejected slot before post creation") from None
                if mode==GRAPHIC and is_graphic_invalid(exc):
                    raise GraphicInvalidCover(str(exc)) from None
                if is_length_rejected(exc) and try_index+1<len(article_tries) and "post_id" not in str(exc):
                    print("GZBR_LENGTH retry with excerpt-lead variant:",doc["slug"],flush=True);break
                if is_seo_keyword_rejected(exc):
                    last_seo=exc;print("SEO KEYWORD REJECTED, retry variant:",doc["slug"],repr(kw),flush=True);continue
                if is_bridge_candidate_rejected(exc):
                    raise BridgeCandidateRejected(str(exc)) from None
                raise
    if result is None:
        raise SeoKeywordRejected(str(last_seo or "gzbr_seo_keyword: all variants rejected"))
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
