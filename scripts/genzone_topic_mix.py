"""Date-effective editorial topic targets; never force unapproved articles."""
from genzone_edition_policy import effective
ROTATING = (
    ("musica", "amore-vita", "game-tech"),
    ("trend-viral", "cinema-tv", "beauty"),
    ("manga-libri", "lifestyle", "quiz-curiosita"),
)


def edition_topics(day):
    first, second, third = ROTATING[day.toordinal() % len(ROTATING)]
    if effective(day):
        return ("people-gossip", "reality-talent", "moda", "people-gossip", first,
                "reality-talent", "people-gossip", "moda", "reality-talent", "people-gossip")
    return (
        "people-gossip", "reality-talent", "moda", "people-gossip", first,
        "reality-talent", "people-gossip", second, "reality-talent", "people-gossip",
        "moda", "people-gossip", "reality-talent", third, "people-gossip",
    )


CORE_CAPS={"people-gossip":4,"reality-talent":3,"moda":2}

def strict_mix(day):
    from datetime import date
    return day>=date(2026,12,3)

def mix_allows(slug,counts,day):
    if not strict_mix(day):return True
    # Targets guide discovery and scheduling; flexible ceilings prevent an
    # otherwise relevant current article from being discarded for a quota gap.
    flex={"people-gossip":6,"reality-talent":6,"moda":4}
    if slug in flex:return counts.get(slug,0)<flex[slug]
    if slug=="game-tech" and counts.get(slug,0)>=1:return False
    return counts.get(slug,0)<2 and sum(v for k,v in counts.items() if k not in CORE_CAPS)<3

def reader_relevant(title,source_url=""):
    """Cheap deterministic exclusion of trade/advertising/investor news."""
    import re
    from newsroom import normalized
    text=normalized(title+" "+source_url.replace("-"," ").replace("_"," "))
    return not re.search(r"\b(?:advertisers?|advertising|inserzionist[ai]|investors?|investitor[ei]|investor day|earnings|quarterly results|trimestrale|fatturato|financial framework|metriche per artisti|ad tech|b2b|corporate strategy|risultati finanziari|commercial partnership|business to business)\b",text)

def ordered_news(leads,day,category_fn,rank_fn):
    from collections import defaultdict
    buckets=defaultdict(list)
    for lead in leads:buckets[category_fn(lead)].append(lead)
    for rows in buckets.values():rows.sort(key=rank_fn)
    core=list(CORE_CAPS)
    result=[]
    # Interleave core categories, never move an easier optional feed ahead.
    while any(buckets[c] for c in core):
        for c in core:
            if buckets[c]:result.append(buckets[c].pop(0))
    rotating=next(c for c in edition_topics(day) if c not in CORE_CAPS)
    other=sorted((x for c,rows in buckets.items() if c not in CORE_CAPS for x in rows),key=lambda x:(category_fn(x)!=rotating,rank_fn(x)))
    # Bound scouting; retain at most 12 optional leads even when many gaming feeds exist.
    return result+other[:12]

def inventory_counts(rows,queue,root,public_lookup=None):
    """Count actual published/future ordinary posts, not just queue position."""
    import json
    from collections import Counter
    known={}
    for item in queue:
        if not item.get("manifest"):continue
        try:known[item["slug"]]=json.loads((root/item["manifest"]).read_text()).get("category_slug")
        except (ValueError,OSError,KeyError,TypeError):continue
    missing=[row for row in rows if not known.get(row.get("slug"))]
    if missing and public_lookup:known.update(public_lookup(missing))
    counts=Counter()
    for row in rows:
        slug=known.get(row.get("slug"))
        if not slug:raise ValueError("Today's category inventory incomplete; no automatic overflow")
        counts[slug]+=1
    return counts

def public_category_lookup(rows):
    """Resolve missing published rows from public WordPress categories, never guess future categories."""
    from genzone_daily_scheduler import public_posts,SITE
    from genzone_publish_pilot import fetch_json
    cats=fetch_json(SITE+"/wp-json/wp/v2/categories?per_page=100&_fields=id,slug")
    mapping={x["id"]:x["slug"] for x in cats}
    ids=[str(x["id"]) for x in rows if x.get("status")=="publish"]
    if not ids:return {}
    posts=public_posts({"include":",".join(ids),"per_page":100,"_fields":"id,slug,categories"})
    result={}
    for post in posts:
        slugs=[mapping[x] for x in post["categories"] if x in mapping and mapping[x]!="uncategorized"]
        if len(slugs)==1:result[post["slug"]]=slugs[0]
    return result
