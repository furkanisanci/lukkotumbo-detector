from pathlib import Path
import json
import sys
import copy
from birlestir import read_labels, put, sha
import d3_dogrula as d

base = Path(__file__).resolve().parents[1]
full = base/'D3_v7_Onayli'
stage = base/'D3_Transfer/LukkoTumbo_D3'
tv = stage/'datasets/Veri_v7'
proof=json.loads((full/'team_review.json').read_bytes())['scene_review']
a,b = proof['image_sha256']
d.require(d.distinct(a,b,4,proof) and d.distinct(b,a,4,proof),'order')
for bad in ({'reviewer':''},{'confirmed_on':None},{'decision':'pending'},{'image_sha256':[a,'0'*64]}):
    d.require(not d.distinct(a,b,4,{**proof,**bad}), 'invalid review')
d.require(not d.distinct(a,'0'*64,4,proof) and not d.distinct(a,b,3,proof),'unknown match')
print('Scene review contract OK',flush=True)
rows=json.loads((full/'manifest.json').read_bytes())
sub=json.loads((tv/'manifest.json').read_bytes())
d.require(sub==[r for r in rows if r['split']!='test'],'subset equality')
geom=0
for r in rows:
    raw=(full/r['label']).read_bytes()
    obj,rect,bad,norm=read_labels(raw)
    d.require(len(obj)==len(r['instances']) and not bad and len(norm)==len(set(norm)),r['id'])
    geom+=len(obj)
d.require(geom==4498,'geometry')
print('Polygon topology OK',geom,flush=True)
all_results=d.verify(full,full=True)
all_results['geometry_passed']=geom
all_results['train_val_manifest_sha256']=d.SUBSET
print(json.dumps(all_results),flush=True)
sub_results=d.verify(tv)
print(json.dumps(sub_results),flush=True)
put(full/'full_check.json',json.dumps(all_results,indent=2))
put(stage/'full_check.json',json.dumps(all_results,indent=2))
put(stage/'train_val_check.json',json.dumps(sub_results,indent=2))
