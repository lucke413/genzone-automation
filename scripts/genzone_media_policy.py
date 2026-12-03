"""Independent text/graphics approval, distinct from photographic approval."""
GRAPHIC="editorial_graphic"
NEWS_PHOTO="automated_first_party_text_and_visual_review"
NEWS_GRAPHIC="automated_first_party_text_and_graphic_review"
NEWS_METHODS={NEWS_PHOTO,NEWS_GRAPHIC}
CORE=("eligible","all_facts_supported","original","title_supported","specific_editorial_value","non_sensitive","not_misleading")

def exact_graphic_review(review):
    return (isinstance(review,dict) and all(review.get(k) is True for k in CORE)
            and review.get("current_news_angle") is True and review.get("issues")==[])

def approved_graphic(doc):
    ev=doc.get("approval_evidence",{})
    return (doc.get("approval_method")==NEWS_GRAPHIC
            and doc.get("media_mode")==GRAPHIC and doc.get("photo_specs")==[]
            and isinstance(ev,dict) and ev.get("text_review")=={"pass":True,"issues":[]}
            and exact_graphic_review(ev.get("editorial_review"))
            and isinstance(doc.get("sources"),list) and len(doc["sources"])==1
            and doc["sources"][0].get("url")==ev.get("primary_url"))

def review_valid(doc):
    if doc.get("approval_method")==NEWS_GRAPHIC:return approved_graphic(doc)
    from genzone_auto_approval import exact_review
    return exact_review(doc.get("approval_evidence",{}).get("visual_review"))
