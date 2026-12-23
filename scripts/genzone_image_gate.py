"""Identity gate for covers/internal photos and social sharing (23/12/2026).

Luca mandate: a wrong/generic cover must never publish or be shared.
Rules, deterministic, every path (fresh, reserve, pre-approved dossier,
metadata-cover, publisher top-up, social):
- A named person is the photo subject only with identity evidence:
  name in Commons file title, in Commons categories, or description
  stating the photo depicts them. A mere mention in the description
  (cast list, set of a series) is NOT identity: 23/12 Francesco Massaro
  was captioned Claudio Amendola because Amendola was in the cast list.
- Exact identity in title/categories needs no professional-role word:
  23/12 File:Christian De Sica.jpg (description only the name) was
  rejected for lacking "attore", degrading to a generic graphic.
- The original-illustration template is an anonymous generic graphic:
  never a cover, never an internal top-up, never shareable. Declared AI
  illustration stays last resort only with recorded photo-search
  exhaustion evidence.
"""
import re
from genzone_photo_relevance import has_phrase

GENERIC_MARKERS=("illustrazione editoriale originale","gz-cover-",
                 "gzbr-inside-illustration","non fotografia dell'evento",
                 "non fotografia dell’evento","grafica anonima")
DEPICTS=re.compile(r"\b(?:ritrae|raffigura|portrait of|photograph of|photo of|"
                   r"nella foto|in foto|pictured|depicts)\b",re.I)

def identity_evidence(row,query):
    """True only if Commons metadata identifies query as photo subject."""
    if not isinstance(row,dict) or not isinstance(query,str) or len(query.strip())<3:
        return False
    title=str(row.get("commons_title") or row.get("title") or "")
    cats=str(row.get("categories") or "")
    desc=str(row.get("description") or "")
    base=re.sub(r"^File:","",title).rsplit(".",1)[0].replace("_"," ").strip()
    if base.casefold()==query.casefold() or has_phrase(cats,query):
        return True
    if has_phrase(title,query) and len(desc.split())>len(query.split()):
        return True
    if has_phrase(desc,query) and DEPICTS.search(desc):
        return True
    return False

def mention_only(row,query):
    desc=str((row or {}).get("description") or "")
    return has_phrase(desc,query) and not identity_evidence(row,query)

def is_generic_graphic(*texts):
    blob=" ".join(str(t or "") for t in texts).casefold()
    return any(m in blob for m in GENERIC_MARKERS)

def cover_shareable(cover_alt="",cover_caption="",content_html=""):
    """Social gate: generic/illustration cover is never shareable."""
    if is_generic_graphic(cover_alt,cover_caption):
        return False
    m=re.search(r"Copertina:\s*(.{0,160})",content_html or "",re.I|re.S)
    if m and is_generic_graphic(re.sub(r"<[^>]+>"," ",m.group(1))):
        return False
    return True

def audit_article(post,cover_alt=""):
    """Classify a published article's images from REST content HTML."""
    content=((post.get("content") or {}).get("rendered") or "")
    issues=[]
    if not cover_shareable(cover_alt,"",content):
        issues.append("generic_cover")
    if "gzbr-inside-illustration" in content:
        issues.append("generic_inside_illustration")
    for alt,href in re.findall(r'alt="Foto di repertorio:\s*([^"(]+).*?href="https://commons\.wikimedia\.org/wiki/File:([^"]+)"',content,re.S):
        name=alt.strip()
        file_name=href.replace("_"," ")
        if name and not has_phrase(file_name,name):
            issues.append("inside_identity_mismatch:"+name+"!="+file_name)
    return {"id":post.get("id"),"title":((post.get("title") or {}).get("rendered") or ""),
            "link":post.get("link"),"date":post.get("date"),
            "shareable":not issues,"issues":issues}
