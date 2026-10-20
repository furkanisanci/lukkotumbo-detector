"""Frozen ten-image, review-only pilot. No retry/substitution/training."""
import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
from common import ROOT, write_json, polygon_valid
from annotator_sam_job import normalize_proposal, validate_request
from sam_raster_job_v2 import infer, save_png

OUT = ROOT/'datasets/staging/sam-m21c-v2-20261020'
SOURCE = ROOT/'datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json'


def select(records):
    chosen=[];families=set()
    # Fixed source/subtype quotas, sorted bbox-size quantiles for size variety.
    for subtype in ('marked','unmarked'):
        for source,n in (('sb_cw_usbv1',3 if subtype=='marked' else 2),('speed-bumps-detection',2 if subtype=='marked' else 3)):
            candidates=[]
            for r in records:
                if source not in r['dataset_source']:continue
                for i in r['instances']:
                    label=i.get('original_class','').lower()
                    if ('unmarked' in label)!=(subtype=='unmarked'):continue
                    b=i['box_prompt'];validate_request(dict(job_id='a'*32,class_id=1,box=b),(r['height'],r['width']))
                    ratio=(b[2]-b[0])*(b[3]-b[1])/(r['width']*r['height'])
                    if ratio<=.001:continue
                    key=hashlib.sha256(('m21c-v2|'+r['image']+'|'+i['instance_id']).encode()).hexdigest()
                    candidates.append((ratio,key,r,i))
            candidates.sort(key=lambda x:(x[0],x[1]))
            for q in np.linspace(.15,.85,n):
                target=int(q*(len(candidates)-1))
                ordered=sorted(range(len(candidates)),key=lambda k:(abs(k-target),candidates[k][1]))
                for k in ordered:
                    _,_,r,i=candidates[k];family=r.get('similarity_group') or r['source_image_id'].split('.rf.')[0]
                    # Also exclude the same pre-Roboflow family even if group metadata differs.
                    stem=r['dataset_source']+':'+r['source_image_id'].split('.rf.')[0]
                    if family in families or stem in families:continue
                    families.update((family,stem))
                    chosen.append(dict(subtype=subtype,record=copy.deepcopy(r),instance_id=i['instance_id'],quantile=float(q)))
                    break
                else:raise ValueError('Insufficient independent families')
    return chosen


def audit():
    jobs=[]
    for folder in sorted((ROOT/'.runtime/annotator-jobs').iterdir()):
        p=folder/'sam-proposal.json'
        if not p.is_file():continue
        data=json.loads(p.read_text(encoding='utf-8-sig'));instances=data.get('instances',[])
        if not instances:continue
        points=instances[0].get('polygon',[])
        clean=[]
        for v in points:
            if not clean or v!=clean[-1]:clean.append(v)
        if len(clean)>1 and clean[0]==clean[-1]:clean.pop()
        result=folder/'result.json'
        request=json.loads((folder/'request.json').read_text(encoding='utf-8-sig'))
        frame=cv2.imread(str(ROOT/request['image']))
        try: normalize_proposal(points,frame.shape[1],frame.shape[0]);replay='valid'
        except (ValueError,cv2.error):replay='invalid'
        jobs.append(dict(job=folder.name,source_image_id=request['source_image_id'],has_result=result.is_file(),
            vertices=len(points),distinct_vertices=len(set(map(tuple,clean))),
            duplicate_nonadjacent=len(set(map(tuple,clean)))<len(clean),raw_contour_valid=polygon_valid(clean),
            raw_raster_available=any(folder.glob('raw*mask*')),replay_unit_dimensions=replay,
            stage='result_serialized' if result.is_file() else 'post_inference_geometry_rejection',
            conversion_version=data.get('conversion_version','legacy')))
    return jobs


