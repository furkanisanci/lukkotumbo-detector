"""Apply a complete D1 conflict decision set to a new, independent review copy."""
import csv, sys, re, zipfile, json
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from birlestir import sha,checksum,put,writecsv,read_labels

def require(test, note):
    if not test: raise ValueError(note)

def unique(pairs):
    d=dict(pairs)
    require(len(d)==len(pairs),'Repeated key in decision file')
    return d

def key(r):
    return r['pack']+'_'+r['source_id'][:12]

def make(src,file,out):
    require(not out.exists(),'Output path already exists')
    logs=src/'03_Kayitlar'
    def read(name):
        with (logs/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))
    original=file.read_bytes()
    obj=json.loads(original,object_pairs_hook=unique)
    require(obj['format']=='D1-review-1' and type(obj['answers']) is dict,'Wrong format')
    answers=obj['answers']
    inv=read('envanter')
    sources=read('kaynaklar')
    packs=read('arsivler')
    choices=defaultdict(list)
    for r in sources:choices[r['id']].append(r)
    ids=[r['id'] for r in inv]
    unresolved={r['id'] for r in inv if r['area']=='review'}
    require(len(set(ids))==len(ids) and set(choices)==set(ids),'Source index mismatch')
    require(set(answers)==unresolved=={x['id'] for x in read('inceleme')},'Decision IDs differ from review queue')
    selected={}; audit=[]; plans={}; selected_packs=Counter()
    for item in inv:
        i=item['id']; opts=choices[i]; hash0=item['image_sha256']
        require(re.fullmatch('[a-f0-9]{20}',i) and i==hash0[:20] and all(x['image_sha256']==hash0 for x in opts),i)
        if i in answers:
            pick=[r for r in opts if key(r)==answers[i]]
            require(len(pick)==1 and len(opts)==2 and 'conflict' in item['flags'].split('|'),'Missing unique match '+i)
            s=pick[0];alt=next(x for x in opts if x is not s)
            selected_packs[s['pack']]+=1
            require((src/s['label_path']).resolve().is_relative_to(src.resolve()) and checksum(src/s['label_path'])==s['label_sha256'],i)
            audit.append(dict(id=i,answer=key(s),selected_sha256=s['label_sha256'],other=key(alt),other_sha256=alt['label_sha256'],
                              source=s['source'],selected_v2=s['label_path'],other_v2=alt['label_path'],label_v3='01_Birlesik/labels/'+i+'.txt'))
        else:
            require(item['area']=='merged' and len(set(o['label_sha256'] for o in opts))==1,'Conflicting default '+i)
            s=opts[0]
        require(not s['invalid_lines'] and s['held']=='False' and s['approved']=='False','Unexpected label status '+i)
        require(item['proposal']==plans.setdefault(item['group'],item['proposal']),'Split leak '+i)
        selected[i]=s
    print(len(answers),'checked against',len(ids),'images. Selections',dict(selected_packs),flush=True)
    data=out/'01_Birlesik';report=out/'03_Kayitlar'
    out.mkdir()
    for path in [data/'images',data/'labels',report]:path.mkdir(parents=True)
    put(report/'kararlar.json',original)
    put(data/'siniflar.json',(src/'01_Birlesik'/'siniflar.json').read_bytes())
    # Read each input from the local, hash-verified ZIP backup. No changes to v2 or the original exports.
    def emit(pair):
        i,img,lab=pair
        jpg=data/'images'/(i+'.jpg');txt=data/'labels'/(i+'.txt')
        put(jpg,img);put(txt,lab)
        require(checksum(jpg)==selected[i]['image_sha256'] and checksum(txt)==selected[i]['label_sha256'],'Copy validation failed '+i)
    labels={}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for pack in packs:
            p=src.parent/'Girdi_Kopyalari'/pack['name']
            require(p.resolve().is_relative_to((src.parent/'Girdi_Kopyalari').resolve()) and checksum(p)==pack['sha256'],'Archive changed')
            jobs=[]
            with zipfile.ZipFile(p) as z:
                for i,s in selected.items():
                    if s['pack']!=pack['pack']:continue
                    img=z.read(s['entry_image']);lab=z.read(s['entry_label'])
                    require(sha(img)==s['image_sha256'] and sha(lab)==s['label_sha256'],'Source changed '+i)
                    rows,rect,invalid,_=read_labels(lab)
                    require(not invalid and rect==int(s['rectangles']) and sum(r[0]==0 for r in rows)==int(s['pothole']) and sum(r[0]==1 for r in rows)==int(s['speed_bump']),i)
                    labels[i]=rows
                    jobs.append(pool.submit(emit,(i,img,lab)))
            for job in jobs:job.result()
            print(pack['pack'],len(jobs),'pairs saved and rehashed',flush=True)
    require(set(labels)==set(ids) and all({f.stem for f in (data/d).iterdir()}==set(ids) for d in ('images','labels')),'Missing outputs')
    totals=Counter();masks=Counter();index=[];cards=[]
    for item in inv:
        i=item['id'];s=selected[i];r=labels[i]
        trace=[s] if i in answers else choices[i]
        flags=[f for f in item['flags'].split('|') if f in ('duplicate','split','family')]
        if i in answers:flags.append('chosen')
        if any(x['correction']=='True' for x in trace):flags.append('correction')
        if int(s['rectangles']):flags.append('box')
        cats={v[0] for v in r}
        if 0 in cats:flags.append('pothole')
        if 1 in cats:flags.append('bump')
        if len(cats)==2:flags.append('mixed')
        if not cats:flags.append('negative')
        masks.update(v[0] for v in r);totals.update(flags)
        dest='01_Birlesik/labels/'+i+'.txt'
        record=dict(item,area='merged',flags='|'.join(flags),image_path='01_Birlesik/images/'+i+'.jpg',
                    label_path=dest,label_sha256=s['label_sha256'],answer=answers.get(i,''),pothole=s['pothole'],
                    speed_bump=s['speed_bump'],rectangles=s['rectangles'],training_approval=False)
        index.append(record)
        cards.append(dict(i=i,g=item['group'],a=0,x=record['image_path'],f=flags,d=item['proposal'],o=item['source_splits'].split('|'),
                          v=[dict(p=x['pack'],k=x['source_id'][:12],s=x['source'],r=r,b='',c=x['correction']=='True',t=x['review'],l=dest) for x in trace]))
    writecsv(report/'envanter.csv',index,list(index[0]))
    writecsv(report/'uygulanan_kararlar.csv',audit,list(audit[0]))
    put(report/'inceleme_verisi.js','const D1='+json.dumps(cards,ensure_ascii=True,separators=(',',':'))+';\n')
    for f in ['ek_kontroller.js','ek_kontroller.csv','arsivler.csv','istege_bagli_test_adaylari.csv']:put(report/f,(logs/f).read_bytes())
    stats=dict(sha256=sha(original),matched=len(audit),selected=dict(selected_packs),images=len(index),unresolved=0,
               flags=dict(totals),masks=dict(masks),proposal=dict(Counter(i['proposal'] for i in index)),
               source_correction_flags_selected=sum(selected[i]['correction']=='True' for i in answers),
               selected_rectangles=sum(int(selected[i]['rectangles'])>0 for i in answers),training_approval=0)
    put(report/'sayim.json',json.dumps(stats,indent=2))
    print(json.dumps(stats))
if __name__=='__main__':make(*map(Path,sys.argv[1:]))
