'use strict';
const {chromium}=require('playwright');
const SITE='https://genzone.altervista.org';
async function check(browser,url,label,viewport){
 const page=await browser.newPage({viewport,deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message.slice(0,140)));
 try{
  const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:45000});
  await page.waitForTimeout(1700);
  // Scroll each real article module into view so lazy-loaded images have a fair chance.
  if(label.startsWith('article')){
    for(const img of await page.locator('.gz18-news-thumb img,.gz1814-continuation img').all()){
      await img.scrollIntoViewIfNeeded({timeout:8000});
      await img.evaluate(el=>Promise.race([el.decode().catch(()=>{}),new Promise(r=>setTimeout(r,4000))]));
    }
    await page.evaluate(()=>window.scrollTo(0,0));
  }
  const data=await page.evaluate(()=>{
   const visible=e=>{const x=getComputedStyle(e),r=e.getBoundingClientRect();return x.visibility!=='hidden'&&x.display!=='none'&&r.width>0&&r.height>0};
   const heads=[...document.querySelectorAll('h1,h2,h3,h4')].filter(visible).map(x=>x.innerText.trim());
   const social=[...document.querySelectorAll('.gz18-social-links')].filter(visible);
   const extras=document.querySelector('.gz18-post-extras');
   const imgs=[...document.images].filter(visible);
   const poll=document.querySelector('.gzbr-poll h2,.gz-box.gz-poll h3');
   return {
    style:!!document.querySelector('#gz18-polish-inline-css'),
    rail:!!document.querySelector('.gz18-native-social'),
    oldBar:!!document.querySelector('.gz18-follow-bar'),
    socialGroups:social.map(x=>({count:x.querySelectorAll('.gz18-social-link').length,names:[...x.querySelectorAll('.gz18-social-link')].map(y=>y.innerText.trim())})),
    extraPop:heads.filter(x=>/extra pop/i.test(x)),
    fashionHeads:heads.filter(x=>/crea il tuo look|crea la tua moda/i.test(x)),
    lookbookCount:[...document.querySelectorAll('.gz18-lookbook')].filter(visible).length,
    oldPop:heads.filter(x=>/ancora un po/i.test(x)),
    recentHeadings:heads.filter(x=>/ultime notizie/i.test(x)),
    related:extras?.querySelectorAll('.gz18-related .gz18-news-item').length||0,
    share:extras?.querySelectorAll('.gz18-share a').length||0,
    followWidgets:[...document.querySelectorAll('.gz18-follow-widget')].filter(visible).length,
    hubCards:document.querySelectorAll('.gz18-social-hub a').length,
    pollColor:poll?getComputedStyle(poll).color:null,
    pollEncodingErrors:[...document.querySelectorAll('.gzbr-poll h2,.gzbr-poll-option span,.gz-box.gz-poll h3')].map(x=>x.innerText).filter(x=>/�|u00[a-f0-9]{2}|u20[a-f0-9]{2}|Ã.|â€/.test(x)),
    menuOverflow:[...document.querySelectorAll('.gz1810-category-row')].filter(visible).map(x=>({width:x.clientWidth,scroll:x.scrollWidth,overflow:getComputedStyle(x).overflowX})),
    covers:[...document.querySelectorAll('img.wp-post-image,.pz-article-hero img,.gz1813-main-cover img,.gz1813-cover-frame img')].filter(visible).slice(0,30).map(x=>({src:x.currentSrc.slice(0,180),fit:getComputedStyle(x).objectFit,natural:x.naturalWidth,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height})),
    thumbnailChecks:[...document.querySelectorAll('.gz18-news-thumb')].filter(visible).map(el=>{const im=el.querySelector('img'),r=el.getBoundingClientRect(),ir=im?.getBoundingClientRect();return {w:r.width,h:r.height,imgWidth:ir?.width||0,imgHeight:ir?.height||0,loaded:!!im?.naturalWidth,fit:im?getComputedStyle(im).objectFit:null}}),
    tallSecondary:[...document.querySelectorAll('body.single-post img.wp-post-image:not(.gz1814-hero-image),.gz1814-continuation img,.gz18-news-thumb img')].filter(visible).map(x=>({src:x.currentSrc.slice(0,120),height:x.getBoundingClientRect().height})).filter(x=>x.height>260),
    fashionBeforePoll:(()=>{const w=document.querySelector('.pz-article-aside .gz18-lookbook'),p=document.querySelector('.pz-article-aside .gz18-sidebar-poll');return !!(w&&p&&(w.compareDocumentPosition(p)&Node.DOCUMENT_POSITION_FOLLOWING))})(),
    splitShare:!!extras?.querySelector('.gz18-share a[data-platform="Instagram"]')&&!!extras?.querySelector('.gz18-share a[data-platform="TikTok"]'),
    fashionOrder:[...document.querySelectorAll('.gz1810-category-row')].filter(visible).map(el=>[...el.querySelectorAll('a[href]')].map(a=>a.textContent.trim())),
    socialBeforePoll:(()=>{const w=document.querySelector('.pz-article-aside .gz18-follow-widget'),p=document.querySelector('.pz-article-aside .gz18-sidebar-poll');return !!(w&&p&&(w.compareDocumentPosition(p)&Node.DOCUMENT_POSITION_FOLLOWING))})(),
    width:innerWidth,docWidth:document.documentElement.scrollWidth,
    images:imgs.length,broken:imgs.filter(x=>x.complete&&x.naturalWidth===0).slice(0,5).map(x=>x.currentSrc.slice(0,120))
   };
  });
  console.log('GENZONE LIVE '+label+' '+JSON.stringify({url,status:response.status(),data,errors}));
  const repair=await page.evaluate(()=>{
    const v182=(document.querySelector('#gz18-polish-inline-css')?.textContent||'').includes('gz18-article-aside-ready');
    const aside=document.querySelector('.pz-article-aside');
    const related=document.querySelector('.gz18-post-extras .gz18-related');
    const visible=el=>{if(!el)return false;const r=el.getBoundingClientRect(),st=getComputedStyle(el);return r.width>0&&r.height>0&&st.display!=='none'&&st.visibility!=='hidden'};
    return {v182,posterRemaining:document.querySelectorAll('.pz-playful-row > a.pz-rubric-poster').length,
      promotionalCards:document.querySelectorAll('.pz-playful-row > a.pz-rubric').length,
      asideAvailable:!!aside,asideVisible:visible(aside),
      articleAsideEnhanced:!!aside?.classList.contains('gz18-article-aside-ready'),
      asideLatest:aside?.querySelectorAll('.gz18-side-news .gz18-news-item').length||0,
      asidePoll:!!aside?.querySelector('.gz18-sidebar-poll'),
      asideSocial:!!aside?.querySelector('.gz18-follow-widget'),
      relatedVisible:visible(related),
      relatedCount:related?.querySelectorAll('a.gz18-news-item').length||0};
  });
  console.log('GENZONE V18.2 OBSERVED '+label+' '+JSON.stringify(repair));
  if(repair.v182){
    if(label.startsWith('home')&&(repair.posterRemaining!==0||repair.promotionalCards!==3)){
      throw Error(label+' poster not removed cleanly: '+JSON.stringify(repair));
    }
    if(label.startsWith('article')&&(!repair.asideAvailable||!repair.asideVisible||
      !repair.articleAsideEnhanced||repair.asideLatest!==4||!repair.asidePoll||!repair.asideSocial||
      !repair.relatedVisible||repair.relatedCount!==4)){
      throw Error(label+' aside/related failed: '+JSON.stringify(repair));
    }
  }
  if(response.status()!==200)throw Error(label+' HTTP '+response.status());
  if(!data.style)throw Error(label+' missing V18 CSS');
  if(data.pollEncodingErrors.length)throw Error(label+' corrupt poll text: '+JSON.stringify(data.pollEncodingErrors));
  if(data.menuOverflow.some(x=>x.scroll>x.width+4||['scroll','auto'].includes(x.overflow)))throw Error(label+' navigation still scrolls');
  if(label.startsWith('article-amici')&&!data.covers.some(x=>x.natural>0&&x.src.includes('genzone-amici-senza-cri-cover')))throw Error(label+' real corrected cover not visible');
  if(data.covers.some(x=>x.fit==='cover'))throw Error(label+' cropped cover remains');
  if(data.docWidth>data.width+14)throw Error(label+' horizontal overflow '+data.docWidth+' > '+data.width);
  if(label.startsWith('home')){
   for(const names of data.fashionOrder){const i=names.findIndex(x=>/^trend\s*(?:&|e)\s*viral(?:i)?$/i.test(x));if(i>=0&&names[i+1]?.toLowerCase()!=='moda')throw Error(label+' Moda order incorrect: '+names.join(', '));}
   if(!data.socialGroups.some(x=>x.count===5))throw Error(label+' 5 social icons missing');
   if(!data.lookbookCount)console.warn(label+' lookbook not visible');
   if(data.extraPop.length)console.warn(label+' EXTRA POP heading remains');
  }
  if(label.startsWith('article')){
   if(data.thumbnailChecks.length<8||data.thumbnailChecks.some(x=>!x.loaded||x.h>85||x.imgHeight>85||x.imgHeight<1||x.imgWidth<1||x.fit!=='contain'))throw Error(label+' invalid or unloaded news thumbnails: '+JSON.stringify(data.thumbnailChecks));
   if(data.tallSecondary.length)throw Error(label+' disproportionate secondary images: '+JSON.stringify(data.tallSecondary));
   if(!data.socialBeforePoll)throw Error(label+' social order incorrect');
   if(!data.fashionBeforePoll||!data.splitShare)throw Error(label+' fashion placement or split share links incorrect');
   if(data.related!==4)throw Error(label+' requires 4 related, got '+data.related);
   if(data.share<3||data.followWidgets<1)throw Error(label+' sharing/follow blocks missing');
  }
  if(label.startsWith('social')&&data.hubCards<1)throw Error(label+' hub empty');
  // A successful click must actually return near the navigation, not just render an arrow.
  const back=page.locator('#gz1816-back-top');
  if(await back.count()!==1)throw Error(label+' missing unique return button');
  await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
  await page.waitForFunction(()=>document.getElementById('gz1816-back-top').hidden);
  const deep=await page.evaluate(()=>{window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'});return document.documentElement.scrollHeight-innerHeight;});
  if(deep>Math.max(320,viewport.height*.65)+10){
    await back.waitFor({state:'visible',timeout:5000});
    await back.click();
    await page.waitForFunction(()=>{
      const nav=[...document.querySelectorAll('.gz1810-category-row')].find(e=>e.getClientRects().length&&e.getBoundingClientRect().height>0);
      return scrollY<60||!!(nav&&nav.getBoundingClientRect().top>=-10&&nav.getBoundingClientRect().bottom<=innerHeight);
    },null,{timeout:5000});
  }
  await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
  await page.screenshot({path:'genzone-v18-'+label+'.png',fullPage:false,timeout:15000});
 }finally{await page.close();}
}
(async()=>{
 const b=await chromium.launch({headless:true});
 try{
  for(const [kind,v] of [['desktop',{width:1320,height:900}],['mobile',{width:390,height:844}]]){
   await check(b,SITE+'/','home-'+kind,v);
   await check(b,SITE+'/ghosting-crush-non-risponde-messaggi-cosa-fare-consigli/','article-'+kind,v);
   await check(b,SITE+'/amici-26-senza-cri-incontro-allievi-25-novembre/','article-amici-'+kind,v);
   await check(b,SITE+'/laura-pausini-io-canto-tour-2027-unipol-dome-milano-date/','article-laura-'+kind,v);
  }
  await check(b,SITE+'/social/','social-desktop',{width:1320,height:900});
 }finally{await b.close();}
})().catch(e=>{console.error('GENZONE V18 BROWSER AUDIT FAIL:',e.stack||e.message);process.exitCode=1;});
