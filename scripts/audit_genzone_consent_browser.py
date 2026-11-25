"""Read-only live browser audit; no WP credentials, no publication or ad clicks."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

SITE="https://genzone.altervista.org"
ARTICLE=SITE+"/cesare-cremonini-amatour-palco-centrale-ancona-video-24-novembre-2026/"
REPORT={"site":SITE,"read_only":True,"checks":{},"errors":[]}

def tcf(page):
    return page.evaluate("""() => new Promise(resolve => {
      if(typeof window.__tcfapi!=='function') return resolve({available:false});
      let done=false;
      const finish=x=>{if(!done){done=true;resolve(x)}};
      setTimeout(()=>finish({available:true,timeout:true}),3500);
      try {
        window.__tcfapi('addEventListener',2,(d,ok)=>{
          if(!ok||!d)return;
          finish({available:true,success:ok,cmpId:d.cmpId??null,
            cmpStatus:d.cmpStatus??null,eventStatus:d.eventStatus??null,
            gdprApplies:d.gdprApplies??null,tcStringPresent:!!d.tcString,
            googleVendorConsent:d.vendor?.consents?.[755]??null});
        });
      } catch(e){finish({available:true,error:String(e)})}
    })""")

def is_social(url):
    h=(urlsplit(url).hostname or "").lower()
    return any(h==d or h.endswith("."+d) for d in ("instagram.com","cdninstagram.com","tiktok.com","tiktokcdn.com","tiktokv.com"))

def settle(page):
    page.wait_for_timeout(3000)

def click_choice(page,kind):
    selector={"reject":".iubenda-cs-reject-btn","accept":".iubenda-cs-accept-btn"}[kind]
    loc=page.locator(selector)
    for i in range(loc.count()):
        if loc.nth(i).is_visible():
            loc.nth(i).click(timeout=5000)
            return True
    text={"reject":r"continua senza accettare|rifiuta tutto|rifiuta|reject all","accept":r"accetta e chiudi|accetta tutto|accept all"}[kind]
    for frame in page.frames:
        loc=frame.get_by_text(re.compile(text,re.I),exact=False)
        for i in range(min(loc.count(),20)):
            item=loc.nth(i)
            if item.is_visible():
                item.click(timeout=5000)
                return True
    return False

def state(page):
    return page.evaluate("""() => ({
      iubendaPresent:!!window._iub||!!document.querySelector('#iubenda-cs-banner'),
      bannerVisible:!!document.querySelector('#iubenda-cs-banner') &&
        !!document.querySelector('#iubenda-cs-banner').getClientRects().length &&
        getComputedStyle(document.querySelector('#iubenda-cs-banner')).visibility!=='hidden',
      preferencesLinks:document.querySelectorAll('.iubenda-cs-preferences-link').length,
      suiteFooter:!!document.querySelector('.gz189-privacy-footer'),
      bridgeScriptType:document.getElementById('gzbr-social-script-js-after')?.type??null,
      mediaScriptType:document.getElementById('gzmedia-script-js')?.type??null,
      socialBoxes:document.querySelectorAll('section[data-gz-provider]').length,
      socialIframes:[...document.querySelectorAll('iframe')].map(x=>x.getAttribute('src')||'').filter(s=>/instagram\\.com|tiktok\\.com/i.test(s)).length
    })""")

def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        ctx=browser.new_context(locale="it-IT",timezone_id="Europe/Rome")
        page=ctx.new_page()
        for slug in ("reality-talent","creator-social"):
            try:
                response=page.goto(SITE+"/"+slug+"/",wait_until="domcontentloaded",timeout=40000)
                settle(page)
                REPORT["checks"][slug]={"http":response.status if response else None,
                   "cards":page.locator(".gzav-story").count()}
                r=ctx.request.get(SITE+"/wp-json/wp/v2/categories?slug="+slug+"&_fields=slug,count")
                REPORT["checks"][slug]["rest_category"]=r.json() if r.ok else {"http":r.status}
            except Exception as e:REPORT["errors"].append(slug+": "+str(e)[:200])
        ctx.close()
        for choice in ("reject","accept"):
            ctx=browser.new_context(locale="it-IT",timezone_id="Europe/Rome")
            page=ctx.new_page()
            hosts=set()
            page.on("request",lambda r:hosts.add(urlsplit(r.url).hostname) if is_social(r.url) else None)
            result={}
            REPORT["checks"][choice]=result
            try:
                res=page.goto(ARTICLE,wait_until="domcontentloaded",timeout=40000)
                settle(page)
                result["http"]=res.status if res else None
                result["before"]=state(page)
                result["before_social_hosts"]=sorted(hosts)
                result["before_tcf"]=tcf(page)
                result["choice_clicked"]=click_choice(page,choice)
                if result["choice_clicked"]:
                    settle(page)
                    hosts.clear()
                    page.goto(ARTICLE,wait_until="domcontentloaded",timeout=40000)
                    settle(page)
                    box=page.locator("section[data-gz-provider]").first
                    if box.count():box.scroll_into_view_if_needed(timeout=5000)
                    settle(page)
                    result["after"]=state(page)
                    result["after_social_hosts"]=sorted(hosts)
                    result["after_tcf"]=tcf(page)
                    pref=page.locator(".gz189-privacy-footer .iubenda-cs-preferences-link")
                    if pref.count() and pref.first.is_visible():
                        pref.first.click(timeout=5000)
                        settle(page)
                        result["reopen"]=state(page)
            except Exception as e:REPORT["errors"].append(choice+": "+str(e)[:300])
            ctx.close()
        browser.close()
    print("GENZONE_BROWSER_REPORT:",json.dumps(REPORT,ensure_ascii=False),flush=True)
    out=Path("build/genzone-consent-browser.json")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
