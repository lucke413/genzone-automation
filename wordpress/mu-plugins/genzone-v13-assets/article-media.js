/* Video loads only after a reader clicks an already reviewed official link. */
(function(){
'use strict';
const init=()=>{
 document.querySelectorAll('.gzmedia-frame[data-gzmedia-embed]').forEach(box=>{
  const btn=box.querySelector('button.gzmedia-play');if(!btn||btn.dataset.ready)return;btn.dataset.ready='1';
  const load=()=>{
   let url;try{url=new URL(box.dataset.gzmediaEmbed);}catch(e){return;}
   if(url.protocol!=='https:')return;
   let target='';
   const host=url.hostname.toLowerCase();
   if(['www.youtube.com','youtube.com'].includes(host)){
     const vid=url.searchParams.get('v') || /^\/(?:shorts|live)\/([\w-]{11})\/?$/.exec(url.pathname)?.[1];
     if(vid&&/^[\w-]{11}$/.test(vid))target='https://www.youtube-nocookie.com/embed/'+vid+'?autoplay=1';
   }else if(host==='youtu.be'){
     const id=url.pathname.replace(/^\/|\/$/g,'');
     if(/^[\w-]{11}$/.test(id))target='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1';
   }else if(['vimeo.com','www.vimeo.com'].includes(host)){
     const id=url.pathname.replace(/^\/|\/$/g,'');
     if(/^\d+$/.test(id))target='https://player.vimeo.com/video/'+id+'?autoplay=1';
   }
   if(['www.instagram.com','instagram.com'].includes(host)){
     const match=/^\/(p|reel)\/([a-zA-Z0-9_-]+)\/?$/.exec(url.pathname);
     if(match){target='https://www.instagram.com/'+match[1]+'/'+match[2]+'/embed/';box.classList.add('gzmedia-portrait');}
   }
   if(['www.tiktok.com','tiktok.com'].includes(host)){
     const match=/^\/@[a-zA-Z0-9_.]+\/video\/([0-9]+)\/?$/.exec(url.pathname);
     if(match){target='https://www.tiktok.com/embed/v2/'+match[1];box.classList.add('gzmedia-portrait');}
   }
   if(!target)return;
   const iframe=document.createElement('iframe');iframe.src=target;
   iframe.title='Video ufficiale';iframe.loading='lazy';iframe.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
   iframe.referrerPolicy='strict-origin-when-cross-origin';iframe.allowFullscreen=true;
   box.replaceChildren(iframe);
  };
  // The script itself is released only by Iubenda in the Altervista suite.
  let official;try{official=new URL(box.dataset.gzmediaEmbed);}catch(e){return;}
  if(['www.instagram.com','instagram.com','www.tiktok.com','tiktok.com'].includes(official.hostname.toLowerCase()))load();
  else btn.addEventListener('click',load);
 });
};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
