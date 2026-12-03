"""Verify every public article in the current Rome edition, not just the latest."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlencode
import json
from pathlib import Path
from check_genzone_live_pilot import get
from genzone_facebook_publish import wordpress_json, check_image
from genzone_image_audit import Content, image_key
from genzone_social_preview import ROME, same_site_article, plain


class ArticlePage(Content):
    def __init__(self):
        super().__init__()
        self.headings = []
        self.heading = None

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == "h1":
            self.heading = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "h1" and self.heading is not None:
            self.headings.append(" ".join("".join(self.heading).split()))
            self.heading = None


def audit_post(post):
    result={"id":post["id"],"slug":post["slug"],"url":post["link"],
            "featured_media":post.get("featured_media"),"status":"error","kind":"unknown"}
    try:
        if post["status"]!="publish" or not same_site_article(post["link"]):
            raise RuntimeError("Permalink pubblico non verificato")
        media_id=post.get("featured_media")
        if type(media_id) is not int or media_id<1:
            raise RuntimeError("Immagine in evidenza assente da WordPress")
        media,_=wordpress_json("media/"+str(media_id),"_fields=id,source_url,mime_type")
        if media.get("id")!=media_id or media.get("mime_type") not in {"image/jpeg","image/png"}:
            raise RuntimeError("Media WordPress non valido")
        source=media["source_url"]
        result["image_url"]=source
        content=post.get("content",{}).get("rendered","")
        result["kind"]="editorial_graphic" if "gzbr-original-cover-credit" in content else "non_graphic"
        if media_id==549 or ("Pittore_di_Acheloo" in content and "hydria_attica_da_Vulci" in content):
            result["kind"]="rejected_cover"
            raise RuntimeError("Copertina rifiutata dal proprietario: vaso archeologico, non Uomini e Donne")
        check_image(source)
        parser=ArticlePage()
        parser.feed(get(post["link"]))
        title=plain(post["title"]["rendered"])
        if not title or title not in parser.headings:
            raise RuntimeError("Titolo dell'articolo assente dal permalink pubblico")
        key=image_key(source)
        rendered=[x["url"] for x in parser.images if key and x["key"]==key]
        if not rendered:
            raise RuntimeError("Copertina presente in WordPress ma assente dall'HTML pubblico")
        check_image(rendered[0])
        result.update(status="ok",rendered_cover=rendered[0])
        print("FRONTEND PUBBLICO VERIFICATO:",post["id"],post["link"],result["kind"],flush=True)
    except Exception as exc:
        result["error"]=str(exc)[:240]
        print("COVER ERROR:",post["slug"],type(exc).__name__,result["error"],flush=True)
    return result


def main():
    start=datetime.now(ROME).replace(hour=0,minute=0,second=0,microsecond=0)
    query=urlencode({"status":"publish","per_page":30,"orderby":"date","order":"desc",
                     "_fields":"id,slug,link,title,status,date_gmt,featured_media,content"})
    posts,_=wordpress_json("posts",query)
    today=[p for p in posts if datetime.fromisoformat(p["date_gmt"]).replace(tzinfo=timezone.utc)>=start]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(audit_post,today))
    summary={"published_today":len(rows),"valid_rendered_cover":sum(x["status"]=="ok" for x in rows),
             "graphic_covers":sum(x["kind"]=="editorial_graphic" for x in rows),
             "missing_or_invalid":sum(x["status"]!="ok" for x in rows),"rows":rows}
    out=Path(__file__).resolve().parents[1]/"build/public-cover-audit.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print("PUBLIC COVER AUDIT:",json.dumps(summary,ensure_ascii=False),flush=True)
    if summary["graphic_covers"]:
        print("::warning::Sono ancora presenti copertine grafiche nell'edizione pubblica; non sono fotografie reali.",flush=True)
    if summary["missing_or_invalid"]:
        raise RuntimeError("Almeno una copertina pubblica manca o non viene visualizzata")
    return 0


if __name__ == "__main__":
    main()