def snapshot():
    paths=list((ROOT/'datasets/raw').glob('*.zip'))+list((ROOT/'annotations/desktop-review').rglob('*.json'))
    paths += [SOURCE,ROOT/'models/mobile_sam.pt',ROOT/'models/yolo26n-seg.pt']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def prepare():
    OUT.mkdir(parents=True,exist_ok=False)
    write_json(OUT/'preservation-before.json',snapshot())
    write_json(OUT/'historical-audit.json',audit())
    selected=select(json.loads(SOURCE.read_text(encoding='utf-8'))['records'])
    write_json(OUT/'selection.json',dict(seed='m21c-v2',policy='fixed source/subtype quotas; bbox-area quantiles .15-.85; SHA256 tie break; unique similarity groups and source stems; no failure replacement; quarantine retained',cases=selected))
    print('Frozen',len(selected),'cases in',OUT.relative_to(ROOT))


def run():
    import torch
    from ultralytics import SAM
    selected=json.loads((OUT/'selection.json').read_text())['cases']
    if len(selected)!=10:raise ValueError('Exactly ten cases required')
    write_json(OUT/'run-started.json',dict(cases=10,training=False))
    model=SAM(str(ROOT/'models/mobile_sam.pt'))
    torch.cuda.reset_peak_memory_stats()
    results=[];records=[];tiles=[]
    for index,case in enumerate(selected,1):
        r=case['record'];obj=next(i for i in r['instances'] if i['instance_id']==case['instance_id'])
        folder=OUT/f'case-{index:02d}';folder.mkdir(exist_ok=False)
        write_json(folder/'source.json',case)
        info=dict(case=index,subtype=case['subtype'],source_image_id=r['source_image_id'],dataset=r['dataset_source'],
            original_class=obj['original_class'],class_id=1,box=obj['box_prompt'],training_approval=False,semantic_approval=False)
        frame=cv2.imread(str(ROOT/r['image']));points=[]
        try:
            points,metrics,raw,legacy=infer(model,ROOT/r['image'],obj['box_prompt'],folder)
            try:normalize_proposal(legacy,r['width'],r['height']);legacy_valid=True
            except ValueError:legacy_valid=False
            info.update(metrics=metrics,legacy_conversion_valid=legacy_valid,status='needs_correction' if metrics['requires_correction'] else 'pending_review')
            obj.update(raw_overlay=(folder/'raw-overlay.png').relative_to(ROOT).as_posix(),raw_mask=(folder/'raw-mask.png').relative_to(ROOT).as_posix(),geometry_metrics=metrics)
            tint=frame.copy();tint[raw!=0]=(180,40,180);frame=cv2.addWeighted(frame,.65,tint,.35,0)
        except Exception as e:
            info.update(status='needs_correction',failure_type=type(e).__name__,failure_reason=str(e))
        obj.update(polygon_points=[dict(x=x,y=y) for x,y in points],requires_correction=info['status']=='needs_correction',is_proposal=True,review_status='pending_review')
        r['correction_required']=r.get('correction_required',False) or obj['requires_correction']
        r['review_status']=info['status'];r['sam_pilot']=dict(case=index,subtype=case['subtype'],**{k:v for k,v in info.items() if k not in ('case','subtype')})
        # Original boxes remain on every instance; unmapped source instances stay prompts.
        if points:cv2.polylines(frame,[np.rint(np.array(points)*[r['width'],r['height']]).astype(np.int32)],True,(0,255,0),2)
        b=list(map(round,obj['box_prompt']));cv2.rectangle(frame,tuple(b[:2]),tuple(b[2:]),(0,220,255),2)
        cv2.putText(frame,f"{index:02d} {case['subtype']} {info['status']}",(8,22),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
        save_png(folder/'comparison.png',frame)
        tile=cv2.resize(frame,(480,320));tiles.append(tile)
        write_json(folder/'result.json',info);results.append(info);records.append(r)
        print(index,case['subtype'],info['status'],info.get('metrics',{}).get('iou'),flush=True)
    save_png(OUT/'contact-sheet.png',np.concatenate([np.concatenate(tiles[i:i+2],axis=1) for i in range(0,10,2)],axis=0))
    write_json(OUT/'desktop-manifest.json',dict(schema_version=1,classes_file='configs/annotation_classes.json',records=records))
    write_json(OUT/'results.json',dict(results=results,peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),training_approval=False))
    before=json.loads((OUT/'preservation-before.json').read_text());after=snapshot()
    write_json(OUT/'preservation-after.json',dict(hashes=after,unchanged=before==after))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
