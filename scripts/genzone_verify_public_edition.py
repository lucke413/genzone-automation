"""Verify the latest public article in the Rome edition without a publisher token."""
from datetime import datetime, timezone
from urllib.parse import urlencode
from check_genzone_live_pilot import get
from genzone_facebook_publish import wordpress_json
from genzone_image_audit import Content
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


def main():
    start = datetime.now(ROME).replace(hour=0, minute=0, second=0, microsecond=0)
    query = urlencode({"status":"publish", "per_page":1, "orderby":"date", "order":"desc",
                       "_fields":"id,link,title,status,date_gmt,featured_media"})
    posts, _ = wordpress_json("posts", query)
    if not posts:
        print("Nessun articolo pubblico nell'archivio")
        return
    post = posts[0]
    published = datetime.fromisoformat(post["date_gmt"]).replace(tzinfo=timezone.utc)
    if published < start:
        print("In attesa della prima uscita pubblica di oggi")
        return
    if post["status"] != "publish" or not same_site_article(post["link"]):
        raise RuntimeError("Permalink pubblico non verificato")
    page = get(post["link"])
    title = plain(post["title"]["rendered"])
    parser = ArticlePage()
    parser.feed(page)
    if not title or title not in parser.headings:
        raise RuntimeError("Titolo dell'articolo assente dal permalink pubblico")
    if not post["featured_media"] or not parser.images:
        raise RuntimeError("Immagine assente nell'articolo pubblico")
    print("FRONTEND PUBBLICO VERIFICATO:", post["id"], post["link"], flush=True)


if __name__ == "__main__":
    main()
