from collections import Counter,defaultdict
from pathlib import Path
import csv,hashlib
import json
path=Path(__file__).resolve().parents[1]/'D1_Sahne_Kararlari'
ctl=json.loads((path/'kontrol.json').read_text('utf-8'))
assert all(hashlib.sha256((path/file).read_bytes()).hexdigest()==h for file,h in ctl['sha256'].items())
# A numerical alternative only. No assignment list for the reset is written.
# Minimize original test images reaching train, then leaving test, then val images reaching train.
def read(name):
    with (path/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))
sc=read('tum_veri_senaryosu.csv')
gg=defaultdict(list)
for r in sc:
    gg[r['senaryo_grup']].append(r)
q={k:v for k,v in gg.items() if all(not int(r['pothole']) and int(r['speed_bump']) and r['senaryo_bolum']=='test' for r in v)}
cost={(0,0):(0,0,0)}
prev=[]
for group in sorted(q, key=lambda g:hashlib.sha256(('D1-sim-'+g).encode()).hexdigest()):
    rr=q[group]
    n=len(rr)
    t=sum('test' in r['source_splits'] for r in rr)
    v=sum('val' in r['source_splits'] for r in rr)
    layer={}
    nxt=cost.copy()
    for (a,b), (x,y,z) in cost.items():
        for na,nb,penalty,role in [(a+n,b,(x+t,y+t,z+v),'train'),(a,b+n,(x,y+t,z),'val')]:
            if na<=300 and nb<=5 and penalty < nxt.get((na,nb),(999,999,999)):
                nxt[(na,nb)]=penalty
                layer[(na,nb)]=(a,b,role)
    prev.append((group,layer))
    cost=nxt
which={}
p=(300,5)
for g,layer in reversed(prev):
    if p in layer:
        a,b,part=layer[p]
        which[g]=part
        p=(a,b)
assert p==(0,0)
def part(r):
    return which.get(r['senaryo_grup'],r['senaryo_bolum'])

assert cost[(300,5)]==(86,88,14)
assert all(len({part(r) for r in rr})==1 for rr in gg.values())
assert len(sc)==len({r['id'] for r in sc})==3183
assert len(which)==103 and len(q)==283
assert sum(len(v) for v in q.values())==546
assert all(r['training_approval']=='False' for r in sc)
def stats(rr):
    return [len(rr),sum(int(r['pothole'])>0 for r in rr),sum(int(r['speed_bump'])>0 for r in rr),
            sum(int(r['speed_bump'])+int(r['pothole'])==0 for r in rr),
            sum('test' in r['source_splits'] for r in rr)]
a=[stats([r for r in sc if r['senaryo_bolum']==s]) for s in ('train','val','test')]
b=[stats([r for r in sc if part(r)==s]) for s in ('train','val','test')]
assert a==[[1928,536,1105,295,0],[473,115,152,206,0],[782,115,618,63,412]]
assert b==[[2228,536,1405,295,86],[478,115,157,206,2],[477,115,313,63,324]]
report="""# D1 · İki dağılım seçeneği

[22 kararın sonucu ve görsel karşılaştırma](SONUC.html)

**Veri v5 değişmedi.** İki seçenek de hesaplama amaçlıdır. Hiçbir görüntü taşınmadı, eğitime onay verilmedi ve model eğitilmedi. %70 / %15 / %15 hedefi korunuyor.

## A · Kaynak testini korursak

| Bölüm | Görüntü | Pay | Çukur var | Kasis var | Negatif | Kaynakta test |
|---|---:|---:|---:|---:|---:|---:|
| Eğitim | 1.928 | %60,6 | 536 | 1.105 | 295 | 0 |
| Doğrulama | 473 | %14,9 | 115 | 152 | 206 | 0 |
| Test | 782 | %24,6 | 115 | 618 | 63 | 412 |

Kaynakta test işaretli 412 görüntünün aynı ad köküne sahip varyantlarıyla birlikte korunması tek başına en az 536 test yeri gerektiriyor. 782 sayısı önceki grupları koruyup video ailelerini bir araya getiren ve çukur kapsamını iyileştiren bu senaryoya özgü. [Görüntü bazında A hesabı](tum_veri_senaryosu.csv) yalnızca planlama içindir.

## B · Toplamda %70 / %15 / %15 hedeflersek

| Bölüm | Görüntü | Pay | Çukur var | Kasis var | Negatif | Kaynakta test |
|---|---:|---:|---:|---:|---:|---:|
| Eğitim | 2.228 | %70,0 | 536 | 1.405 | 295 | 86 |
| Doğrulama | 478 | %15,0 | 115 | 157 | 206 | 2 |
| Test | 477 | %15,0 | 115 | 313 | 63 | 324 |

A seçeneğindeki çukurlu ve negatif gruplar sabit tutuldu. A testinde yalnız kasis içeren 283 tam gruptan 103 tanesini yeniden dağıtan bir çözüm bulundu. Bunlarda toplam 305 görüntü var. Eğitim 300, doğrulama 5 görüntü kazanıyor.

Bu hesap, öncelikle kaynak testten eğitime geçen görüntü sayısını, sonra kaynak testten çıkan toplamı, ardından kaynak doğrulamadan eğitime geçenleri en aza indiriyor. Bu koşullarda 86 kaynak test görüntüsü eğitime, 2 tanesi doğrulamaya geçiyor. Bunların 3 tanesinde hem test hem doğrulama kaydı bulunuyor. Kaynakta doğrulama işaretli 14 görüntü de eğitimde yer alıyor. Bu alt sınırlar yalnızca bu kısıtlarla geçerli. B için dosya bazında atama yayımlanmadı.

## Öneri

Kaynak testinin bağımsız değerlendirme için ayrılıp ayrılmadığı netleşene kadar A seçeneğini inceleme taslağı olarak tutun. Kaynak bölümleri yalnızca dışa aktarma sırasında oluştuysa ve daha önce değerlendirmede kullanılmadıysa B için yeni bir proje bölümü tanımlanabilir. Geçmiş bir denemeyle bağımsız karşılaştırma yapılacaksa o denemenin eğitim ve değerlendirme kayıtları ayrıca kontrol edilmeli.

Her iki hesapta da 22 kritik grup bölünmüyor. 01_4885 serisi eğitimde, 02_0036 serisi doğrulamada, diğer 63 negatif testte tutuluyor. Bu tercih gündüz ve gece örneklerini ayırıyor. Negatiflerin doğrulamadaki payı her iki seçenekte de yaklaşık %43–44. Mümkünse farklı sürüşlerden bağımsız gece ve gündüz negatifleri ekleyin. 66 görsel benzerlik adayı ile 8 özel kalite kaydı hâlâ ayrı kontroller. Aynı görüntü iki sınıfa da girebildiğinden çukur ve kasis sütunları toplanmamalı. Yüzdeler bir ondalığa yuvarlandı.
"""
with (path/'PLAN.md').open('x',encoding='utf-8',newline='\n') as f:
    f.write(report)
print('A',a,'B',b,'cost',cost[(300,5)])
