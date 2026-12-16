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
    return bool(contains([norm(w) for w in words(title)],phrase) or contains([norm(w) for w in words(body)],phrase))

def derive_keyword(title,body):
    t=words(title)
    b=[norm(w) for w in words(body)]
    best=None
    for i in range(len(t)):
        for n in range(1,6):
            p=t[i:i+n]
            if len(p)!=n or not valid_parts(p):continue
            pp=[norm(w) for w in p]
            count=contains(b,pp)
            # Fix13: title occurrence suffices (valid_keyword: title OR body).
            meaningful=sum(w not in STOP for w in pp)
            score=10*min(meaningful,3)+3*min(count,4)-2*abs(n-3)-2*i
            if best is None or score>best[0]:best=(score," ".join(p))
    return best[1] if best else None

def prepare_focus_keyword(doc):
    title=doc.get("title",""); body=article_text(doc)
    supplied=doc.get("focus_keyword")
    if supplied is not None and supplied!="":
        if not valid_keyword(supplied,title,body):raise ValueError("Invalid editorial SEO focus keyword: not supported by title and body")
        return supplied.strip()
    candidate=derive_keyword(title,body)
    if not candidate or not valid_keyword(candidate,title,body):
        raise ValueError("No verifiable SEO focus keyword: editorial review required")
    doc["focus_keyword"]=candidate
    return candidate
