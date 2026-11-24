'use strict';
const {chromium}=require('playwright');
const articles=[
 'nintendo-switch-2-tour-inverno-2026-tappe-gratuite',
 'playstation-plus-novembre-2026-giochi-catalogo'
];
(async()=>{
 const browser=await chromium.launch({headless:true});
 let failed=[];
 try {
  for(const slug of articles){
   for(const [label,width,height] of [['desktop',1280,880],['mobile',390,844]]){
    const page=await browser.newPage({viewport:{width,height}});
    try{
     await page.goto('https://genzone.altervista.org/'+slug+'/',{waitUntil:'domcontentloaded',timeout:45000});
     await page.waitForTimeout(1500);
     const result=await page.evaluate(async()=>{
      const root=document.querySelector('main,article,.entry-content')||document.body;
      const storyImages=[...document.querySelectorAll('img')].filter(i=>i.currentSrc?.includes('/wp-content/uploads/')&&i.getAttribute('alt')).map(i=>({alt:i.alt,src:i.currentSrc,loaded:i.naturalWidth>0}));
      const form=document.querySelector('.gzbr-poll-form');
      let server={};
      if(form){const r=await fetch(form.dataset.pollStateEndpoint+'?post_id='+form.dataset.pollId,{cache:'no-store'});server={status:r.status,...await r.json()}}
      return {title:document.title,images:storyImages,visibleCaptions:[...document.querySelectorAll('figcaption')].map(e=>e.innerText.trim()).filter(Boolean),
       licensedPhoto:!!document.querySelector('.genzone-licensed-photo'),
       creditIcon:!!document.querySelector('summary[aria-label="Autore, origine e licenza delle fotografie"]'),
       poll:!!form,options:form?.querySelectorAll('input[type=radio]').length||0,
       server,bodyLength:root.innerText.length,screenWidth:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth+6};
     });
     console.log('NEW STORY '+slug+' '+label+': '+JSON.stringify(result));
     if(!result.poll||result.options<2||!result.server.ok)throw new Error(slug+': poll not working');
     if(result.images.filter(i=>i.loaded).length<2||!result.licensedPhoto)throw new Error(slug+': authentic image(s) missing');
     if(result.visibleCaptions.length||!result.creditIcon)throw new Error(slug+': credits not hidden correctly');
     if(result.bodyLength<1500||result.overflow)throw new Error(slug+': article too short or layout overflows');
     console.log('ARTICLE PASS:',slug,label);
    }finally{await page.close()}
   }
  }
 }finally{await browser.close()}
 if(failed.length)throw new Error(failed.join(', '));
})().catch(e=>{console.error('ARTICLE LIVE CHECK FAILED:',e.message);process.exitCode=1});
