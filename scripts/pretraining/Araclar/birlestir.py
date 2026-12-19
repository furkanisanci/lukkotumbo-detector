"""Read Annotator archives without extracting untrusted paths. Output is a review set only."""
from pathlib import Path, PurePosixPath
import sys, json, zipfile, io, math, hashlib, csv, itertools, collections, re, time
from PIL import Image, ImageOps
from concurrent.futures import ThreadPoolExecutor

def sha(b):
    return hashlib.sha256(b).hexdigest()

def checksum(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def put(p,b):
    with p.open('xb') as f:
        f.write(b if isinstance(b,bytes) else b.encode('utf-8'))

def writecsv(p, rows, fields):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(fields)
        for row in rows:
            vals=[row.get(k,'') for k in fields]
            w.writerow(["'"+v if isinstance(v,str) and v.startswith(('=','-','+','@')) else v for v in vals])

def polygon_ok(v):
    if len(v)<3 or len(set(v))!=len(v) or not all(math.isfinite(x) and 0<=x<=1 for pt in v for x in pt):
        return False
    edges=list(zip(v,v[1:]+v[:1]))
    area=sum(x*b-y*a for (x,y),(a,b) in edges)
    if abs(area)<=1e-10: return False
    def side(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def between(a,b,c):
        return min(a[0],b[0])<=c[0]<=max(a[0],b[0]) and min(a[1],b[1])<=c[1]<=max(a[1],b[1])
    for i,(a,b) in enumerate(edges):
        for j in range(i+2,len(edges)):
            if not i and j==len(edges)-1:continue
            c,d=edges[j]
            if any(max(a[k],b[k])<min(c[k],d[k]) or max(c[k],d[k])<min(a[k],b[k]) for k in [0,1]):continue
            p,q,r,s=side(a,b,c),side(a,b,d),side(c,d,a),side(c,d,b)
            if p*q<0 and r*s<0:return False
            if (abs(p)<1e-12 and between(a,b,c)) or (abs(q)<1e-12 and between(a,b,d)) or (abs(r)<1e-12 and between(c,d,a)) or (abs(s)<1e-12 and between(c,d,b)):return False
    return True

def read_labels(b):
    rows=[]; rect=0; invalid=[]; norm=[]
    for i,line in enumerate(b.decode('utf-8-sig').splitlines(),1):
        if not line.strip():continue
        vals=line.split()
        if vals[0] not in ('0','1') or len(vals)<7 or len(vals)%2!=1:
            raise ValueError(f'Class or length error at line {i}')
        xy=list(map(float,vals[1:]))
        if not all(math.isfinite(x) for x in xy):raise ValueError('Non-finite coordinate')
        pts=list(zip(xy[::2],xy[1::2]))
        if not polygon_ok(pts):invalid.append(i)
        if len(pts)==4 and len(set(x for x,y in pts))==2 and len(set(y for x,y in pts))==2:rect+=1
        # Identical vertex cycles may begin at a different vertex or run in reverse.
        cycle=min(tuple(seq[k:]+seq[:k]) for seq in [pts,pts[::-1]] for k in range(len(seq)))
        norm.append((int(vals[0]),cycle))
        rows.append([int(vals[0]),*xy])
    return rows,rect,invalid,tuple(sorted(norm))

def pixels(b):
    with Image.open(io.BytesIO(b)) as im:
        if im.format!='JPEG' or im.width*im.height>20000000:raise ValueError('unexpected image')
        im.load()
        rgb=im.convert('RGB')
        ph=sha(rgb.tobytes()+str(rgb.size).encode())
        gray=rgb.convert('L').resize((9,8),Image.Resampling.BOX).tobytes()
        dh=sum(int(gray[i+1]>gray[i])<<j for j,i in enumerate(k for k in range(72) if k%9!=8))
        return ph,dh,rgb.size

def scan(path,code):
    items=[];retired=[];metadata={}
    with zipfile.ZipFile(path) as z:
        names=collections.defaultdict(dict)
        for f in z.infolist():
            if f.is_dir():continue
            n=PurePosixPath(f.filename)
            kind={'.jpg':'image','.txt':'label','.json':'meta'}.get(n.suffix.lower())
            if not kind or not re.fullmatch('[a-f0-9]{64}',n.stem) or kind in names[n.stem]:
                raise ValueError('Unexpected or duplicate entry '+str(n))
            if f.file_size>20000000:raise ValueError('Oversized file')
            names[n.stem][kind]=f.filename
        for key,files in sorted(names.items()):
            meta=z.read(files['meta']);m=json.loads(meta)
            metadata[code+'/'+key+'.json']=meta
            if m['state']=='withdrawn' and set(files)=={'meta'}:
                retired.append(dict(pack=code,source_id=key,source=m['source_image_id'],state=m['state']))
                continue
            assert m['state']=='complete' and set(files)=={'image','label','meta'},(code,key)
            img,lab=z.read(files['image']),z.read(files['label'])
            assert sha(img)==m['image_sha256'] and sha(lab)==m['label_sha256'],(code,key,'SHA mismatch')
            rows,rect,bad,norm=read_labels(lab)
            split=m['split'].replace('valid','val')
            assert split in ('train','test','val') and (bool(rows) != m['desktop_negative_confirmed'])
            stem=PurePosixPath(m['source_image_id']).name.lower().split('.rf.')[0]
            items.append(dict(pack=code,source_id=key,source=m['source_image_id'],stem=stem,split=split,
                image_sha256=m['image_sha256'],label_sha256=m['label_sha256'],revision=m['revision'],
                review=m['review_status'],approved=m['training_approval'],correction=m['correction_required'],
                held=m['quarantined'],negative=m['desktop_negative_confirmed'],pothole=sum(r[0]==0 for r in rows),
                speed_bump=sum(r[0]==1 for r in rows),rectangles=rect,invalid_lines=','.join(map(str,bad)),rows=rows,
                image=img,label=lab,norm=norm,entry_image=files['image'],entry_label=files['label']))
    return items,retired,metadata

def group_pictures(bins):
    pics=sorted(bins)
    with ThreadPoolExecutor(max_workers=5) as pool:
        info=dict(zip(pics,pool.map(pixels,(bins[k][0]['image'] for k in pics))))
    roots={p:p for p in pics}
    def find(p):
        while p!=roots[p]:
            roots[p]=roots[roots[p]]
            p=roots[p]
        return p
    def join(p,q):
        a,b=find(p),find(q)
        roots[max(a,b)]=min(a,b)
    by_name={};by_pixels={};pairs=[]
    for p in pics:
        for row in bins[p]:
            stem=row['stem']
            join(p,by_name.setdefault(stem,p))
        px=info[p][0]
        join(p,by_pixels.setdefault(px,p))
    hashes=[info[p][1] for p in pics]
    for i,dh in enumerate(hashes):
        for j in range(i):
            distance=(dh^hashes[j]).bit_count()
            if distance<=4:
                p,q=pics[i],pics[j]
                join(p,q)
                pairs.append(dict(image_a=p[:20],image_b=q[:20],dhash_distance=distance))
    groups=collections.defaultdict(list)
    for p in pics:groups[find(p)].append(p)
    part={}
    for gid,keys in groups.items():
        splits={row['split'] for key in keys for row in bins[key]}
        # A previously held-out image is never moved back to training.
        choice=next(k for k in ('test','val','train') if k in splits)
        for k in keys:part[k]=(gid[:20],len(keys),choice,len(splits)>1)
    return info,part,pairs,collections.Counter(info[k][0] for k in info)

def build(out,archives):
    assert not out.exists() and len(archives)<=26
    rows=[];withdrawn=[];metadata={};inputs=[];bins=collections.defaultdict(list)
    for code,p in zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',archives):
        digest=checksum(p)
        src,withdraw,meta=scan(p,code)
        print(code,p.name,len(src),len(withdraw),flush=True)
        for r in src:bins[r['image_sha256']].append(r)
        rows+=src;withdrawn+=withdraw;metadata.update(meta)
        inputs.append(dict(pack=code,name=p.name,sha256=digest,pairs=len(src),withdrawn=len(withdraw),
            images_pothole=sum(r['pothole']>0 for r in src),images_bump=sum(r['speed_bump']>0 for r in src),
            mixed=sum(bool(r['pothole'] and r['speed_bump']) for r in src),negative=sum(r['negative'] for r in src)))
    assert len({k[:20] for k in bins})==len(bins)
    info,parts,near,pxcounts=group_pictures(bins)
    print('Images',len(info),'near pairs',len(near),'repeated decoded',sum(v>1 for v in pxcounts.values()),flush=True)
    data=out/'01_Birlesik';hold=out/'02_Inceleme';logs=out/'03_Kayitlar'
    for d in (data/'images',data/'labels',hold,logs):d.mkdir(parents=True,exist_ok=False)
    cards=[];index=[];conf=[];distribution=collections.Counter()
    for k,variants in sorted(bins.items()):
        r=variants[0];key=k[:20];gid,n,part,cross=parts[k]
        source_splits=sorted({x['split'] for x in variants})
        flags=[]
        if len(variants)>1:flags.append('duplicate')
        if len({x['norm'] for x in variants})>1:flags.append('conflict')
        if any(x['invalid_lines'] for x in variants):flags.append('invalid')
        if any(x['held'] for x in variants):flags.append('held')
        if pxcounts[info[k][0]]>1:flags.append('same_pixels')
        if len(source_splits)>1:flags.append('split')
        if cross:flags.append('family')
        if any(x['correction'] for x in variants):flags.append('correction')
        if any(x['rectangles'] for x in variants):flags.append('box')
        if any(x['negative'] for x in variants):flags.append('negative')
        if any(x['pothole'] for x in variants):flags.append('pothole')
        if any(x['speed_bump'] for x in variants):flags.append('bump')
        if any(x['pothole'] and x['speed_bump'] for x in variants):flags.append('mixed')
        isolate=any(f in flags for f in ('conflict','invalid','held','same_pixels'))
        if isolate:
            dest=hold/key;dest.mkdir()
            image=dest/(key+'.jpg')
        else:
            image=data/'images'/(key+'.jpg')
            put(data/'labels'/(key+'.txt'),r['label'])
        put(image,r['image'])
        rel=image.relative_to(out).as_posix()
        opts=[]
        for x in variants:
            if isolate:
                labpath=dest/(x['pack']+'_'+x['source_id'][:12]+'.txt')
                put(labpath,x['label'])
            else:labpath=data/'labels'/(key+'.txt')
            x.update(id=key,image_path=rel,label_path=labpath.relative_to(out).as_posix(),group=gid,proposal=part,
                     reason='|'.join(flags),area='review' if isolate else 'merged')
            opts.append(dict(p=x['pack'],s=x['source'],k=x['source_id'][:12],r=x['rows'],b=x['invalid_lines'],
                            c=x['correction'],t=x['review'],l=x['label_path']))
        item=dict(id=key,area=r['area'],packs='+'.join(x['pack'] for x in variants),group=gid,group_size=n,
                  source_splits='|'.join(source_splits),proposal=part,flags='|'.join(flags),image_path=rel,
                  image_sha256=k,source_name=r['stem'],width=info[k][2][0],height=info[k][2][1])
        index.append(item)
        if isolate:conf.append(item)
        cards.append(dict(i=key,g=gid,a=int(isolate),x=rel,f=flags,v=opts,d=part,o=source_splits))
        distribution[(r['area'],part)]+=1
    writecsv(logs/'arsivler.csv',inputs,list(inputs[0]))
    writecsv(logs/'kaynaklar.csv',rows,'id pack source_id source split revision image_sha256 label_sha256 pothole speed_bump rectangles negative invalid_lines review approved correction held group proposal area reason image_path label_path entry_image entry_label'.split())
    for name,subset in [('envanter',index),('inceleme',conf),('tekrarlar',[x for x in index if '+' in x['packs']])]:
        writecsv(logs/(name+'.csv'),subset,list(index[0]))
    writecsv(logs/'geri_cekilenler.csv',withdrawn,['pack','source_id','source','state'])
    writecsv(logs/'benzer_adaylar.csv',near,['image_a','image_b','dhash_distance'])
    with zipfile.ZipFile(logs/'orijinal_metadata.zip','x',zipfile.ZIP_DEFLATED) as z:
        for key in sorted(metadata):z.writestr(key,metadata[key])
    put(logs/'inceleme_verisi.js','const D1='+json.dumps(cards,ensure_ascii=True,separators=(',',':'))+';\n')
    put(data/'siniflar.json','{"0":"pothole","1":"speed_bump"}\n')
    def summarize(items):
        tags=collections.Counter(f for c in items for f in c['f'])
        return dict(total=len(items),**tags,splits=dict(collections.Counter(c['d'] for c in items)),
                    groups=len(set(c['g'] for c in items)))
    stats={'archives':inputs,'received':len(rows),'withdrawn':len(withdrawn),'all':summarize(cards),
           'merged':summarize([c for c in cards if not c['a']]),'review':summarize([c for c in cards if c['a']]),
           'near_pairs':len(near),'review_status':dict(collections.Counter(r['review'] for r in rows)),
           'training_approval':sum(r['approved'] for r in rows),
           'same_file_label_hash_difference':sum(len(set(x['label_sha256'] for x in v))>1 for v in bins.values())}
    put(logs/'sayim.json',json.dumps(stats,indent=2,ensure_ascii=False))
    print(json.dumps({k:v for k,v in stats.items() if k!='archives'},indent=2),flush=True)
    for p,a in zip(archives,inputs):assert checksum(p)==a['sha256']
    print('Restored no files. All input hashes unchanged.')

if __name__=='__main__':
    build(Path(sys.argv[1]),[Path(p) for p in sys.argv[2:]])
