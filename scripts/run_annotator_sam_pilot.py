"""Small real box-prompt pilot, no image is signed or published."""
from pathlib import Path
import copy
import json
import uuid

from common import ROOT,write_json
from annotator_sam_job import run_job
from import_farzad_m21a import encoded_image


def main():
    import cv2
    import numpy as np
    import torch
    out=ROOT/'datasets/staging/annotator-m21b-20261017'
    records=json.loads((out/'desktop-manifest.json').read_text(encoding='utf-8'))['records']
    if (out/'sam-pilot-results.json').exists():raise FileExistsError('Pilot outputs already exist')
    selected=[];results=[];failures=[];used=set();torch.cuda.reset_peak_memory_stats()
    for source,names in [('sb_cw_usbv1',['Speed Bump','Unmarked Bump']),('speed-bumps-detection-61eef',['speed-bump','unmarked-speed-bump'])]:
        for name in names:
            candidates=[(r,i) for r in records if source in r['dataset_source'] and not r['quarantined'] for i in r['instances'] if i.get('original_class')==name]
            candidates.sort(key=lambda v:abs((v[1]['box_prompt'][2]-v[1]['box_prompt'][0])*(v[1]['box_prompt'][3]-v[1]['box_prompt'][1])/(v[0]['width']*v[0]['height'])-.10))
            success=False
            for record,obj in candidates[:12]:
                if record['image'] in used:continue
                jobid=uuid.uuid4().hex;folder=ROOT/'.runtime/annotator-jobs'/jobid;folder.mkdir(parents=True)
                write_json(folder/'request.json',{'job_id':jobid,'image':record['image'],'source_image_id':record['source_image_id'],'class_id':1,'box':obj['box_prompt'],'device':'0'})
                try:run_job((folder/'request.json').relative_to(ROOT).as_posix(),(folder/'result.json').relative_to(ROOT).as_posix())
                except ValueError as e:
                    failures.append({'source_image_id':record['source_image_id'],'job':folder.relative_to(ROOT).as_posix(),'reason':str(e)})
                    print('Rejected invalid SAM contour:',record['source_image_id'],flush=True);continue
                result=json.loads((folder/'result.json').read_text(encoding='utf-8'));r=copy.deepcopy(record)
                for instance in r['instances']:
                    if instance['instance_id']==obj['instance_id']:instance.update(polygon_points=result['polygon_points'],review_status='pending_review',is_proposal=True,requires_correction=result['requires_correction'])
                r['correction_required']|=result['requires_correction'];r['review_status']='pending_review'
                selected.append(r);used.add(r['image'])
                frame=cv2.imread(str(ROOT/r['image']));h,w=frame.shape[:2];overlay=frame.copy()
                pts=np.array([[p['x']*w,p['y']*h] for p in result['polygon_points']],dtype=np.int32)
                cv2.fillPoly(overlay,[pts],(80,220,80));render=cv2.addWeighted(frame,.6,overlay,.4,0)
                b=list(map(int,obj['box_prompt']));cv2.rectangle(render,(b[0],b[1]),(b[2],b[3]),(0,200,255),2)
                encoded_image(folder/'overlay.jpg',render)
                results.append({'dataset':record['dataset_source'],'original_class':name,'source_image_id':record['source_image_id'],
                    'job':folder.relative_to(ROOT).as_posix(),'vertices':len(result['polygon_points']),'elapsed_seconds':result['elapsed_seconds'],
                    'review_status':'pending_review','requires_correction':result['requires_correction'],'human_approval':False})
                print('SAM PILOT',name,record['source_image_id'],len(result['polygon_points']),'vertices',flush=True)
                success=True;break
            if not success:failures.append({'class':name,'reason':'No valid proposal within bounded pilot attempts'})
    farzad=[next(r for r in records if r['source_image_id'].startswith(prefix)) for prefix in ['pic-149-','pic-288-']]
    write_json(out/'desktop-pilot-manifest.json',{'schema_version':1,'classes_file':'configs/annotation_classes.json','records':farzad+selected})
    write_json(out/'sam-pilot-results.json',{'results':results,'failures':failures,'peak_cuda_allocated_bytes':torch.cuda.max_memory_allocated(),'training_approval':False})
    print('Valid review-only proposals:',len(results),'failed contour attempts:',len(failures))


if __name__=='__main__':main()
