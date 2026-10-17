import argparse
from pathlib import Path
from common import read_json, CLASSES

def main():
    import cv2
    import numpy as np
    p=argparse.ArgumentParser(); p.add_argument('--record',required=True); p.add_argument('--output',required=True)
    a=p.parse_args()
    if Path(a.output).exists(): raise FileExistsError(a.output)
    r=read_json(a.record); image=cv2.imread(r['image'])
    if image is None: raise ValueError('Unreadable image')
    h,w=image.shape[:2]; overlay=image.copy()
    for obj in r['instances']:
        color=(0,160,255) if obj['class_id']==0 else (80,220,80)
        if len(obj.get('polygon',[]))>=3:
            points=(np.array(obj['polygon'])*[w,h]).astype(np.int32)
            cv2.fillPoly(overlay,[points],color)
        x1,y1,x2,y2=map(int,obj['box'])
        cv2.rectangle(image,(x1,y1),(x2,y2),color,2)
        cv2.putText(image,CLASSES[obj['class_id']]+' / '+r['status'],(x1,max(15,y1-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,color,1)
    output=cv2.addWeighted(image,.65,overlay,.35,0)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(a.output,output): raise IOError('Image output failed')

if __name__=='__main__': main()
