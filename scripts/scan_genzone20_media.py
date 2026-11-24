#!/usr/bin/env python3
"""Read-only Wikimedia Commons candidate scan for exact GENZONE subjects.
This is research; a result is NOT permission to publish until a human verifies
the file subject and the license at the file's official Commons page.
"""
from __future__ import annotations
import json,html,re,time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'editorial/research/2026-11-24-venti-candidati-verifiche.json'
OUT=ROOT/'build/genzone20-media'
OVERRIDES=[
"Alessandra Celentano", "Grande Fratello", "Federica Morello", "Demet Özdemir",
"Christian De Sica", "Luca Zingaretti", "Alessandro Gassmann", "Spotify", "Olivia Rodrigo",
"Cesare Cremonini", "TikTok", "TikTok LIVE", "Nintendo Switch 2", "PlayStation 5",
"Pinterest", "winter fashion", "winter fashion", "Rebecca Yarros", "cyberbullying", "The Game Awards"
]
def stripped(s):
 s=re.sub(r'<[^>]*>',' ',html.unescape(s or ''))
 return ' '.join(s.split())[:170]
def get(q):
 params={'action':'query','format':'json','generator':'search','gsrnamespace':6,'gsrsearch':q,
   'gsrlimit':18,'prop':'imageinfo','iiprop':'extmetadata|url|mime|size','iiurlwidth':1200}
 url='https://commons.wikimedia.org/w/api.php?'+urlencode(params)
 req=Request(url,headers={'User-Agent':'GENZONE-SourceResearch/1.0 (editorial quality; no rehost)'})
 with urlopen(req,timeout=25) as r:return json.load(r)
def main():
 batch=json.loads(DOC.read_text(encoding='utf8'))['candidates'];results=[]
 for idx,article in enumerate(batch):
  subject=OVERRIDES[idx]
  result={'n':idx+1,'subject':subject,'category':article['category_slug'],'candidate':article['provisional_title'],'licensed_file_candidates':[]}
  try:
   raw=get(subject)
   pages=list(raw.get('query',{}).get('pages',{}).values())
   for page in pages:
    info=(page.get('imageinfo') or [None])[0]
    if not info or info.get('mime')!='image/jpeg':continue
    m=info.get('extmetadata') or {}
    license=m.get('LicenseShortName',{}).get('value','')
    if license not in ('CC BY-SA 4.0','CC BY 4.0'):continue
    title=page.get('title','');artist=stripped(m.get('Artist',{}).get('value',''))
    if not artist:continue
    result['licensed_file_candidates'].append({
      'title':title,'artist':artist,'license':license,
      'url':'https://commons.wikimedia.org/wiki/'+title.replace(' ','_'),
      'width':info.get('width'),'height':info.get('height'),
      'thumb':info.get('thumburl',''),'description':stripped(m.get('ImageDescription',{}).get('value',''))[:120]
    })
   result['licensed_file_candidates']=result['licensed_file_candidates'][:10]
  except Exception as e: result['error']=str(e)[:190]
  print(idx+1,subject,'CC files',len(result['licensed_file_candidates']),'error',result.get('error',''))
  results.append(result)
  time.sleep(.15)
 OUT.mkdir(parents=True,exist_ok=True)
 (OUT/'commons-licensing-candidates.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
 with (OUT/'report.txt').open('w',encoding='utf8') as f:
  for r in results:
   f.write(f"\\n#{r['n']} {r['subject']} [{r['category']}] {r.get('error','')}\\n")
   for x in r['licensed_file_candidates'][:5]:f.write(f"  {x['title']} | {x['artist']} | {x['license']}\\n")
if __name__=='__main__':main()
