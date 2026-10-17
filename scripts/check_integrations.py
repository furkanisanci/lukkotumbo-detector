"""Real official image/model integration checks; no road labels produced."""
from pathlib import Path
from common import ROOT,write_json

def main():
    import cv2
    import numpy as np
    from ultralytics import SAM
    image=ROOT/'datasets/raw/coco8-seg/images/val/000000000036.jpg'
    frame=cv2.imread(str(image))
    if frame is None: raise ValueError('Official test image missing')
    h,w=frame.shape[:2]
    model=SAM(str(ROOT/'models/mobile_sam.pt'))
    result=model.predict(str(image),bboxes=[[0,0,w,h]],device='cpu',verbose=False)[0]
    if result.masks is None or len(result.masks.xyn)!=1: raise ValueError('SAM did not return one mask')
    polygon=result.masks.xyn[0]
    overlay=frame.copy(); cv2.fillPoly(overlay,[(polygon*[w,h]).astype(np.int32)],(0,180,255))
    output=ROOT/'experiments/integration-inputs'
    if output.exists(): raise FileExistsError(output)
    output.mkdir(parents=True)
    cv2.imwrite(str(output/'sam-generic-overlay.jpg'),cv2.addWeighted(frame,.6,overlay,.4,0))
    video=cv2.VideoWriter(str(output/'official-image-repeat.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),10,(w,h))
    if not video.isOpened(): raise IOError('Video encoding failed')
    for _ in range(3): video.write(frame)
    video.release()
    write_json(ROOT/'reports/integration_checks.json',{'MobileSAM':'passed: one mask on official COCO image',
        'mask_vertices':len(polygon),'video_input':'three repeated official frames; test only',
        'road_annotations_created':False,'human_mask_quality_review':'not performed'})

if __name__=='__main__': main()
