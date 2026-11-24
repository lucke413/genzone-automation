"""Audit all 20 authorized public pages after publication, no remote writes."""
import json, re, time, sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pathlib import Path

SLUGS = [
  "cesare-cremonini-amatour-palco-centrale-ancona-video-24-novembre-2026",
  "nintendo-switch-2-giochi-novembre-2026-pikmin-zelda-metaphor",
  "playstation-plus-catalogo-novembre-2026-death-stranding-2",
  "booktok-2026-fourth-wing-primo-bestseller-europeo-libro-classifica",
  "pinterest-beauty-trend-report-2026-makeup-frost-blush-copper",
  "cyberbullismo-chat-2026-segnali-come-aiutare-un-amico",
  "moda-inverno-2026-2027-abito-maglia-cappotto-cozy-look",
  "tiktok-ai-2026-riconoscere-video-generati-intelligenza-artificiale",
  "regali-natale-2026-idee-personali-budget-esperienze",
  "netflix-dicembre-2026-il-capo-perfetto-campioni-date-trailer",
  "elodie-amici-ricordo-social-due-album-2027-tappe-tour",
  "sanremo-giovani-2026-sei-finalisti-sara-sanremo-11-dicembre",
  "game-awards-2026-gta-6-otto-nomination-come-votare",
  "laura-pausini-io-canto-tour-2027-unipol-dome-milano-date",
  "grande-fratello-vip-2026-valeria-marini-eliminata-televoto",
  "spotify-wrapped-2026-come-preparare-profilo-escludere-brani-playlist",
  "tiktok-live-fest-2026-creator-competition-finale-tokyo-2027",
  "biglietti-concerti-truffe-social-2026-quiz-controlli-acquisto",
  "rita-ora-compleanno-26-novembre-2026-36-anni-carriera",
  "ghosting-crush-non-risponde-messaggi-cosa-fare-consigli"
]
BASE='https://genzone.altervista.org/'
assert len(SLUGS)==20 and len(set(SLUGS))==20
reports=[]
for index,slug in enumerate(SLUGS,1):
    url=BASE+slug+'/'
    try:
        req=Request(url,headers={'User-Agent':'GENZONE-EditorialPublicQA/1.0 (review public magazine only)','Accept':'text/html'})
        with urlopen(req,timeout=25) as res:
            status=res.status
            html=res.read(1000000).decode('utf-8','replace')
        main=(re.search(r'<main\\b[\\s\\S]*?</main>',html,re.I) or [html])[0]
        poll='<form class="gzbr-poll-form"' in html
        heading=bool(re.search(r'<h1\\b',html,re.I))
        attributed='aria-label="Autore, origine e licenza delle fotografie"' in html
        old_heading='<h2>Crediti fotografici</h2>' in html
        captions=bool(re.search(r'<figcaption\\b',main,re.I))
        images=len(re.findall(r'<img\\b',main,re.I))
        entry={'n':index,'slug':slug,'url':url,'status':status,'h1':heading,'poll':poll,'credits_icon':attributed,
               'old_photo_heading':old_heading,'visible_figcaption':captions,'main_images':images}
        failed=[k for k,v in [('http',status!=200),('h1',not heading),('poll',not poll),
           ('credits_icon',not attributed),('photo_heading',old_heading),('figure_caption',captions),
           ('images',images<1)] if v]
        entry['failures']=failed
        print(f'{index:02d}/20 {"PASS" if not failed else "FAIL"} {slug}: '+json.dumps(entry,ensure_ascii=False))
    except Exception as e:
        entry={'n':index,'slug':slug,'url':url,'failures':[type(e).__name__],'error':str(e)[:150]}
        print(f'{index:02d}/20 ERROR {slug}: {type(e).__name__}:{e}')
    reports.append(entry)
    time.sleep(.1)
Path('build').mkdir(exist_ok=True)
Path('build/20-online-audit.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
passed=sum(not x.get('failures') for x in reports)
print('GENZONE 20 LIVE AUDIT:',passed,'PASS,',20-passed,'FAIL')
if passed !=20:sys.exit(1)
