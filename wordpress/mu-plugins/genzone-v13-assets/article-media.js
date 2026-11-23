/* Video loads only after a reader clicks an already reviewed official link. */
(function(){
'use strict';
const init=()=>{
 document.querySelectorAll('.gzmedia-frame[data-gzmedia-embed]').forEach(box=>{
  const btn=box.querySelector('button');if(!btn||btn.dataset.ready)return;btn.dataset.ready='1';
  btn.addEventListener('click',()=>{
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
   if(!target)return;
   const iframe=document.createElement('iframe');iframe.src=target;
   iframe.title='Video ufficiale';iframe.loading='lazy';iframe.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
   iframe.referrerPolicy='strict-origin-when-cross-origin';iframe.allowFullscreen=true;
   box.replaceChildren(iframe);
  });
 });
};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
