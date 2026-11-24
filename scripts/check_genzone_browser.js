'use strict';
const { chromium } = require('playwright');
const url='https://genzone.altervista.org/samurai-jay-isobel-foto-coppia-battuta-maria-amici-26/';
(async ()=>{
 const browser=await chromium.launch({headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:1});
  const failed=[];
  page.on('requestfailed',r=>{if(r.url().includes('instagram.com'))failed.push(r.failure()?.errorText||'unknown');});
  await page.goto(url,{waitUntil:'domcontentloaded',timeout:45000});
  let box=page.locator('.gzbr-social-player').first();
  await box.scrollIntoViewIfNeeded();
  await page.waitForTimeout(12500);
  const output=await page.evaluate(()=>{
    const w=document.querySelector('.gzbr-social-player');
    const stage=w?.querySelector('.gzbr-social-stage');
    const img=[...document.querySelectorAll('img')].filter(i=>i.closest('article')||i.closest('main')).slice(0,8).map(i=>({alt:i.alt||'',naturalWidth:i.naturalWidth,currentSrc:i.currentSrc?.split('?')[0]?.slice(0,160)}));
    const frame=stage?.querySelector('iframe');
    return {status:document.readyState,playerFound:!!w,playerCount:document.querySelectorAll('.gzbr-social-player').length,instagramNative:!!frame,frameSrc:frame?.src||'',frameStyle:frame?.getAttribute('style')||'',frameHeight:frame?.getBoundingClientRect().height||0,stageHeight:stage?.getBoundingClientRect().height||0,frameComputedHeight:frame?getComputedStyle(frame).height:'',stageText:(stage?.innerText||'').slice(0,260),legacyClickButton:!!document.querySelector('.gzbr-social-activate'),legacyPhotoHeading:[...document.querySelectorAll('h2')].some(x=>x.textContent.includes('Crediti fotografici')),images:img};
  });
  console.log('BROWSER LIVE:',JSON.stringify(output));
  console.log('INSTAGRAM REQUEST FAILURES:',JSON.stringify(failed.slice(0,8)));
  const instagramFrames=page.frames().filter(f=>f.url().includes('instagram.com'));
  console.log('INSTAGRAM IFRAMES:',instagramFrames.length);
  for(const frame of instagramFrames.slice(0,2)){
    try{
      const body=await frame.locator('body').innerText({timeout:4000});
      const pictures=await frame.locator('img').count();
      const height=await frame.evaluate(()=>({bodyHeight:document.body?.scrollHeight,documentHeight:document.documentElement?.scrollHeight}));
      console.log('INSTAGRAM FRAME CONTENT:',JSON.stringify({images:pictures,height:height,text:body.slice(0,220)}));
    }catch(e){console.log('INSTAGRAM FRAME CHECK:',e.name);}
  }
  if(process.env.DRY_RUN_CSS==='1'){
    await page.addStyleTag({content:'.gzbr-social-player[data-gz-provider="instagram"][data-gz-kind="p"] .gzbr-social-stage iframe,.gzbr-social-player[data-gz-provider="instagram"] .gzbr-social-stage iframe{height:clamp(760px,106vw,860px)!important;min-height:clamp(760px,106vw,860px)!important;max-height:none!important}'});
    await page.waitForTimeout(600);
    const fittedHeight=await box.locator('iframe').evaluate(el=>el.getBoundingClientRect().height);
    const contentHeight=await instagramFrames[0].evaluate(()=>document.documentElement.scrollHeight);
    console.log('RESPONSIVE CSS DRY RUN:',JSON.stringify({fittedHeight,contentHeight,fullImageVisible:fittedHeight>=contentHeight}));
    if(fittedHeight < contentHeight)throw Error('Carousel still clipped after responsive CSS adjustment');
  }
  await page.screenshot({path:'genzone-social-live-browser.png',fullPage:false});
  if(!output.playerFound||output.legacyClickButton)throw Error('Instagram player missing or click required');
  if(!output.instagramNative)throw Error('Instagram did not render native iframe in actual browser');
 } finally {await browser.close();}
})().catch(e=>{console.error('BROWSER CHECK FAILED:',e.message);process.exit(1);});
