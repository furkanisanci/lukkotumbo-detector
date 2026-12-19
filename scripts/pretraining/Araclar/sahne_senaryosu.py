"""Import the 22 completed negative reviews and calculate a non-training D1 split scenario."""
import base64
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
v5 = root / 'Veri_v5'
base = v5 / '03_Kayitlar'
src = Path(sys.argv[1])
dest = root / sys.argv[2]
assert __debug__ and dest.parent.resolve() == root and not dest.exists()
if not __debug__:
    raise RuntimeError("Run with assertions enabled")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def distinct(items):
    assert len(items) == len(dict(items))
    return dict(items)

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))

def table(name, data):
    with (dest / name).open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(data)

def write(name, data):
    with (dest / name).open('xb') as f:
        f.write(data)

def series(k):
    return frames.get(k, {}).get('series', '')

def cat(r):
    return ('P' if int(r['pothole']) else '') + ('B' if int(r['speed_bump']) else '') or 'N'

# Freeze decisions only after verifying the exact reviewed inventory and all HTML cases.
raw = src.read_bytes()
d = json.loads(raw, object_pairs_hook=distinct)
h = json.loads((root/'D1_Negatif_Sahne_Karari.html').read_text('utf-8').split('id="data">')[1].split('</script>')[0])
inventory = base / 'envanter.csv'
assert h['version'] == d['version'] == 'D1-negative-scenes-v1'
assert h['inventory'] == d['inventory'] == sha(inventory.read_bytes())
assert h['key'] == d['key'] == sha((h['inventory']+json.dumps(h['cases'],sort_keys=True)).encode())
cs = distinct([(c['id'], c) for c in h['cases']])
frames = h['frames']
answers = distinct([(a['caseId'], a) for a in d['decisions']])
priority = [k for k in cs if cs[k]['kind'] == 'priority']
assert set(answers) == set(priority) and len(answers) == d['completedPriority'] == 22
assert not d['flaggedImages']
rows = read(inventory)
by = distinct([(r['id'], r) for r in rows])
assert len(by) == len(set(r['image_sha256'] for r in rows)) == 3183
assert Counter(cat(r) for r in rows) == {'N':564, 'B':1853, 'P':744, 'PB':22}
assert len(frames) == 501 and set(frames) <= set(by)
for k, r in by.items():
    assert r['training_approval']=='False' and set(r['packs'].split('+')) <= set('ABDE')
    for kind in ['image', 'label']:
        p = (v5 / r[kind+'_path']).resolve()
        assert p.is_relative_to(v5) and p.stem == k
        buf = p.read_bytes()
        assert sha(buf) == r[kind+'_sha256']
        if kind == 'image' and k in frames:
            f = frames[k]
            assert f['sha'] == sha(buf) and f['name'] == r['source_name'] and f['proposal'] == r['proposal']
            assert base64.b64decode(f['jpg'], validate=True) == buf
            assert f['name'].lower() == f"{f['series']}_filename{f['num']:04d}_jpg"
            assert cat(r)=='N' and r['source_splits']=='train'
        if kind == 'label':
            assert (not buf.strip()) == (cat(r)=='N')
            assert Counter(s.split()[0] for s in buf.splitlines() if s.strip()) == Counter({b'0':int(r['pothole']),b'1':int(r['speed_bump'])})

labels = {'same':'Aynı sahne','different':'Farklı sahneler','unsure':'Emin değilim'}
of = {}
decisions = []
for k in priority:
    c, a = cs[k], answers[k]
    ids = c['ids']
    assert c['kind'] == a['kind'] and ids == a['frames']
    assert [series(i) for i in ids] == a['series'] and len(set(a['series'])) == 1
    assert [frames[i]['num'] for i in ids] == a['numbers']
    assert not a['cuts'] and not a['note'] and a['answer'] in labels
    assert not (set(ids) & set(of)) and len(ids) == len(set(ids))
    of.update(dict.fromkeys(ids, k))
    edges = [j for j in range(1,len(ids)) if by[ids[j-1]]['proposal'] != by[ids[j]]['proposal']]
    assert edges == c['edges'] and edges
    decisions.append(dict(case_id=k, seri=series(ids[0]), ilk=a['numbers'][0], son=a['numbers'][-1],
                          kare=len(ids), karar=labels[a['answer']], answer=a['answer'],
                          isaretli_kesim=len(a['cuts']), eski_gecis=len(edges), senaryo_gecis=0))
assert len(of) == 194 and sum(x['eski_gecis'] for x in decisions) == 31

# Keep the entire negative series intact. A different scene is not evidence of an independent recording.
# Retain each inherited group outside the two series. Group adjacent parking garage clips
# conservatively after visual inspection, and keep all frames sharing a video prefix together.
def group(r):
    if r['id'] in frames:
        return 'seri_' + series(r['id'])
    m = re.match(r'(video\d+)_', r['source_name'].lower())
    if m:
        return 'video0003-0006' if m[1] in {'video0003','video0004','video0005','video0006'} else m[1]
    return 'v5_' + r['group']

