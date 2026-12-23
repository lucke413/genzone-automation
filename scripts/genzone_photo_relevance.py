"""Subject-first photo discovery. Metadata matches are NOT visual approval."""
import re
from newsroom import normalized

# Explicit named entities are not translatable generic nouns.
NAMED=("spotify","netflix","disney","playstation","nintendo","xbox","tiktok","youtube","instagram","nike","adidas","pinterest","apple","sanremo","x factor","grande fratello","uomini e donne","amici di maria de filippi","temptation island","masterchef","tú sí que vales","verissimo","man e skin","maneskin")
STOP=set("""wrapped the and for with from una uno delle della degli dello nuovi nuove nuovo nuova news notizie articolo tutte tutti novita arriva arrivano dicembre novembre gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre anno oggi ieri foto fotografia immagine images image picture photo music musica artisti artist creators creator creatori app smartphone telefonino device dispositivo prova test about on how what your you italian italy italia official ufficiale 2026 2025 2027 file jpg jpeg png backstage clip video spettacolo talent reality moda fashion trend style show giorno prossimo puntata finale social""".split())
def tokens(value):
    return {x for x in normalized(value or "").split() if len(x)>=4 and not x.isdecimal() and x not in STOP}

def has_phrase(text,phrase):
    return (" "+normalized(phrase)+" ") in (" "+normalized(text)+" ")

def subject_anchors(*titles):
    text=" ".join(x for x in titles if isinstance(x,str))
    return tuple(x for x in NAMED if has_phrase(text,x))

def subject_queries(title,source_title,suggested):
    titles=" ".join((title or "",source_title or ""))
    anchors=subject_anchors(titles)
    # Named people/models from the actual headline, not an isolated surname.
    names=list(dict.fromkeys(re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}(?:\s+(?:[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}|de|di|della|De|Di|Della|Da|Lo|La|Le)){1,3}\b",title or "")))
    names=[q for q in names if len(tokens(q))>=2 and not any(has_phrase(q,a) for a in anchors)]
    # Search the actual proper name before the campaign name/translated headline.
    if anchors:
        first=anchors[0]
        specific={"spotify":("Spotify","Spotify app","Spotify music streaming"),"amici di maria de filippi":("Amici di Maria De Filippi","Amici talent show"),"grande fratello":("Grande Fratello Italia","Grande Fratello logo"),"uomini e donne":("Uomini e Donne Maria De Filippi",),"x factor":("X Factor Italia","X Factor Italy")}
        queries=names+list(specific.get(first,(first,first+" photo")))
        queries.extend(q for q in suggested if any(has_phrase(q,a) for a in anchors))
        return list(dict.fromkeys(queries))[:6]
    # For unnamed entities insist on a meaningful subject word in the headline.
    story=tokens(titles)
    return list(dict.fromkeys(names+[q for q in suggested if tokens(q)&story]))[:6]

def metadata_relevant(candidate,title,source_title="",query=""):
    """Fix13 pertinence minimum: the licensed image must name the subject.

    Logos, screenshots, illustrations and posters of the actual subject
    are pertinent repertory (rights are verified separately); only the
    homonym guard stays, because a wrong person is a truth problem.
    One shared subject token in title/description is enough; the visual
    review and the repertory caption do the rest.
    """
    text=" ".join(str(candidate.get(k) or "") for k in ("commons_title","description"))
    anchors=subject_anchors(title,source_title)
    if re.search(r"\b(?:footballer|football player|soccer|fußball|fussball|calciator[ei]|karlsruher)\b",text,re.I) and not re.search(r"\b(?:calcio|football|soccer|calciator[ei])\b",title+" "+source_title,re.I):return False
    if anchors and any(has_phrase(text,a) for a in anchors):return True
    # A named person/subject in the headline must be named by the image:
    # a generic context word ("concert", "stadium") is not pertinence.
    names=list(dict.fromkeys(re.findall(r"\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}(?:\s+(?:[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}|de|di|della|De|Di|Della|Da|Lo|La|Le)){1,3}\b",(title or "")+" "+(source_title or ""))))
    if names:
        return any(has_phrase(text,n) or tokens(n)&tokens(text) for n in names)
    if query and has_phrase(text,query) and tokens(query)&tokens(title+" "+source_title):return True
    story=tokens(title+" "+source_title)
    search=tokens(query)
    if not story and not search:return False
    return bool((story|search)&tokens(text))

# Archive ("repertorio") context terms per editorial area. They only widen
# the search for an older but fitting licensed photograph of the SAME
# subject; metadata_relevant() still decides relevance, so a context word
# alone never makes a generic image acceptable.
ARCHIVE_CONTEXT={
 "Musica":("live concert","on stage","concert"),
 "People & Gossip":("portrait","interview","red carpet"),
 "Reality & Talent":("television studio","tv show"),
 "Cinema & TV":("film premiere","red carpet","press conference"),
 "Moda":("fashion show","runway"),
 "Beauty":("makeup","beauty"),
 "Game & Tech":("video game","console","smartphone"),
 "Manga & Libri":("manga","book cover","comic"),
 "Trend & Viral":("social media","smartphone"),
 "Lifestyle":("city life","travel"),
 "musica":("live concert","on stage","concert","singer"),
 "people-gossip":("portrait","interview","red carpet"),
 "reality-talent":("television studio","tv show","presenter"),
 "cinema-tv":("film premiere","red carpet","press conference","theatre"),
 "moda":("fashion show","runway","sneakers"),
 "beauty":("makeup","beauty","hair"),
 "game-tech":("video game","console","smartphone","controller"),
 "manga-libri":("manga","book cover","comic","bookstore"),
 "trend-viral":("social media","smartphone","portrait"),
 "lifestyle":("city life","travel","stadium","tennis"),
 "quiz-curiosita":("portrait","archive"),
 "amore-vita":("portrait","interview"),
}
def archive_queries(title,source_title,suggested,category=""):
    """Repertory queries: exact subject first, then subject+context.

    No freshness is required of the photograph itself: an old archive
    image of the same subject is preferred over the editorial graphic.
    Queries stay anchored to named subjects / suggested subject terms so
    relevance is never loosened to generic stock."""
    base=subject_queries(title,source_title,suggested)
    subjects=[]
    for q in base:
        if q not in subjects:subjects.append(q)
    contexts=ARCHIVE_CONTEXT.get(category,("archive","portrait","live"))
    out=list(subjects)
    # 17/12: wider repertory search (9 anonymous graphics remained):
    # more subjects x more contexts; metadata_relevant() still gates
    # every candidate, so breadth never loosens pertinence.
    for q in subjects[:3]:
        for ctx in contexts:
            cand=(q+" "+ctx).strip()
            if len(cand)<=100 and cand not in out:out.append(cand)
    return out[:14]
