<?php
/**
 * Plugin Name: GENZONE local interactions
 * Description: Real anonymous polls and honest Instagram/TikTok showcase widgets, no provider credentials.
 * Version: 0.1.0
 */
if (!defined('ABSPATH')) { exit; }

/** Whitelist questions; never create invented votes. */
function genzone_local_polls() {
    return array(
        'battle_music' => array(
            'question' => 'La tua sfida pop: quale esperienza musicale scegli?',
            'options' => array('Concerto dal vivo', 'Festival musicale', 'Playlist con amici', 'Sessione acustica'),
        ),
        'battle_screen' => array(
            'question' => 'La sfida di oggi: cosa guardi volentieri?',
            'options' => array('Reality show', 'Serie TV', 'Talent musicale', 'Interviste ai VIP'),
        ),
        'battle_pop' => array(
            'question' => 'Quale mondo pop ti rappresenta?',
            'options' => array('Musica', 'Cinema e serie', 'Creator e social', 'Moda e stile'),
        ),
        'magazine' => array(
            'question' => 'Che cosa vuoi vedere di più su GENZONE?',
            'options' => array('Gossip e coppie VIP', 'Video e Reel originali', 'Quiz e sondaggi', 'Guide e consigli'),
        ),
        'serie' => array(
            'question' => 'Come scegli la prossima serie da guardare?',
            'options' => array('Il trailer ufficiale', 'La trama', 'Il cast', 'I consigli degli amici'),
        ),
        'gaming' => array(
            'question' => 'Che cosa segui di più ai Game Awards?',
            'options' => array('I premi ai giochi', 'I nuovi trailer', 'La musica', 'Le sorprese dal palco'),
        ),
        'beauty' => array(
            'question' => 'Quale idea beauty vorresti provare?',
            'options' => array('Riflessi metallici', 'Colori ciliegia', 'Make-up leggero', 'Nail art'),
        ),
    );
}

function genzone_local_counts($id) {
    $data = genzone_local_polls();
    if (!isset($data[$id])) { return array(); }
    $size = count($data[$id]['options']);
    $saved = get_option('genzone_poll_local_' . $id, array());
    if (!is_array($saved)) { $saved = array(); }
    return array_map(
        static function ($i) use ($saved) { return max(0, (int) ($saved[$i] ?? 0)); },
        range(0, $size - 1)
    );
}