groups = defaultdict(list)
for r in rows:
    groups[group(r)].append(r)
parts = ('train','val','test')
split, why = {}, {}
for g, rr in groups.items():
    if g in ('seri_01_4885','seri_02_0036'):
        split[g] = 'train' if g.endswith('4885') else 'val'
        why[g] = 'seri_butun'
    else:
        split[g] = max((r['proposal'] for r in rr), key=parts.index)
        why[g] = 'video_butun' if g.startswith('video') else 'v5_korundu'

# Simulate the agreed class target. No group in this section is approved for training.
hold = {r['id'] for r in read(base/'ek_kontroller.csv')}
optional = {r['id'] for r in read(base/'istege_bagli_test_adaylari.csv')}
opt_groups = {group(by[i]) for i in optional}
assert len(opt_groups)==25 and len(optional)==81 and len(hold)==8
assert {r['id'] for g in opt_groups for r in groups[g]} == optional
def available(g):
    return split[g]=='train' and all(cat(r)=='P' and r['source_splits']=='train' and r['id'] not in hold for r in groups[g])
for g in opt_groups:
    assert available(g)
    split[g], why[g] = 'test', 'aday_81'
def pick(n, part):
    # Deterministic subset sum on whole pure-pothole families, independent of model scores.
    result = {0:[]}
    for g in sorted(filter(available, groups), key=lambda k: sha(('D1-20261218-'+part+k).encode())):
        for i in sorted(result, reverse=True):
            if i+len(groups[g]) <= n:
                result.setdefault(i+len(groups[g]), result[i]+[g])
        if n in result:
            break
    for g in result[n]:
        split[g], why[g] = part, 'cukur_orani'
pick(17, 'test')
pick(56, 'val')
def proposal(i):
    return split[group(by[i])]
for key in ('source_name', 'group'):
    seen = {}
    for i, r in by.items():
        if key == 'group' and i in frames:
            continue
        assert seen.setdefault(r[key].lower(), proposal(i)) == proposal(i)
for i, r in by.items():
    if 'test' in r['source_splits'] or (r['proposal']=='test' and i not in frames):
        assert proposal(i)=='test'
    if 'val' in r['source_splits'] or r['proposal']=='val':
        assert proposal(i)!='train'
for k in priority:
    assert len({proposal(i) for i in cs[k]['ids']})==1
tests = {r['id'] for r in rows if 'test' in r['source_splits'].split('|')}
roots = {by[i]['source_name'].lower() for i in tests}
floor = {i for i in by if by[i]['source_name'].lower() in roots}
assert len(tests)==412 and len(floor)==536
edges = []
for l in read(root/'Veri_v2'/'03_Kayitlar'/'benzer_adaylar.csv'):
    i,j = l['image_a'], l['image_b']
    if i not in by or j not in by or proposal(i)==proposal(j):
        continue
    assert series(i) or series(j)
    edges.append(dict(id_a=i, ad_a=by[i]['source_name'], taslak_a=proposal(i), id_b=j,
                      ad_b=by[j]['source_name'], taslak_b=proposal(j), dhash=l['dhash_distance'],
                      durum='benzerlik_adayi'))
def counts(ids):
    c = Counter(cat(by[i]) for i in ids)
    return dict(toplam=sum(c.values()), yalniz_cukur=c['P'], yalniz_kasis=c['B'], ikisi=c['PB'],
                negatif=c['N'], cukur_var=c['P']+c['PB'], kasis_var=c['B']+c['PB'])
summaries = []
for name, fn in [('v5', lambda i:by[i]['proposal']), ('korumali_senaryo', proposal)]:
    for s in parts:
        ids = [i for i in by if fn(i)==s]
        summaries.append(dict(senaryo=name, bolum=s, **counts(ids),
            kaynak_test=sum(i in tests for i in ids),
            cukur_poligon=sum(int(by[i]['pothole']) for i in ids),
            kasis_poligon=sum(int(by[i]['speed_bump']) for i in ids)))
print(summaries)
print('dHash',len(edges),'groups',len(groups),'active',Counter(why[group(r)] for r in rows))
print('review',[(a,sum(x['answer']==a for x in decisions),sum(x['kare'] for x in decisions if x['answer']==a),sum(x['eski_gecis'] for x in decisions if x['answer']==a)) for a in labels])
print('negative scenario', Counter((series(i),by[i]['proposal'],proposal(i)) for i in by if cat(by[i])=='N'))
print('dhash for series pairs', len({tuple(sorted([l['image_a'],l['image_b']])) for l in read(root/'Veri_v2'/'03_Kayitlar'/'benzer_adaylar.csv') if l['image_a'] in by and l['image_b'] in by and series(l['image_a'])!=series(l['image_b'])}))

