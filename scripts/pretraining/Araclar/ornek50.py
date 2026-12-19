"""Build the standalone review page from the 50-image deterministic random draw."""
from pathlib import Path
import base64,csv,hashlib,io,json,sys
from PIL import Image
from birlestir import read_labels

seed='61132c3d5736cfe7c882ec41b982d1c3'
v=Path('Veri_v3')
def table(name):
    with (v/'03_Kayitlar'/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))
def digest(b):
    return hashlib.sha256(b).hexdigest()

pool=[r for r in table('envanter.csv') if int(r['rectangles'])>0]
assert len(pool)==len(set(r['image_sha256'] for r in pool))==1541
picks=sorted(pool,key=lambda r:digest((seed+'|'+r['id']).encode()))[:50]
packs={r['pack']:r['name'] for r in table('arsivler.csv')}
items=[]
for r in picks:
    jpg=(v/r['image_path']).read_bytes()
    txt=(v/r['label_path']).read_bytes()
    assert digest(jpg)==r['image_sha256'] and digest(txt)==r['label_sha256']
    with Image.open(io.BytesIO(jpg)) as im:
        im.load()
        assert im.format=='JPEG' and im.getexif().get(274,1)==1 and im.size==(int(r['width']),int(r['height']))
    rows,n,bad,_=read_labels(txt)
    assert n==int(r['rectangles']) and n>0 and not bad and len(rows)==n and all(row[0]==1 for row in rows)
    pack=r['answer'][:1] or r['packs']
    items.append(dict(id=r['id'],sha=r['image_sha256'],labelSha=r['label_sha256'],name=r['source_name'],
                      source=' + '.join(packs[a] for a in pack.split('+')),size=int(r['width']),
                      paths=[row[1:] for row in rows],photo=base64.b64encode(jpg).decode()))
assert len({r['id'] for r in items})==50
raw=json.dumps({'seed':seed,'items':items},separators=(',',':'),ensure_ascii=True).replace('<',r'\u003c')
template=Path('Araclar/ornek50.sablon').read_text('utf-8')
assert template.count('%%SAMPLE%%')==1
out=Path(sys.argv[1])
with out.open('x',encoding='utf-8',newline='\n') as f:f.write(template.replace('%%SAMPLE%%',raw))
print(out,out.stat().st_size,len(items),sum(len(s['paths']) for s in items))
