"""Approval policy, fix13 (Luca 16/12/2026): drastic control reduction.

Only the truth/rights minimum may discard an article:
- every fact supported by the retrieved source(s), accurate title,
  non-sensitive, not misleading;
- cover is a licensed pertinent photo, or (last resort) a declared
  AI/original illustration pertinent to the subject. Anonymous
  fallback graphics are banned.
Editorial value, originality style, current-angle flags, issue lists
and format preferences never discard an otherwise truthful article.
"""
GRAPHIC="editorial_graphic"  # wire mode kept for Bridge compatibility
NEWS_PHOTO="automated_first_party_text_and_visual_review"
NEWS_GRAPHIC="automated_first_party_text_and_graphic_review"
NEWS_METHODS={NEWS_PHOTO,NEWS_GRAPHIC}
MANUAL_GRAPHIC="editorial_source_review_graphic"
RESERVE_PHOTO="automated_evergreen_text_and_visual_review"
RESERVE_GRAPHIC="automated_evergreen_text_and_graphic_review"
# 23/12 Luca: original/editorial graphic template is anonymous generic,
# banned as cover. Only declared pertinent AI, last resort with evidence.
COVER_KINDS={"ai_illustration","original_illustration"}
# Legacy full flag set, still recorded when the reviewer returns it.
CORE=("eligible","all_facts_supported","original","title_supported","specific_editorial_value","non_sensitive","not_misleading")
TRUTH=("all_facts_supported","title_supported","non_sensitive","not_misleading")

def truth_review(review):
    """Truth minimum: facts supported, title accurate, safe, not misleading.

    Explicit truth flags all True pass; a bare pass:true with no truth
    flag False also passes (missing flags are format, not falsity).
    Any truth flag False always blocks.
    """
    if not isinstance(review,dict):return False
    if any(review.get(k) is False for k in TRUTH):return False
    return all(review.get(k) is True for k in TRUTH) or review.get("pass") is True

def exact_evergreen_review(review):
    return truth_review(review)

def exact_graphic_review(review):
    return truth_review(review)

def _sources_match(doc,ev):
    sources=doc.get("sources")
    if not isinstance(sources,list) or not sources:return False
    urls=[s.get("url") if isinstance(s,dict) else None for s in sources]
    if any(not isinstance(u,str) or not u.startswith("https://") for u in urls):return False
    kind=ev.get("evidence_kind")
    if kind=="corroborated_secondary":
        return (len(urls)==2 and urls==ev.get("source_urls")
                and len(set(ev.get("corroboration_hosts") or []))==2)
    if kind=="single_secondary_attributed":
        # Fix13: one reputable secondary source, explicitly attributed.
        return len(urls)==1 and urls==ev.get("source_urls") and bool(ev.get("corroboration_hosts"))
    return len(urls)==1 and urls[0]==ev.get("primary_url")

def approved_graphic(doc):
    """Pertinent declared illustration cover (AI or original), never anonymous.

    The dossier must name its cover kind; legacy dossiers without one are
    treated as original illustration and re-rendered subject-pertinent by
    the publisher, never as the old anonymous title card.
    """
    ev=doc.get("approval_evidence",{})
    if doc.get("media_mode")!=GRAPHIC or doc.get("photo_specs")!=[]:return False
    if doc.get("cover_kind") not in COVER_KINDS:return False
    # Photo search must be recorded exhausted before any illustration.
    exhausted=doc.get("photo_search_exhausted")
    if not (isinstance(exhausted,dict) and exhausted.get("attempted",0)>=1
            and isinstance(exhausted.get("queries"),list) and exhausted["queries"]):
        return False
    if doc.get("cover_kind")=="ai_illustration":
        # Declared AI only: model + prompt recorded, bytes present.
        if not (isinstance(doc.get("cover_ai_model"),str) and doc["cover_ai_model"].strip()
                and isinstance(doc.get("cover_prompt"),str) and len(doc["cover_prompt"])>=20
                and isinstance(doc.get("cover_image_base64"),str) and len(doc["cover_image_base64"])>10000):
            return False
    if doc.get("approval_method")==RESERVE_GRAPHIC:
        return (isinstance(ev,dict) and truth_review(ev.get("editorial_review"))
                and _sources_match(doc,ev))
    if doc.get("approval_method")==MANUAL_GRAPHIC:
        sources=doc.get("sources")
        return (doc.get("publication_authorized") is True
                and isinstance(ev,dict)
                and isinstance(ev.get("reviewer"),str) and bool(ev["reviewer"].strip())
                and isinstance(ev.get("reviewed_at"),str) and isinstance(sources,list) and bool(sources)
                and ev.get("reviewed_source_urls")==[x.get("url") for x in sources]
                and all(isinstance(x.get("url"),str) and x["url"].startswith("https://") for x in sources)
                and isinstance(ev.get("editorial_note"),str) and len(ev["editorial_note"])>=20)
    return (doc.get("approval_method")==NEWS_GRAPHIC
            and isinstance(ev,dict) and truth_review(ev.get("editorial_review"))
            and _sources_match(doc,ev))

def review_valid(doc):
    if doc.get("approval_method")==NEWS_GRAPHIC:return approved_graphic(doc)
    from genzone_auto_approval import exact_review
    count=len(doc.get("photo_specs") or []) or (1 if doc.get("media_mode")=="commons_cover" else 2)
    ev=doc.get("approval_evidence") if isinstance(doc,dict) else None
    if exact_review(ev.get("visual_review") if isinstance(ev,dict) else None,count):
        return True
    # Metadata-cover dossiers (promote() exact Commons metadata path,
    # no vision claim) carry editorial_review + cover_verification
    # instead of visual_review; publisher visual_approved() accepts
    # them, so restore must too (17/12/2026 silent-drop bug). Require
    # the truth review and licensed, repertory-declared specs.
    if not isinstance(ev,dict) or ev.get("cover_verification")!="commons_exact_metadata":
        return False
    specs=doc.get("photo_specs")
    if not truth_review(ev.get("editorial_review")):return False
    if not isinstance(specs,list) or not 1<=len(specs)<=4:return False
    return all(isinstance(x,dict)
               and isinstance(x.get("commons_title"),str) and x["commons_title"].strip()
               and isinstance(x.get("license"),str) and x["license"].strip()
               and isinstance(x.get("license_url"),str)
               and x["license_url"].startswith("https://")
               and ("repertorio" in str(x.get("alt","")).casefold()
                    or "illustrativ" in str(x.get("alt","")).casefold())
               for x in specs)
