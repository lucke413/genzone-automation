#!/usr/bin/env python3
"""Subject-specific second pass against Wikimedia Commons for user-approved GENZONE editorial batch.
Produces only research candidates; no image is automatically approved.
"""
import json,html,re,time
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from pathlib import Path
queries=[
"Alessandra Celentano","Lorella Cuccarini","Maria De Filippi","Claudio Santamaria",
"Ornella Muti","Luca Zingaretti","Francesco Colella","Cesare Cremonini",
"PalaPrometeo Ancona","Taylor Swift","Billie Eilish","Rita Ora",
"TikTok LIVE","TikTok Short Film Competition","makeup cosmetics",
"smartphone texting","bookshop library","Ricetto di Candelo",
"Santuario di Oropa","The Game Awards"
]
OUT=Path("build/genzone20-media-2");OUT.mkdir(parents=True,exist_ok=True)
rows=[]
for index,q in enumerate(queries):
 d={"subject":q,"candidates":[]}
 try:
  params=urlencode({'action':'query','format':'json','generator':'search','gsrnamespace':6,'gsrsearch':q,
    'gsrlimit':20,'prop':'imageinfo','iiprop':'extmetadata|mime|url','iiurlwidth':1100})
  url='https://commons.wikimedia.org/w/api.php?'+params
  with urlopen(Request(url,headers={'User-Agent':'GENZONE-EditorCommonsAudit/1.0 (licensed file research only)'}),timeout=30) as resp:
   payload=json.load(resp)
  for p in payload.get('query',{}).get('pages',{}).values():
   info=(p.get('imageinfo')or[{}])[0]
   if info.get('mime')!='image/jpeg':continue
   meta=info.get('extmetadata',{})
   lic=meta.get('LicenseShortName',{}).get('value','')
   if lic not in ('CC BY-SA 4.0','CC BY 4.0'):continue
   author=re.sub(r'<[^>]*>',' ',html.unescape(meta.get('Artist',{}).get('value','')))
   author=' '.join(author.split())
   if not author:continue
   title=p.get('title','')
   d['candidates'].append({'title':title,'credit':author[:180],'license':lic,
      'width':info.get('width'),'height':info.get('height'),
      'url':'https://commons.wikimedia.org/wiki/'+title.replace(' ','_'),
      'description':re.sub('<[^>]*>',' ',html.unescape(meta.get('ImageDescription',{}).get('value','')))[:200]})
  d['candidates']=d['candidates'][:11]
 except Exception as exc:d['error']=str(exc)[:120]
 rows.append(d)
 print(index+1,q,len(d['candidates']),d.get('error',''),flush=True)
 time.sleep(3.0)
(OUT/'files.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
with (OUT/'summary.txt').open('w',encoding='utf8') as stream:
 for row in rows:
  stream.write('\n'+row['subject']+'  '+row.get('error','')+'\n')
  for x in row['candidates'][:7]:stream.write('  '+x['title']+' | '+x['credit']+' | '+x['license']+'\n')
