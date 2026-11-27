<?php
/**
 * GENZONE: editorial article polls. Aggregate counts only, no IP addresses,
 * names, email addresses or individual answers are saved.
 * Simple entertainment polls, NOT scientific surveys.
 */
if (!defined('ABSPATH')) exit;

function gzbr_poll_validate($candidate) {
    if (!is_array($candidate)) return false;
    $question = $candidate['question'] ?? null;
    $options = $candidate['options'] ?? null;
    if (!is_string($question) || strlen(trim($question)) < 12 ||
        strlen($question) > 180 || strpos($question, '<') !== false ||
        !is_array($options) || array_keys($options) !== range(0, count($options)-1) ||
        count($options) < 2 || count($options) > 4) return false;
    $clean=array();
    $unique=array();
    foreach ($options as $option) {
        if (!is_string($option) || strlen(trim($option)) < 2 ||
            strlen($option)>75 || strpos($option,'<')!==false) return false;
        $safe=sanitize_text_field($option);
        $normalized=strtolower(trim($safe));
        if (isset($unique[$normalized])) return false;
        $unique[$normalized]=true;
        $clean[]=$safe;
    }
    return array('question'=>sanitize_text_field($question),'options'=>$clean);
}

function gzbr_poll_install($post_id, $poll) {
    $valid=gzbr_poll_validate($poll);
    if ($valid===false || $post_id<1) return false;
    if (!add_post_meta($post_id,'_gzbr_poll',wp_slash(wp_json_encode($valid,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES)),true)) return false;
    foreach ($valid['options'] as $n=>$unused) {
        if (!add_post_meta($post_id,'_gzbr_poll_count_'.$n,'0',true)) return false;
    }
    return true;
}

/**
 * One existing signed pilot becomes a live poll example after plugin update.
 * The seed runs once and never overwrites an editor's saved poll or votes.
 */
function gzbr_pilot_poll_seed() {
    if (!function_exists('gzbr_allowed_site') || !gzbr_allowed_site()) return;
    if (get_post_status(61)!=='publish' ||
        get_post_meta(61,'_gzbr_editorial_release',true)!=='approved-hmac' ||
        get_post_meta(61,'_gzbr_poll',true)!=='') return;
    gzbr_poll_install(61,array(
      'question'=>'Quale aspetto di Amici 26 vuoi vedere più spesso su GENZONE?',
      'options'=>array('Backstage e foto social','Esibizioni e musica','Storie dei protagonisti')
    ));
}
add_action('init','gzbr_pilot_poll_seed',20);

function gzbr_poll_data($post_id) {
    if ($post_id<1 || get_post_status($post_id)!=='publish' ||
        get_post_meta($post_id,'_gzbr_editorial_release',true)!=='approved-hmac') return false;
    $raw=get_post_meta($post_id,'_gzbr_poll',true);
    $candidate=is_string($raw)?json_decode($raw,true):null;
    return gzbr_poll_validate($candidate);
}

function gzbr_poll_counts($post_id,$options) {
    $counts=array();
    foreach ($options as $i=>$ignored) {
        $v=get_post_meta($post_id,'_gzbr_poll_count_'.$i,true);
        $counts[]=max(0,(int)$v);
    }
    return $counts;
}

function gzbr_poll_markup($post_id,$poll) {
    static $instance=0;
    $name='gzbr-choice-'.$post_id.'-'.(++$instance);
    $out='<section class="gzbr-poll" aria-label="Sondaggio GENZONE">' .
         '<p class="gzbr-poll-kicker">SONDAGGIO DELLA COMMUNITY</p>' .
         '<h2>'.esc_html($poll['question']).'</h2>' .
         '<form class="gzbr-poll-form" data-poll-id="'.(int)$post_id.'"' .
         ' data-poll-endpoint="'.esc_url(rest_url('genzone-bridge/v1/poll-vote')).'"' .
         ' data-poll-state-endpoint="'.esc_url(rest_url('genzone-bridge/v1/poll-state')).'"' .
         ' data-poll-nonce="'.esc_attr(wp_create_nonce('gzbr_poll_'.$post_id)).'"' .
         ' data-poll-counts="'.esc_attr(wp_json_encode(gzbr_poll_counts($post_id,$poll['options']))).'">';
    foreach ($poll['options'] as $i=>$label) {
        $out.='<label class="gzbr-poll-option"><input type="radio" name="'.esc_attr($name).'" value="'.(int)$i.'" required>' .
              '<span>'.esc_html($label).'</span></label>';
    }
    return $out.'<button type="submit" class="gzbr-poll-vote">Vota</button>' .
       '<div class="gzbr-poll-feedback" role="status" aria-live="polite"></div>' .
       '<div class="gzbr-poll-results" aria-live="polite" hidden></div>' .
       '</form></section>';
}

