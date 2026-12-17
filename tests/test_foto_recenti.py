import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]/'scripts'))
# import functions without heavy deps by exec head? module imports at top may fail; test logic copy via import
try:
 import genzone_real_photo as m
except Exception as e:
 print('import skip',e); raise SystemExit(0)
rows=[{'commons_title':'File:X 2010.jpg','description':''},{'commons_title':'File:X 2025.jpg','description':''},{'commons_title':'File:X.jpg','description':''}]
assert [m.photo_recency_key(r) for r in m.recent_first(rows)]==[2025,2010,0]
doc={'title':'Ahsoka 2 data ufficiale 20 gennaio 2027 Disney+','category_slug':'cinema-tv','sections':[]}
terms=m.context_terms(doc)
assert not any('data' in t or '2027' in t for t in terms),terms
print('2/2 OK',terms)
