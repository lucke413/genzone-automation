"""Deterministic Italian focus keyphrase gate: no external AI or paid API calls."""
import html
import re
import unicodedata

STOP=set("a ad al alla alle allo agli ai an anche ancora altro altra altri altre che chi ci cio come con cosa da dal dalla dalle dei del della delle degli di d dopo dove e ed è ecco gli i il in io l la le lo loro ma mi ne nel nella nelle non o od per perché perche piu più quale quali quanto qui se si sia sono su sul sulla sulle tra un una uno vi voi oggi ieri domani nuovo nuova nuovi nuove tutto tutti tutte notizia notizie scopri guida news cambia cambiato sapere vediamo cosa sapere sapere".split())

def words(text):
    return re.findall(r"[^\W_]+",html.unescape(re.sub(r"<[^>]*>"," ",str(text or ""))),re.UNICODE)

def norm(word):
    return "".join(c for c in unicodedata.normalize("NFKD",word.casefold()) if not unicodedata.combining(c))

def contains(tokens,phrase):
    n=len(phrase)
    return sum(tokens[i:i+n]==phrase for i in range(len(tokens)-n+1))

def valid_parts(parts):
    t=[norm(w) for w in parts]
    # Fix13: SEO format never discards a truthful article.
    return (1<=len(t)<=5 and 3<=len(" ".join(parts))<=75
            and sum(w not in STOP for w in t)>=1 and any(any(c.isalpha() for c in w) for w in t)
            and not all(w.isnumeric() for w in t))

def article_text(doc):
    return " ".join(str(s.get("text","")) for s in doc.get("sections",[]) if isinstance(s,dict))

def valid_keyword(keyword,title,body):
    if not isinstance(keyword,str) or not keyword.strip() or re.search(r"[<>,\n\r]",keyword):
        return False
    p=words(keyword)
    if not valid_parts(p):return False
    phrase=[norm(w) for w in p]
    # Installed Altervista bridge is stricter than repo PHP: exact phrase
    # must occur in BOTH title and body (Panariello OK, Sanremo/MasterChef
    # title-only phrases rejected gzbr_seo_keyword). Require both always.
    return bool(contains([norm(w) for w in words(title)],phrase) and contains([norm(w) for w in words(body)],phrase))

def derive_keyword(title,body):
    c=keyword_candidates(title,body)
    return c[0] if c else None

def keyword_candidates(title,body,limit=8):
    """Ordered safe variants: exact phrase in title AND body, meaningful,
    no leading/trailing stopword or bare number, 2-4 words preferred."""
    t=words(title); b=[norm(w) for w in words(body)]; scored=[]
    for i in range(len(t)):
        for n in range(1,6):
            p=t[i:i+n]
            if len(p)!=n or not valid_parts(p):continue
            pp=[norm(w) for w in p]
            if pp[0] in STOP or pp[-1] in STOP or pp[0].isnumeric() or pp[-1].isnumeric():continue
            count=contains(b,pp)
            if not count:continue
            meaningful=sum(w not in STOP and not w.isnumeric() for w in pp)
            if meaningful<1:continue
            score=10*min(meaningful,3)+3*min(count,4)-2*abs(n-3)-2*i-(12 if n==1 else 0)-(5 if any(w.isnumeric() for w in pp) else 0)
            scored.append((-score,i,n," ".join(p)))
    out=[]
    for _,_,_,kw in sorted(scored):
        if kw.casefold() not in [x.casefold() for x in out]:out.append(kw)
        if len(out)>=limit:break
    return out

def prepare_focus_keyword(doc):
    title=doc.get("title",""); body=article_text(doc)
    supplied=doc.get("focus_keyword")
    if supplied and valid_keyword(supplied,title,body):
        doc["focus_keyword"]=supplied.strip();return doc["focus_keyword"]
    # Reduced controls: an unsupported supplied keyword is replaced with a
    # verified title+body phrase, never a reason to discard the article.
    candidate=derive_keyword(title,body)
    if candidate:
        doc["focus_keyword"]=candidate
        return candidate
    # Fix13 law: SEO format never discards a truthful article. Fall back
    # to the best meaningful title phrase; the publisher retries
    # title+body variants and finally omits the keyword (exit 25 skip
    # only if the bridge rejects every variant pre-insertion).
    t=words(title)
    for n in (3,2,4,1,5):
        for i in range(len(t)-n+1):
            p=t[i:i+n]; pp=[norm(w) for w in p]
            if valid_parts(p) and pp[0] not in STOP and pp[-1] not in STOP \
                    and not pp[0].isnumeric() and not pp[-1].isnumeric():
                doc["focus_keyword"]=" ".join(p)
                return doc["focus_keyword"]
    doc.pop("focus_keyword",None)
    return None