function gzbr_poll_in_article($content) {
    if (!is_string($content) || !is_singular('post') || !in_the_loop() || !is_main_query()) return $content;
    $post=get_post();
    if (!$post || !isset($post->ID)) return $content;
    $poll=gzbr_poll_data((int)$post->ID);
    if ($poll===false || strpos($content,'class="gzbr-poll"')!==false) return $content;
    $markup=gzbr_poll_markup((int)$post->ID,$poll);
    // Place the poll after the story, before collapsed image-license details.
    // This avoids adding a visible caption or interrupting the social carousel.
    $at=strpos($content,'<details class="gzbr-photo-credits"');
    if ($at!==false) return substr_replace($content,$markup,$at,0);
    return $content.$markup;
}
add_filter('the_content','gzbr_poll_in_article',38);

/** Fresh counts and ballot nonce; bypass page caching for real percentages. */
function gzbr_poll_state(WP_REST_Request $request) {
    $id=(int)$request->get_param('post_id');
    $poll=gzbr_poll_data($id);
    if ($poll===false) return new WP_Error('gzbr_poll_unavailable','Sondaggio non disponibile.',array('status'=>404));
    nocache_headers();
    return rest_ensure_response(array(
       'ok'=>true,'post_id'=>$id,'counts'=>gzbr_poll_counts($id,$poll['options']),
       'nonce'=>wp_create_nonce('gzbr_poll_'.$id)
    ));
}

function gzbr_poll_vote(WP_REST_Request $request) {
    $data=$request->get_json_params();
    if (!is_array($data)) return new WP_Error('gzbr_poll_bad','Richiesta non valida.',array('status'=>400));
    $id=$data['post_id']??null;
    $choice=$data['choice']??null;
    $token=$data['ballot']??null;
    $nonce=$data['nonce']??null;
    if (!is_int($id) || $id<1 || !is_int($choice) ||
        !is_string($token) || !preg_match('/^[a-zA-Z0-9_-]{20,100}$/D',$token) ||
        !is_string($nonce) || !wp_verify_nonce($nonce,'gzbr_poll_'.$id)) {
        return new WP_Error('gzbr_poll_bad','Richiesta non valida.',array('status'=>400));
    }
    $poll=gzbr_poll_data($id);
    if ($poll===false || $choice<0 || $choice>=count($poll['options'])) {
        return new WP_Error('gzbr_poll_unavailable','Sondaggio non disponibile.',array('status'=>404));
    }
    // No IP, email or personal account information is stored.
    $key='gzbr_poll_ballot_'.substr(hash_hmac('sha256',$id.'|'.$token,wp_salt('auth')),0,40);
    if (get_transient($key)!==false) {
        return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'already_voted'=>true,
            'counts'=>gzbr_poll_counts($id,$poll['options'])));
    }
    // Guard repeated requests using an anonymous, short-lived token fingerprint.
    set_transient($key,1,30*DAY_IN_SECONDS);
    global $wpdb;
    $meta_key='_gzbr_poll_count_'.$choice;
    $updated=$wpdb->query($wpdb->prepare(
        "UPDATE {$wpdb->postmeta} SET meta_value = CAST(meta_value AS UNSIGNED) + 1 WHERE post_id = %d AND meta_key = %s",
        $id,$meta_key));
    if ($updated!==1) {
        delete_transient($key);
        return new WP_Error('gzbr_poll_failed','Voto non registrato.',array('status'=>503));
    }
    wp_cache_delete($id,'post_meta');
    return rest_ensure_response(array('ok'=>true,'post_id'=>$id,'already_voted'=>false,
        'counts'=>gzbr_poll_counts($id,$poll['options'])));
}
add_action('rest_api_init',static function() {
    register_rest_route('genzone-bridge/v1','/poll-state',array(
        'methods'=>'GET','permission_callback'=>'__return_true','callback'=>'gzbr_poll_state',
    ));
    register_rest_route('genzone-bridge/v1','/poll-vote',array(
        'methods'=>'POST','permission_callback'=>'__return_true','callback'=>'gzbr_poll_vote',
    ));
});

