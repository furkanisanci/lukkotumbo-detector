"""One offline desktop MobileSAM job, reusing propose_masks.py. No HTTP server."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import time

from common import ROOT, polygon_valid, write_json
from import_farzad_m21a import local_path


def job_path(relative):
    name=str(relative).replace('\\','/')
    if Path(relative).is_absolute() or any(p in ('','..','.') for p in name.split('/')) or ':' in name:
        raise ValueError('Only safe project-relative job paths')
    path=local_path(ROOT/name)
    if not path.is_relative_to(ROOT/'.runtime/annotator-jobs'):
        raise ValueError('Job files must stay in .runtime/annotator-jobs')
    return path


def validate_request(data,frame_shape):
    if not re.fullmatch('[a-f0-9]{32}',data.get('job_id','')):raise ValueError('Invalid job identity')
    cid=data.get('class_id')
    if isinstance(cid,bool) or cid not in (0,1):raise ValueError('Invalid target class ID')
    box=data.get('box',[])
    if len(box)!=4 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in box):raise ValueError('Invalid SAM box')
    h,w=frame_shape[:2]
    if not (0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):raise ValueError('SAM box outside image')
    return cid,box


def normalize_proposal(points,width,height):
    """Remove redundant vertices; bounded pixel simplification remains review-only."""
    import cv2
    import numpy as np
    clean=[]
    for point in points:
        if not clean or point!=clean[-1]:clean.append(point)
    if len(clean)>1 and clean[0]==clean[-1]:clean.pop()
    if polygon_valid(clean):return clean,[],False
    contour=np.array(clean,dtype=np.float32)*[width,height]
    contour=contour.astype(np.float32).reshape(-1,1,2)
    for epsilon in (.5,1.,2.,3.,4.):
        approx=cv2.approxPolyDP(contour,epsilon,True).reshape(-1,2)/[width,height]
        candidate=approx.tolist()
        if polygon_valid(candidate):
            return candidate,[f'source_contour_invalid; simplified_at_{epsilon}_pixel; human_correction_required'],True
    raise ValueError('SAM returned invalid geometry; original contour preserved; proposal rejected')


def run_job(request,output):
    import cv2
    request=job_path(request);output=job_path(output)
    if output.parent!=request.parent or output.name!='result.json' or output.exists():raise ValueError('New result.json required beside request')
    data=json.loads(request.read_text(encoding='utf-8-sig'))
    name=str(data['image']).replace('\\','/')
    if Path(name).is_absolute() or ':' in name or any(p in ('','..','.') for p in name.split('/')):raise ValueError('Unsafe image path')
    image=local_path(ROOT/name)
    if not any(image.is_relative_to(ROOT/p) for p in ('datasets/raw','datasets/staging')):raise ValueError('Image must be in local raw/staging data')
    frame=cv2.imread(str(image))
    if frame is None:raise ValueError('Unreadable image')
    cid,box=validate_request(data,frame.shape)
    weights=local_path(ROOT/'models/mobile_sam.pt')
    if not weights.is_file():raise FileNotFoundError('Local mobile_sam.pt required')
    prompts=request.parent/'prompts.json';result=request.parent/'sam-proposal.json'
    write_json(prompts,{'image':str(image),'source':'annotator-local-job','source_id':data['source_image_id'],
        'group_id':data['source_image_id'],'split':'unassigned','status':'proposed','negative':False,
        'instances':[{'class_id':cid,'box':box}]})
    import propose_masks
    old=sys.argv;started=time.perf_counter()
    try:
        sys.argv=['propose_masks.py','--prompts',str(prompts),'--weights',str(weights),'--device',data.get('device','0'),'--output',str(result)]
        propose_masks.main()
    finally:sys.argv=old
    proposal=json.loads(result.read_text(encoding='utf-8'))['instances'][0]
    points,cleanup_flags,requires_correction=normalize_proposal(proposal['polygon'],frame.shape[1],frame.shape[0])
    write_json(output,{'job_id':data['job_id'],'image':name,'source_image_id':data['source_image_id'],
        'class_id':cid,'box':box,'polygon_points':[{'x':x,'y':y} for x,y in points],
        'review_status':'pending_review','is_proposal':True,'requires_correction':requires_correction,
        'review_flags':proposal['review_flags']+cleanup_flags,
        'elapsed_seconds':time.perf_counter()-started,'training_approval':False})
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request',required=True);parser.add_argument('--output',required=True)
    a=parser.parse_args();run_job(a.request,a.output)
    print('Local MobileSAM proposal completed; pending_review')


if __name__=='__main__':main()
