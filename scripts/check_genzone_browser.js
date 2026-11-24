'use strict';
const { chromium } = require('playwright');
const url='https://genzone.altervista.org/samurai-jay-isobel-foto-coppia-battuta-maria-amici-26/';
async function check(browser,label,viewport) {
  const page=await browser.newPage({viewport,deviceScaleFactor:1});
  try {
    const failed=[];
    page.on('requestfailed',r=>{if(r.url().includes('instagram.com'))failed.push(r.failure()?.errorText||'unknown')});
    await page.goto(url,{waitUntil:'domcontentloaded',timeout:45000});
    const social=page.locator('.gzbr-social-player').first();
    await social.waitFor({state:'visible',timeout:15000});
    await social.scrollIntoViewIfNeeded();
    await page.waitForTimeout(7000);
    const frame=social.locator('iframe').first();
    await frame.waitFor({state:'attached',timeout:15000});
    await page.waitForTimeout(1500);
    const stage=await page.evaluate(()=>{
      const players=[...document.querySelectorAll('.gzbr-social-player')];
      const p=players[0];
      const frame=p?.querySelector('iframe');
      const article=document.querySelector('.entry-content,.post-content,article,.single-post');
      const featured=article?.querySelector('img.wp-post-image,.post-thumbnail img,.featured-image img');
      const body=document.body.innerText;
      const headline=document.querySelector('.gzbr-social-hero-headline');
      const hero=p?.closest('.gzbr-social-hero');
      const firstParagraph=article?.querySelector('p');
      return {
        count:players.length,
        hero:!!hero,
        heroLabel:headline?.textContent||'',
        kind:p?.dataset.gzKind||'',
        src:frame?.src||'',
        iframeHeight:frame?.getBoundingClientRect().height||0,
        iframeWidth:frame?.getBoundingClientRect().width||0,
        playerWidth:p?.getBoundingClientRect().width||0,
        oldClick:!!document.querySelector('.gzbr-social-activate'),
        oldCredits:body.includes('Crediti fotografici'),
        attributionIcon:!!document.querySelector('summary[aria-label="Autore, origine e licenza delle fotografie"]'),
        updatedMediaText:body.includes('Le immagini autentiche della coppia sono nel post Instagram originale'),
        descriptionOfArchive:body.includes('fotografie di repertorio'),
        hasArchivedImage:!!document.querySelector('img[alt*="Samurai Jay"],img[alt*="Sanremo"]'),
        heroTop:hero?.getBoundingClientRect().top,
        firstParagraphTop:firstParagraph?.getBoundingClientRect().top,
        featuredImage:featured?.getAttribute('src')||''
      };
    });
    const poll = await page.evaluate(async () => {
      const f = document.querySelector('.gzbr-poll-form');
      if(!f)return {visible:false};
      const stateUrl=f.dataset.pollStateEndpoint;
      const url=stateUrl+'?post_id='+encodeURIComponent(f.dataset.pollId);
      try {
        const resp=await fetch(url,{cache:'no-store'});
        const data=await resp.json();
        return {visible:true,question:document.querySelector('.gzbr-poll h2')?.textContent||'',options:f.querySelectorAll('input[type=radio]').length,status:resp.status,ok:data.ok===true,counts:data.counts,nonceAvailable:typeof data.nonce==='string'};
      }catch(e){return {visible:true,error:e.message}}
    });
    console.log('LIVE POLL '+label+': '+JSON.stringify(poll));
    if(!poll.visible || !poll.ok || !poll.nonceAvailable || poll.options<2)throw Error(label+': installed first-party poll unavailable');
    const iframeObj=page.frames().find(f=>f.url().includes('instagram.com')&&f.url().includes('/embed/'));
    if(!iframeObj)throw new Error(label+': official Instagram frame not loaded');
    const inner=await iframeObj.evaluate(()=>({
      scrollHeight:document.documentElement.scrollHeight,
      photoCount:[...document.images].filter(i=>i.naturalWidth>0).length,
      text:document.body.innerText.slice(0,210)
    }));
    const result={label,viewport,stage,instagram:inner,requestFailures:failed.slice(0,5)};
    console.log('LIVE INSTAGRAM '+label+': '+JSON.stringify(result));
    await social.screenshot({path:'genzone-social-'+label+'.png',timeout:20000});
    if(stage.count!==1)throw new Error(label+': duplicate or missing Instagram players');
    if(!stage.hero)throw new Error(label+': original Instagram carousel is not promoted to lead visual');
    if(stage.oldClick||stage.oldCredits)throw new Error(label+': obsolete UI still displayed');
    if(!stage.attributionIcon||!stage.updatedMediaText||!stage.descriptionOfArchive)throw new Error(label+': article attribution or editorial explanation incomplete');
    if(!stage.src.includes('/p/DgC3NffiKGN/embed'))throw new Error(label+': wrong Instagram post');
    if(inner.photoCount<1)throw new Error(label+': Instagram post images did not load');
    if(stage.iframeHeight+8<inner.scrollHeight)throw new Error(label+': Instagram content clipped ('+stage.iframeHeight+'px vs '+inner.scrollHeight+'px)');
    if(stage.iframeWidth>viewport.width+5)throw new Error(label+': Instagram frame overflows mobile viewport');
    console.log('LIVE PASS '+label+': true image loaded, complete embed, no duplicates, editorial text and credits correct');
  }finally{await page.close()}
}
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  await check(browser,'desktop',{width:1280,height:900});
  await check(browser,'mobile',{width:390,height:844});
 } finally {await browser.close()}
})().catch(e=>{console.error('LIVE BROWSER CHECK FAILED:',e.message);process.exitCode=1});
