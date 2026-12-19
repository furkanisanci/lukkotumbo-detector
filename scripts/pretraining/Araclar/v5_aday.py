"""Create the D1 v5 candidate, excluding only labels.zip. Keep v3 files and approvals unchanged."""
import csv, json, re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from birlestir import put, writecsv, checksum, sha, read_labels

source=Path('Veri_v3')
dest=Path('Veri_v5')
old=source/'03_Kayitlar'
log=dest/'03_Kayitlar'
data=dest/'01_Birlesik'

def check(ok,why):
    if not ok: raise ValueError(why)
def table(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f,delimiter=';'))
def export(name,rows):
    writecsv(log/name,rows,list(rows[0]))
def js_data(name,key):
    s=(old/name).read_text('utf-8')
    prefix='const '+key+'='
    check(s.startswith(prefix),name)
    return json.loads(s.removeprefix(prefix).rstrip(';\r\n'))
def emit(name,key,records):
    put(log/name,'const '+key+'='+json.dumps(records,separators=(',',':'),ensure_ascii=True)+';\n')

check(not dest.exists(),'Use a new output directory')
manifest=table(old/'envanter.csv')
archives=table(old/'arsivler.csv')
dropped={r['pack'] for r in archives if r['name'].lower()=='labels.zip'}
check(dropped=={'C'},'Unexpected labels.zip mapping')
lineage=defaultdict(set)
for x in table(Path('Veri_v2/03_Kayitlar/kaynaklar.csv')):
    lineage[x['id']].add(x['pack'])
cards={r['i']:r for r in js_data('inceleme_verisi.js','D1')}
check(len(manifest)==len(cards)==len(lineage)==5245,'Inventory count changed')
kept=[];excluded=[]; reasons=Counter()
for r in manifest:
    uid=r['id']
    check(re.fullmatch('[a-f0-9]{20}',uid) and r['image_sha256'].startswith(uid),uid)
    check(lineage[uid]==set(r['packs'].split('+')),uid+' source mismatch')
    check(r['label_path']=='01_Birlesik/labels/'+uid+'.txt' and r['image_path']=='01_Birlesik/images/'+uid+'.jpg',uid)
    is_zip=bool(dropped & lineage[uid])
    is_box=int(r['rectangles'])>0
    check(is_box==('box' in r['flags'].split('|')),uid+' flag mismatch')
    reason='labels_zip' if is_zip else 'kept'
    reasons[reason]+=1
    if reason=='kept':kept.append(r.copy())
    else:excluded.append(dict(id=uid,reason=reason,packs=r['packs'],rectangles=r['rectangles'],proposal=r['proposal'],v3_answer=r['answer'],image_sha256=r['image_sha256'],label_sha256=r['label_sha256']))
check(reasons==Counter(kept=3183,labels_zip=2062),'Review unexpected source counts')
ids={r['id'] for r in kept}
check(len(ids)==len(kept) and len(ids | {x['id'] for x in excluded})==len(manifest),'Nonunique IDs')
sizes=Counter(r['group'] for r in kept)
groups={}
for r in kept:
    r['group_size']=sizes[r['group']]
    check(groups.setdefault(r['group'],r['proposal'])==r['proposal'],'Cross-split group')
    check(r['training_approval']=='False' and all(v['p'] not in dropped for v in cards[r['id']]['v']),r['id'])
dest.mkdir()
for folder in [log,data/'images',data/'labels']:folder.mkdir(parents=True,exist_ok=False)
def verify_pair(r):
    uid=r['id']
    txt=(source/r['label_path']).read_bytes()
    check(sha(txt)==r['label_sha256'],uid+' TXT')
    rows,n,bad,_=read_labels(txt)
    check(not bad and n==int(r['rectangles']) and len(rows)==int(r['pothole'])+int(r['speed_bump']),uid+' geometry')
    if uid not in ids:return
    check(rows==cards[uid]['v'][0]['r'],uid+' overlay')
    img=(source/r['image_path']).read_bytes()
    check(sha(img)==r['image_sha256'],uid+' JPG')
    for kind,b in [('label',txt),('image',img)]:
        target=dest/r[kind+'_path']
        put(target,b)
        check(checksum(target)==r[kind+'_sha256'],uid+' copy error')
with ThreadPoolExecutor(max_workers=8) as pool:
    for i,_ in enumerate(pool.map(verify_pair,manifest),1):
        if i%1000==0:print('checked',i,flush=True)
for kind in ['images','labels']:
    check({f.stem for f in (data/kind).iterdir()}==ids,kind)
put(data/'siniflar.json',(source/'01_Birlesik/siniflar.json').read_bytes())
export('envanter.csv',kept)
rectangles=[r for r in kept if int(r['rectangles'])]
check(len(rectangles)==427 and sum(int(r['rectangles']) for r in rectangles)==462,'Unexpected rectangle count')
check(sum(bool(r['answer']) for r in kept)==73,'Missing decisions')
export('korunan_dikdortgenler.csv',rectangles)
export('disarida_birakilanlar.csv',excluded)
export('arsivler.csv',[a for a in archives if a['pack'] not in dropped])
for name in ['ek_kontroller.csv','istege_bagli_test_adaylari.csv','uygulanan_kararlar.csv']:
    selected=[r for r in table(old/name) if r['id'] in ids]
    for r in selected:
        if 'group_size' in r:r['group_size']=sizes[r['group']]
        if 'label_v3' in r:r['label_v5']=r.pop('label_v3')
    export(name,selected)
emit('inceleme_verisi.js','D1',[cards[r['id']] for r in kept])
emit('ek_kontroller.js','D1_EXTRA',{k:v for k,v in js_data('ek_kontroller.js','D1_EXTRA').items() if k in ids})
html=(source/'INCELE.html').read_text('utf-8')
for a,b in [('Veri v3 · 73 karar uygulandı','Veri v5 · 3.183 aday görüntü'),('V3 notlarını','V5 notlarını'),('D1-v3-','D1-v5-'),
    ('Önceki 73 karar veri dosyalarına uygulandı.','73 seçimin tamamı uygulandı. Yalnızca labels.zip dışarıda. Diğer kaynaklardaki dikdörtgenler korundu.'),
    ("['chosen','Uygulanan seçimler'],['all','Tüm görüntüler']","['all','Tüm görüntüler'],['chosen','Uygulanan seçimler']")]:
    check(a in html,'V3 template changed: '+a)
    html=html.replace(a,b)
put(dest/'INCELE.html',html)
def stats(lst):
    return {'images':len(lst),'groups':len({r['group'] for r in lst}),
        'flags':dict(Counter(f for r in lst for f in r['flags'].split('|') if f)),
        'polygons':{c:sum(int(r[c]) for r in lst) for c in ('pothole','speed_bump')}}
summary=dict(source='Veri_v3',source_inventory_sha256=checksum(old/'envanter.csv'),
    excluded_by_rule={'labels.zip':len(excluded)},retained_rectangles=462,candidate=stats(kept),training_approved=False,
    draft_splits={p:stats([r for r in kept if r['proposal']==p]) for p in ['train','val','test']})
put(log/'sayim.json',json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2),flush=True)
