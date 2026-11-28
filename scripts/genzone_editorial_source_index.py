"""Build the archive source index only from approved dossiers, never guess sources."""
import hashlib,html,json,re
from pathlib import Path
from genzone_publish_pilot import validate_pilot

def plain(text):
    return " ".join(html.unescape(re.sub(r"<[^>]*>","",text.replace("**","").replace("==",""))).split())

def fingerprint(sections):
    blocks=[]
    for s in sections:
        if s["type"] not in ("paragraph","h2","h3"):raise ValueError("unsupported block")
        blocks.append(("p" if s["type"]=="paragraph" else s["type"])+":"+plain(s["text"]))
    return hashlib.sha256("\n".join(blocks).encode()).hexdigest()

def collect(root=Path("editorial/pilot")):
    rows={};conflicts=set()
    for path in sorted(root.rglob("*.json")):
        try:
            d=json.loads(path.read_text(encoding="utf-8"))
            validate_pilot(d)
            sources=d["sources"]
            if len(sources)>12 or any(not isinstance(s.get("name"),str) or not s["name"].strip() for s in sources):continue
            row={"fingerprint":fingerprint(d["sections"]),"sources":[{"name":s["name"],"url":s["url"]} for s in sources]}
            slug=d["slug"]
            if slug in rows and row!=rows[slug]:conflicts.add(slug)
            rows[slug]=row
        except (ValueError,TypeError,KeyError,AttributeError,OSError):continue
    return {slug:row for slug,row in rows.items() if slug not in conflicts}

def php_string(value):
    return "'"+value.replace("\\","\\\\").replace("'","\\'")+"'"

def php_value(value):
    if isinstance(value,str):return php_string(value)
    if isinstance(value,list):return "array("+",".join(php_value(x) for x in value)+")"
    if isinstance(value,dict):return "array("+",".join(php_string(k)+"=>"+php_value(v) for k,v in value.items())+")"
    raise TypeError("invalid index value")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    rows=collect()
    historical=collect(Path("editorial/archive-approved"))
    for slug,entry in historical.items():
        if slug in rows and rows[slug]!=entry:
            del rows[slug]
        else:
            rows[slug]=entry
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("<?php\nif (!defined('ABSPATH')) exit;\nreturn "+php_value(rows)+";\n",encoding="utf-8")
    print("Approved unambiguous archive source records:",len(rows))
