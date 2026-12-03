#!/usr/bin/env python3
"""Exact owner-authorized correction of post 533, never republish.
Try existing signed Bridge capability; legacy direct application password
only if already configured and authenticated, on the same HTTPS host.
"""
import base64,html,json,os,re
from genzone_bridge import request
from genzone_publish_pilot import commons_file,download_photo
from genzone_gemini_editorial import commons_pages,licensed_candidates
from genzone_image_audit import archive_inventory,ensure_unused
from genzone_facebook_publish import wordpress_json
from altervista_draft import WordPressClient

SLUG="uomini-donne-lara-andrea-fabio-puntata-2-dicembre"
FILE="File:Tina cipollari, 2012, 02.jpg"
ALT="Tina Cipollari, opinionista di Uomini e Donne, foto di repertorio del 2012 (non della puntata)"
SCOPE={"post_id":533,"old_media_id":549,"slug":SLUG}
OLD_SUFFIX=" · Foto di repertorio: Uomini e Donne (foto di repertorio; ridimensionata)"

def main():
    key=os.environ["GENZONE_BRIDGE_SECRET"].strip()
    ping=request("ping",{},key)
    if ping.get("ok") is not True:raise RuntimeError("Bridge non autenticato")
    post,_=wordpress_json("posts/533","_fields=id,slug,status,featured_media")
    if post.get("slug")!=SLUG or post.get("status")!="publish":raise RuntimeError("Articolo pubblico non corrispondente")
    if post.get("featured_media")!=549:
        print("OWNER REJECTED COVER: old attachment no longer active; no write",flush=True);return
    rows=licensed_candidates(commons_pages("titles",[FILE]),set())
    row=next((x for x in rows if x["commons_title"].casefold()==FILE.casefold()),None)
    if not row:raise RuntimeError("Foto di repertorio autorizzata non disponibile")
    spec={k:row[k] for k in ("commons_title","credit","license","license_url")}
    spec.update(alt=ALT,filename=SLUG+"-tina-cipollari.jpg")
    photo=commons_file(spec)
    ensure_unused([photo],SLUG,archive_inventory())
    data=download_photo(photo.pop("image_url"))
    compatible=ping.get("rejected_cover_revision")==1
    wp=None
    if compatible:
        if request("replace-rejected-cover",{**SCOPE,"mode":"check"},key).get("ok") is not True:raise RuntimeError("Preflight fallito")
    else:
        username=os.getenv("WP_USERNAME","").strip();password=os.getenv("WP_APP_PASSWORD","")
        if not username or not password:
            print("::error::Bridge 1.5.12 non installato; credenziali REST applicative non configurate. Nessuna modifica WordPress.",flush=True)
            return
        wp=WordPressClient(username,password)
        try:
            before=wp.request("/posts/533?context=edit")
        except RuntimeError as exc:
            print("::error::Autenticazione REST non utilizzabile; serve Bridge 1.5.12. Nessuna modifica WordPress.",flush=True);return
        if before.get("slug")!=SLUG or before.get("featured_media")!=549 or before.get("status")!="publish":raise RuntimeError("Stato cambiato")
        raw=before.get("content",{}).get("raw","")
        pat=r'<a\b[^>]*href="https://commons\.wikimedia\.org/wiki/File:Pittore_di_Acheloo[^"]*hydria_attica_da_Vulci[^"]*"[^>]*>[^<]*</a>\s*·\s*<a\b[^>]*>[^<]*</a>'+re.escape(OLD_SUFFIX)
        matches=list(re.finditer(pat,raw))
        if len(matches)!=1:raise RuntimeError("Credito precedente non univoco; nessuna modifica")
        escaped=lambda s:html.escape(s,quote=True)
        credit='<a href="'+escaped(photo["source_page"])+'" rel="license external noopener" target="_blank">'+escaped(photo["credit"])+'</a> · <a href="'+escaped(photo["license_url"])+'" rel="license external noopener" target="_blank">'+escaped(photo["license"])+'</a> · '+escaped(ALT)+' (ridimensionata)'
        updated=raw[:matches[0].start()]+credit+raw[matches[0].end():]
    uploaded=request("upload-commons-photo",{**photo,"content_base64":base64.b64encode(data).decode("ascii")},key)
    media=uploaded.get("media_id")
    if type(media) is not int or media<=0:raise RuntimeError("Upload non confermato")
    if compatible:
        out=request("replace-rejected-cover",{**SCOPE,"mode":"apply","photo":{**photo,"media_id":media}},key)
        if out.get("ok") is not True or out.get("media_id")!=media:raise RuntimeError("Riparazione non confermata")
    else:
        latest=wp.request("/posts/533?context=edit")
        if latest.get("featured_media")!=549 or latest.get("content",{}).get("raw")!=raw:raise RuntimeError("Articolo modificato durante la preparazione; nessuna scrittura")
        out=wp.request("/posts/533",{"featured_media":media,"content":updated})
        if out.get("featured_media")!=media or out.get("status")!="publish" or out.get("date_gmt")!=before.get("date_gmt"):raise RuntimeError("Modifica REST non confermata")
        print("REST fallback: protected plugin photo-credit meta may require later synchronization",flush=True)
    public,_=wordpress_json("posts/533","_fields=id,slug,status,featured_media,content")
    if public.get("featured_media")!=media or "Pittore_di_Acheloo" in public.get("content",{}).get("rendered",""):raise RuntimeError("Verifica pubblica fallita")
    print("OWNER REJECTED COVER REPLACED:",media,photo["source_page"],flush=True)

if __name__=="__main__":main()
