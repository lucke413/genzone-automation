"""Independent text/graphics approval, distinct from photographic approval."""
GRAPHIC="editorial_graphic"
NEWS_PHOTO="automated_first_party_text_and_visual_review"
NEWS_GRAPHIC="automated_first_party_text_and_graphic_review"
NEWS_METHODS={NEWS_PHOTO,NEWS_GRAPHIC}
MANUAL_GRAPHIC="editorial_source_review_graphic"
RESERVE_PHOTO="automated_evergreen_text_and_visual_review"
RESERVE_GRAPHIC="automated_evergreen_text_and_graphic_review"

def exact_evergreen_review(review):
    return (isinstance(review,dict) and all(review.get(k) is True for k in CORE)
            and review.get("evergreen") is True and review.get("issues")==[])
CORE=("eligible","all_facts_supported","original","title_supported","specific_editorial_value","non_sensitive","not_misleading")

def exact_graphic_review(review):
    return (isinstance(review,dict) and all(review.get(k) is True for k in CORE)
            and review.get("current_news_angle") is True and review.get("issues")==[])

def approved_graphic(doc):
    ev=doc.get("approval_evidence",{})
    if doc.get("approval_method")==RESERVE_GRAPHIC:
        return (doc.get("media_mode")==GRAPHIC and doc.get("photo_specs")==[]
                and isinstance(ev,dict) and ev.get("text_review")=={"pass":True,"issues":[]}
                and exact_evergreen_review(ev.get("editorial_review"))
                and isinstance(doc.get("sources"),list) and len(doc["sources"])==1
                and doc["sources"][0].get("url")==ev.get("primary_url"))
    if doc.get("approval_method")==MANUAL_GRAPHIC:
        # Explicit editor-authored repository dossier, never an automated
        # model's claimed visual approval. Actual reviewed citations required.
        from urllib.parse import urlsplit
        sources=doc.get("sources")
        return (doc.get("publication_authorized") is True and doc.get("media_mode")==GRAPHIC
                and doc.get("photo_specs")==[] and isinstance(ev,dict)
                and isinstance(ev.get("reviewer"),str) and bool(ev["reviewer"].strip())
                and isinstance(ev.get("reviewed_at"),str) and isinstance(sources,list) and bool(sources)
                and ev.get("reviewed_source_urls")==[x.get("url") for x in sources]
                and all(urlsplit(x.get("url","")).scheme=="https" for x in sources)
                and isinstance(ev.get("editorial_note"),str) and len(ev["editorial_note"])>=30
                and doc.get("review",{}).get("current_news_angle") is True)
    return (doc.get("approval_method")==NEWS_GRAPHIC
            and doc.get("media_mode")==GRAPHIC and doc.get("photo_specs")==[]
            and isinstance(ev,dict) and ev.get("text_review")=={"pass":True,"issues":[]}
            and exact_graphic_review(ev.get("editorial_review"))
            and isinstance(doc.get("sources"),list) and (
                (len(doc["sources"])==1 and doc["sources"][0].get("url")==ev.get("primary_url"))
                or (ev.get("evidence_kind")=="corroborated_secondary"
                    and len(doc["sources"])==2
                    and [s.get("url") for s in doc["sources"]]==ev.get("source_urls")
                    and len(set(ev.get("corroboration_hosts") or []))==2)))

def review_valid(doc):
    if doc.get("approval_method")==NEWS_GRAPHIC:return approved_graphic(doc)
    from genzone_auto_approval import exact_review
    return exact_review(doc.get("approval_evidence",{}).get("visual_review"),1 if doc.get("media_mode")=="commons_cover" else 2)