function gzbr_poll_assets() {
    if (!is_singular('post')) return;
    wp_register_style('gzbr-poll-style',false,array(),'1.0');
    wp_enqueue_style('gzbr-poll-style');
    wp_add_inline_style('gzbr-poll-style',
        '.gzbr-poll{max-width:690px;margin:2.5rem auto;padding:clamp(1rem,4vw,1.7rem);border:1px solid #9f5fc1;background:linear-gradient(130deg,#210e31,#35134e);color:#fff;border-radius:20px}'.
        '.gzbr-poll h2{font:800 clamp(1.1rem,3vw,1.55rem)/1.3 system-ui;color:#fff;margin:.5rem 0 1.1rem}'.
        '.gzbr-poll-kicker{font:800 .75rem/1.3 system-ui;letter-spacing:.1em;color:#d9ff67}'.
        '.gzbr-poll-option{display:flex;align-items:center;gap:.8rem;padding:.8rem 1rem;border:1px solid #8b71a5;border-radius:12px;margin:.65rem 0;cursor:pointer}'.
        '.gzbr-poll-option:has(input:checked){border-color:#d9ff67;background:#512460}'.
        '.gzbr-poll-option input{accent-color:#d9ff67;min-width:1rem;min-height:1rem}'.
        '.gzbr-poll-option span{font:600 .98rem/1.35 system-ui;color:#fff}'.
        '.gzbr-poll-vote{margin-top:.7rem;background:#d9ff67;color:#210e31;padding:.8rem 1.5rem;border:0;border-radius:99px;font:800 1rem system-ui;cursor:pointer}'.
        '.gzbr-poll-vote[disabled]{opacity:.5;cursor:default}'.
        '.gzbr-poll-disclaimer{font:.75rem/1.4 system-ui;opacity:.77;margin:1rem 0 0}'.
        '.gzbr-poll-result{margin:.85rem 0}.gzbr-poll-result-label{display:flex;justify-content:space-between;gap:1rem;font:700 .86rem/1.4 system-ui}'.
        '.gzbr-poll-track{background:#5a4270;height:10px;border-radius:99px;overflow:hidden;margin:.35rem 0}'.
        '.gzbr-poll-fill{background:#d9ff67;height:100%;border-radius:99px}'.
        '.gzbr-poll-feedback{font:.9rem system-ui;margin-top:.5rem}'
    );
    wp_register_script('gzbr-poll-js',false,array(),'1.1',true);
    wp_enqueue_script('gzbr-poll-js');
    $js=<<<'JS'
(function(){
 "use strict";
 function store(){
   // Storage denial must not prevent voting. Never use a global "voted" flag.
   const volatile=new Map();
   return {getItem(key){try{return window.localStorage.getItem(key)||volatile.get(key)||null}catch(e){return volatile.get(key)||null}},
           setItem(key,value){volatile.set(key,value);try{window.localStorage.setItem(key,value)}catch(e){}}};
 }
 const memory=store();
 function render(form,counts){
   const results=form.querySelector('.gzbr-poll-results');
   const labels=[...form.querySelectorAll('.gzbr-poll-option span')].map(el=>el.textContent);
   if(!results||labels.length!==counts.length)return;
   results.textContent='';
   const total=counts.reduce((a,b)=>a+Math.max(0,Number(b)||0),0);
   labels.forEach((label,i)=>{
     const n=Math.max(0,Number(counts[i])||0);
     const pct=total?Math.round(100*n/total):0;
     const item=document.createElement('div');item.className='gzbr-poll-result';
     const title=document.createElement('div');title.className='gzbr-poll-result-label';
     const name=document.createElement('span');name.textContent=label;
     const stat=document.createElement('span');stat.textContent=pct+'%';
     title.append(name,stat);
     const track=document.createElement('div');track.className='gzbr-poll-track';
     const fill=document.createElement('div');fill.className='gzbr-poll-fill';fill.style.width=pct+'%';
     track.append(fill);item.append(title,track);results.append(item);
   });
   const footer=document.createElement('p');
   footer.textContent='Voti registrati: '+total;results.append(footer);
   results.hidden=false;
   form.querySelectorAll('input[type=radio]').forEach(el=>el.disabled=true);
   const button=form.querySelector('.gzbr-poll-vote');
   if(button)button.hidden=true;
 }
 function init(){
  document.querySelectorAll('.gzbr-poll-form').forEach(form=>{
    const id=form.dataset.pollId;
    if(!/^[1-9][0-9]*$/.test(id))return;
    const prefix='gzbr-poll-v1-'+id;
    const stateUrl=new URL(form.dataset.pollStateEndpoint,location.href);
    stateUrl.searchParams.set('post_id',id);
    stateUrl.searchParams.set('_gz',String(Date.now()));
    const statePromise=fetch(stateUrl,{credentials:'same-origin',cache:'no-store'})
      .then(r=>r.ok?r.json():Promise.reject(new Error('state unavailable')))
      .then(result=>{
        if(result?.ok!==true||Number(result.post_id)!==Number(id)||!Array.isArray(result.counts)||typeof result.nonce!=='string')throw new Error('state invalid');
        form.dataset.pollCounts=JSON.stringify(result.counts);
        form.dataset.pollNonce=result.nonce;
        if(memory?.getItem(prefix+'-voted'))render(form,result.counts);
      })
      .catch(()=>{
        // Keep normal vote form, but show a problem instead of stale percentages.
        const status=form.querySelector('.gzbr-poll-feedback');
        if(memory?.getItem(prefix+'-voted')&&status)status.textContent='Risultati momentaneamente non disponibili.';
      });
    form.addEventListener('submit',async event=>{
      event.preventDefault();
      const chosen=form.querySelector('input[type=radio]:checked');
      if(!chosen)return;
      const status=form.querySelector('.gzbr-poll-feedback');
      const button=form.querySelector('.gzbr-poll-vote');
      if(button)button.disabled=true;
      if(status)status.textContent='Registro il tuo voto…';
      try{
        await statePromise;
        let token=memory?.getItem(prefix+'-token');
        if(!token){
          const bytes=new Uint8Array(24);crypto.getRandomValues(bytes);
          token=Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');
          memory?.setItem(prefix+'-token',token);
        }
        const response=await fetch(form.dataset.pollEndpoint,{
          method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({post_id:Number(id),choice:Number(chosen.value),
            nonce:form.dataset.pollNonce,ballot:token})
        });
        if(!response.ok)throw new Error('Registrazione momentaneamente non disponibile');
        const result=await response.json();
        if(result?.ok!==true||Number(result.post_id)!==Number(id)||!Array.isArray(result.counts))throw new Error('Risposta non valida');
        memory?.setItem(prefix+'-voted','1');
        if(status)status.textContent=result.already_voted?'Voto già registrato.':'Grazie, voto registrato!';
        // Refresh duplicate renderings of this poll only; every other ID stays votable.
        document.querySelectorAll('.gzbr-poll-form').forEach(other=>{
          if(other.dataset.pollId===id)render(other,result.counts);
        });
      }catch(error){
        if(status)status.textContent='Non è stato possibile registrare il voto. Riprova.';
        if(button)button.disabled=false;
      }
    });
  });
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});
 else init();
})();
JS;
    wp_add_inline_script('gzbr-poll-js',$js);
}
add_action('wp_enqueue_scripts','gzbr_poll_assets');
