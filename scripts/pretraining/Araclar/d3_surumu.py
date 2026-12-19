"""Build the 19 December private accepted release and the train/val transfer subset. No ML code."""
import csv
import json
import re
from collections import Counter
from pathlib import Path
from birlestir import checksum, put, read_labels, sha

base = Path(__file__).resolve().parents[1]
v7 = base / 'Veri_v7'
audit = base / 'D3_1_Kontrol'
full = base / 'D3_v7_Onayli'
stage = base / 'D3_Transfer/LukkoTumbo_D3'
subset = stage / 'datasets/Veri_v7'
inventory = v7 / '03_Kayitlar/envanter.csv'
version = 'v7-g16-20261219'
date = '2026-12-19'
team = 'CMSE 473 Group 16'
night = ['90403c2aa3104f32e98d782519be03ad89934e6f70fae18eac21972f6ef07421',
         '54e48dae37e104d730300d0f6b0767cd620f2377c07e529c717ac1a37beb6ddd']


def check(ok, err):
    if not ok:
        raise ValueError(err)


def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(',',':'), allow_nan=False)+'\n').encode()


def save(p, data):
    p.parent.mkdir(parents=True,exist_ok=True)
    put(p, data)


def build():
    check(not full.exists() and not subset.exists(),'destination exists')
    check(checksum(inventory) == '1bb2bbe26c5bd45de0994ce0a98a79bfe3765bd55f2aa2a152d1618ed52c6db6','source version')
    draft = audit/'inceleme_taslagi.json'
    check(checksum(draft) == '889a7c053f7766bde04617fb904b8cb076beba98241eb36d6c218af5ae05aa84','draft')
    check(checksum(audit/'kontrol.json') == 'dcf449ac7c4d4b17c662331e0fb3b194602a4297647475edb624e05e2037130c','audit')
    prev = json.loads((audit/'kontrol.json').read_bytes())
    check([o['image_sha256'] for o in prev['cross_split_dhash'][0]['images']] == night, 'pair')
    # This replay is bound to the exact private, previously approved review.
    # No approval is inferred from annotations or created by this script.
    from d3_dogrula import REVIEW
    proof = (base / 'team_review.json').read_bytes()
    check(sha(proof) == REVIEW, 'Group 16 review evidence is missing or different')
    review = json.loads(proof)
    check(dump(review) == proof, 'Original review encoding is required')
    with inventory.open(encoding='utf-8-sig', newline='') as f:
        orig = {r['id']:r for r in csv.DictReader(f,delimiter=';')}
    records = json.loads(draft.read_bytes())
    check(len(orig) == len(records) == len({r['id'] for r in records}) == 3181, 'source count')
    taken = []
    counts = Counter()
    for r in records:
        i = r['id']
        a = orig[i]
        s = r['split']
        check(s == a['bolum'] and s in ('train','val','test') and r['group_id']==a['grup'], i)
        check(r['image']==f'images/{s}/{i}.jpg' and r['label']==f'labels/{s}/{i}.txt', i)
        check(r['image_sha256']==a['image_sha256'] and r['label_sha256']==a['label_sha256'], i)
        check(r['origins'] and all(t['pack'] in 'ABDE' and len(t['pack'])==1 and
              not re.search(r'(^[/\\]|:|\\|\.\.)', t['source_image']) for t in r['origins']), i)
        im = (v7/r['image']).read_bytes()
        lb = (v7/r['label']).read_bytes()
        check(sha(im)==r['image_sha256'] and sha(lb)==r['label_sha256'],i)
        instances = r['instances']
        check(bool(instances) != r['negative'] and r['negative']==(r['evidence']=='source_negative'),i)
        lines = []
        for obj in instances:
            lines.append(str(obj['class_id'])+' '+' '.join(f'{v:.8f}' for p in obj['polygon'] for v in p)+'\n')
            obj['review_outcome'] = 'corrected_and_accepted' if r['decision']=='proposal' else 'accepted'
            obj['review_basis'] = 'team_attestation'
        out = ''.join(lines).encode('ascii')
        check(sha(out)==r['canonical_8dp_sha256'],i)
        check([int(l.split()[0]) for l in lb.decode('utf-8-sig').splitlines() if l.strip()] ==
              [obj['class_id'] for obj in instances],i)
        check(Counter(line.split()[0] for line in lines) == Counter({'0':r['pothole'],'1':r['speed_bump']}), i)
        r['source_id'] = i
        r['v7_original_label_sha256'] = r['label_sha256']
        r['label_sha256'] = sha(out)
        r['previous_quality_evidence'] = r.pop('evidence')
        r['previous_quality_decision'] = r.pop('decision')
        r['source_training_approval'] = r.pop('training_approval')
        r.update(status='approved', reviewer=team, reviewed_at=date, review_date_basis='release_confirmation',
                 outcome='source_confirmed_negative' if r['negative'] else 'team_accepted',
                 review_reference='team_review.json', version=version)
        if r['negative']:
            r['negative_basis']='desktop_negative_confirmed'
            r['review_date_basis']='release_source_evidence_check'
        for dest in ([full] if s=='test' else [full,subset]):
            save(dest/r['image'],im)
            save(dest/r['label'],out)
        if s!='test':
            taken.append(r)
        counts[s]+=1
    check(counts==Counter(train=2227,val=478,test=476),'splits')
    for folder, items in [(full,records),(subset,taken)]:
        save(folder/'manifest.json',dump(items))
        save(folder/'team_review.json',dump(review))
        save(folder/'data.yaml','train: images/train\nval: images/val\n'+('test: images/test\n' if folder==full else '')+
             'names:\n  0: pothole\n  1: speed_bump\n')
    print(counts, len(taken), checksum(full/'manifest.json'),checksum(subset/'manifest.json'))


if __name__ == '__main__':
    build()