assert len(edges) == 66
assert [q['toplam'] for q in summaries[-3:]] == [1928,473,782]
assert [q['cukur_var'] for q in summaries[-3:]] == [536,115,115]
assert [q['negatif'] for q in summaries[-3:]] == [295,206,63]
assert sum(i in frames and r['proposal']=='test' for i,r in by.items()) == 85
assert sum(r['proposal']=='train' and r['source_name'].startswith('video') and proposal(i)=='test' for i,r in by.items())==18
assert Counter((x['answer'] for x in decisions)) == Counter(same=16,different=4,unsure=2)
assert all(len({proposal(i) for i in frames if series(i)==s}) == 1 for s in ('01_4885','02_0036'))
assert all(proposal(i)=='test' for i in floor)
assert len({r['group'] for r in rows if r['id'] in frames and r['proposal']=='test'})==1
edges.sort(key=lambda t:(int(t['dhash']), t['id_a'], t['id_b']))
full, negatives = [], []
for i, r in by.items():
    c = of.get(i,'')
    item = dict(id=i,source_name=r['source_name'],source_splits=r['source_splits'],v5_group=r['group'],
                v5_proposal=r['proposal'],senaryo_grup=group(r),senaryo_bolum=proposal(i),gerekce=why[group(r)],
                seri=series(i),kare_no=frames[i]['num'] if i in frames else '',case_id=c,
                insan_karari=answers[c]['answer'] if c else '',pothole=r['pothole'],speed_bump=r['speed_bump'],
                flags=r['flags'],ek_kontrol=int(i in hold),training_approval=r['training_approval'])
    full.append(item)
    if cat(r)=='N':
        negatives.append(item)
negatives.sort(key=lambda t:(t['seri'] or 'zzz',t['kare_no'],t['source_name']))
assert len(negatives)==564 and len(full)==3183 and sum(bool(r['insan_karari']) for r in negatives)==194

from html import escape
def photo(i):
    url = '../Veri_v5/'+by[i]['image_path'].replace('\\','/')
    title = escape(by[i]['source_name'])
    return (f'<a href="{escape(url,quote=True)}" target="_blank" rel="noopener">'
            f'<img loading="lazy" src="{escape(url,quote=True)}" alt="{title}" width="240" height="240">'
            f'<span>{title}</span></a>')
def tr(cells):
    return '<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in cells)+'</tr>'
dt = ''.join(tr([x['seri'], f"{x['ilk']:04d}–{x['son']:04d}",x['kare'],x['karar'],x['eski_gecis'],x['senaryo_gecis']]) for x in decisions)
pairs = ''.join(f"""<article><header>Çift {n:02d} · dHash {e['dhash']} · {e['taslak_a']} / {e['taslak_b']}</header>
    <div>{photo(e['id_a'])}{photo(e['id_b'])}</div></article>""" for n,e in enumerate(edges,1))
bt = ''.join(tr([s, x['toplam'], ('%'+format(x['toplam']*100/len(rows),'.1f')).replace('.',','),
                 x['cukur_var'],x['kasis_var'],x['ikisi'],x['negatif'],x['kaynak_test']])
              for s,x in zip(['Eğitim','Doğrulama','Test'],summaries[-3:]))
page = (root/'Araclar'/'sahne_raporu.sablon').read_text('utf-8')
for key, data in [('KARAR',dt),('BOLUM',bt),('CIFTLER',pairs)]:
    assert page.count('%%'+key+'%%')==1
    page=page.replace('%%'+key+'%%',data)
assert '%%' not in page
dest.mkdir(exist_ok=False)
write('kararlar.json',raw)
table('kritik_gruplar.csv',decisions)
table('negatifler.csv',negatives)
table('tum_veri_senaryosu.csv',full)
table('bolum_ozeti.csv',summaries)
table('benzerlik_adaylari.csv',edges)
write('SONUC.html',page.encode('utf-8'))
write('kontrol.json',json.dumps(dict(kaynak=src.name, karar_sha256=sha(raw), envanter_sha256=h['inventory'],
    inceleme_anahtari=h['key'],goruntu=len(rows),dogrulanan_txt=len(rows),dogrulanan_onizleme=len(frames),
    kritik=len(priority),kararli_kare=len(of),kaynak_test=len(tests),ayni_kokle_alt_sinir=len(floor),
    senaryo_sadece_analiz=True,egitim_baslatildi=False,
    sha256={p.name:sha(p.read_bytes()) for p in sorted(dest.iterdir())}),ensure_ascii=False,indent=2).encode('utf-8'))
print(dest.name, 'verified', sha(raw))
