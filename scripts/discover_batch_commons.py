#!/usr/bin/env python3
"""Research-only Commons search. Outputs candidates, NEVER approves media or publishes."""
import json, time, html, re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
ROOT=Path(__file__).resolve().parents[1]
doc=json.loads((ROOT/"editorial/research/2026-11-24-venti-candidati-verifiche.json").read_text())
queries=[
"Ilary Blasi","Federica Morello", "Demet Özdemir",
"Christian De Sica","Claudio Santamaria","Luca Zingaretti",
"Alessandro Gassmann","Spotify","Olivia Rodrigo","Cesare Cremonini",
"TikTok","TikTok LIVE","Nintendo Switch","PlayStation",
"makeup woman","winter fashion wool","winter fashion","Rebecca Yarros",
"cyberbullying","Game Awards"
]
assert len(queries)==20 and len(doc["candidates"])==20
out=[]
for i,(item,query) in enumerate(zip(doc["candidates"],queries),1):
    try:
        args=dict(action="query",format="json",generator="search",gsrsearch='filetype:bitmap '+query,
          gsrnamespace=6,gsrlimit=15,prop="imageinfo",iiprop="mime|url|extmetadata|size",iiurlwidth=600)
        url="https://commons.wikimedia.org/w/api.php?"+urlencode(args)
        with urlopen(Request(url,headers={"User-Agent":"GENZONEEditorial/1.0 (contact: site admin at genzone.altervista.org)","Accept":"application/json"}),timeout=18) as response:
            data=json.load(response)
        candidates=[]
        for page in data.get("query",{}).get("pages",{}).values():
            info=(page.get("imageinfo") or [None])[0]
            if not info or info.get("mime")!="image/jpeg":continue
            meta=info.get("extmetadata") or {}
            field=lambda name: re.sub('<[^>]+>',' ',html.unescape((meta.get(name) or {}).get("value",""))).strip()
            lic=field("LicenseShortName")
            if lic not in ("CC BY-SA 4.0","CC BY 4.0"):continue
            artist=field("Artist")
            if not artist:continue
            candidates.append(dict(title=page["title"],license=lic,credit=artist[:180],
             url=info.get("thumburl") or info.get("url"),description=field("ImageDescription")[:180]))
        candidates.sort(key=lambda c:0 if query.lower().replace(" ","_") in c["title"].lower() else 1)
        result=dict(ordinal=i,topic=item["provisional_title"],search=query,results=candidates[:8])
        print(f'{i:02d} {query}: {len(candidates)} usable-licensed candidates')
        for c in candidates[:4]:print("  PHOTO",c["title"],"|",c["license"],"|",c["credit"][:50])
    except Exception as e:
        result=dict(ordinal=i,topic=item["provisional_title"],search=query,error=type(e).__name__+":"+str(e)[:180],results=[])
        print(f'{i:02d} {query}: ERROR {result["error"]}')
    out.append(result)
    time.sleep(.4)
Path("build/research").mkdir(parents=True,exist_ok=True)
Path("build/research/commons-photo-candidates.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print("TOTAL licensed photo candidates:",sum(len(x["results"]) for x in out))