function genzone_local_style() {
    static $done = false;
    if ($done) { return ''; }
    $done = true;
    return '<style>
    .gz-box{background:linear-gradient(135deg,#1e1032,#3e1354);border:1px solid #a14ada;color:#fff;padding:22px;border-radius:20px;box-shadow:0 10px 30px #17102028;margin:24px 0;font:inherit}
    .gz-box h3{color:#fff;font-size:clamp(1.2rem,3vw,1.65rem);line-height:1.3;margin:0 0 12px}
    .gz-box p{color:#ebe2f4}.gz-label{font-size:.77rem;letter-spacing:.12em;text-transform:uppercase;font-weight:800;color:#d9fa64!important;margin:0 0 9px!important}
    .gz-choice{display:flex;gap:12px;align-items:center;border:1px solid #85669c;border-radius:12px;padding:12px 14px;margin:8px 0;cursor:pointer;background:#ffffff0b;transition:border-color .15s,background .15s}
    .gz-choice:hover,.gz-choice:has(input:checked){border-color:#d7fa62;background:#d7fa621a}.gz-choice input{accent-color:#d7fa62;width:18px;height:18px}
    .gz-choice span{color:#fff!important}.gz-vote{background:#d7fa62;color:#261238!important;border:0;border-radius:24px;padding:12px 25px;font-weight:800;font-size:1rem;cursor:pointer;margin-top:10px}.gz-vote:disabled{opacity:.6;cursor:not-allowed}
    .gz-msg{margin-top:10px;color:#f6daec!important;font-size:.9rem;min-height:18px}.gz-result{margin-top:10px}.gz-result-line{display:flex;justify-content:space-between;gap:12px;font-size:.85rem;margin:12px 0 3px}
    .gz-bar{height:10px;background:#ffffff30;border-radius:20px;overflow:hidden}.gz-bar>span{display:block;height:100%;background:linear-gradient(90deg,#fb4fb7,#d7fa62);border-radius:20px;transition:width .35s}
    .gz-social-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:13px;margin:16px 0}.gz-social-card{border:1px solid #9c73af;border-radius:18px;padding:18px;background:#ffffff0b;min-height:135px}
    .gz-social-card h4{color:#fff;font-size:1.22rem;margin:0 0 8px}.gz-social-card p{margin:0 0 6px;color:#ece0f5;font-size:.92rem}
    .gz-social-state{font-size:.76rem;font-weight:800;display:inline-block;border-radius:99px;background:#ffffff25;color:#fff;padding:4px 10px}
    </style>';
}

function genzone_poll_shortcode($atts) {
    $atts = shortcode_atts(array('id'=>'magazine'), $atts, 'genzone_poll');
    $id = sanitize_key($atts['id']);
    $polls = genzone_local_polls();
    if (!isset($polls[$id])) { return ''; }
    $GLOBALS['genzone_has_polls'] = true;
    $data = $polls[$id];
    $nonce = wp_create_nonce('genzone_poll_local_' . $id);
    $html = genzone_local_style() .
      '<section class="gz-box gz-poll" data-gz-poll="'.esc_attr($id).'" data-nonce="'.esc_attr($nonce).'">' .
      '<p class="gz-label">SONDAGGIO GENZONE</p><h3>'.esc_html($data['question']).'</h3>' .
      '<div class="gz-choices" role="group" aria-label="'.esc_attr($data['question']).'">';
    foreach ($data['options'] as $i=>$option) {
        $html .= '<label class="gz-choice"><input type="radio" name="gz-'.esc_attr($id).'" value="'.(int)$i.'"><span>'.esc_html($option).'</span></label>';
    }
    $html .= '</div><button type="button" class="gz-vote">Vota</button>' .
       '<p class="gz-msg" role="status" aria-live="polite"></p><div class="gz-results" hidden></div>' .
       '<p style="font-size:.76rem;margin-top:18px;color:#e8d5f4">Sondaggio GENZONE: una scelta per browser per 90 giorni. I risultati mostrano soltanto voti realmente registrati; nessun account richiesto.</p></section>';
    return $html;
}
add_shortcode('genzone_poll','genzone_poll_shortcode');

function genzone_social_shortcode() {
    return genzone_local_style() .
       '<section class="gz-box gz-social"><p class="gz-label">SEGUICI SUI SOCIAL</p>' .
       '<h3>La community GENZONE sta arrivando</h3>' .
       '<div class="gz-social-grid">' .
       '<article class="gz-social-card"><h4>◎ Instagram</h4><p>Foto, Stories, gossip e backstage.</p><span class="gz-social-state">Account non collegato</span></article>' .
       '<article class="gz-social-card"><h4>♪ TikTok</h4><p>Reel, trend, video brevi e sfide.</p><span class="gz-social-state">Account non collegato</span></article>' .
       '</div><p style="font-size:.8rem;margin:8px 0 0">Nessun follower o profilo inventato. I post reali negli articoli aprono il loro permalink ufficiale.</p></section>';
}
add_shortcode('genzone_social','genzone_social_shortcode');

function genzone_local_vote_ajax() {
    $id = isset($_POST['poll']) ? sanitize_key(wp_unslash($_POST['poll'])) : '';
    $polls = genzone_local_polls();
    if (!isset($polls[$id]) ||
        !check_ajax_referer('genzone_poll_local_'.$id,'nonce',false)) {
        wp_send_json_error(array('message'=>'Richiesta non valida.'),400);
    }
    $raw = isset($_POST['choice']) ? wp_unslash($_POST['choice']) : null;
    if (!is_scalar($raw) || !ctype_digit((string)$raw)) {
        wp_send_json_error(array('message'=>'Seleziona una risposta.'),400);
    }
    $idx=(int)$raw;
    if ($idx<0 || $idx >= count($polls[$id]['options'])) {
        wp_send_json_error(array('message'=>'Opzione non valida.'),400);
    }
    $cookie='gz_vote_local_'.$id;
    $counts=genzone_local_counts($id);
    if (!empty($_COOKIE[$cookie])) {
        wp_send_json_success(array('already_voted'=>true,'counts'=>$counts,
                                  'total'=>array_sum($counts)));
    }
    $counts[$idx] += 1;
    update_option('genzone_poll_local_'.$id,$counts,false);
    setcookie($cookie,'1',array('expires'=>time()+90*DAY_IN_SECONDS,'path'=>'/',
                               'secure'=>is_ssl(),'httponly'=>true,'samesite'=>'Lax'));
    wp_send_json_success(array('already_voted'=>false,'counts'=>$counts,
                              'total'=>array_sum($counts)));
}
add_action('wp_ajax_genzone_poll_local','genzone_local_vote_ajax');
add_action('wp_ajax_nopriv_genzone_poll_local','genzone_local_vote_ajax');

function genzone_local_poll_script() {
    if (empty($GLOBALS['genzone_has_polls'])) { return; }
    $url=wp_json_encode(admin_url('admin-ajax.php'));
    echo '<script>(function(){
      const ajax='.$url.';
      document.querySelectorAll(".gz-poll").forEach(box=>{
        const vote=box.querySelector(".gz-vote"),msg=box.querySelector(".gz-msg");
        vote.addEventListener("click",async()=>{
          const selection=box.querySelector("input[type=radio]:checked");
          if(!selection){msg.textContent="Seleziona una risposta.";return;}
          vote.disabled=true;msg.textContent="Registrazione del voto…";
          const body=new URLSearchParams({action:"genzone_poll_local",poll:box.dataset.gzPoll,
                    nonce:box.dataset.nonce,choice:selection.value});
          try{
            const response=await fetch(ajax,{method:"POST",body,credentials:"same-origin"});
            const data=await response.json();
            if(!response.ok||!data.success)throw Error(data.data?.message||"Voto non riuscito.");
            const total=data.data.total||0,counts=data.data.counts||[];
            const result=box.querySelector(".gz-results");
            result.textContent="";
            box.querySelectorAll(".gz-choice span").forEach((label,i)=>{
              const n=counts[i]||0,pct=total?Math.round(n*100/total):0;
              const row=document.createElement("div");row.className="gz-result";
              const line=document.createElement("div");line.className="gz-result-line";
              const title=document.createElement("span");title.textContent=label.textContent;
              const amount=document.createElement("strong");amount.textContent=pct+"%";
              line.append(title,amount);
              const bar=document.createElement("div");bar.className="gz-bar";
              const fill=document.createElement("span");fill.style.width=pct+"%";bar.append(fill);
              row.append(line,bar);result.append(row);
            });
            result.hidden=false;box.querySelector(".gz-choices").hidden=true;
            vote.hidden=true;msg.textContent=(data.data.already_voted?"Voto già registrato. ":"Grazie per aver votato! ") +
              total+" voti totali.";
          }catch(err){msg.textContent=err.message||"Errore.";vote.disabled=false;}
        });
      });
    })();</script>';
}
add_action('wp_footer','genzone_local_poll_script',90);
