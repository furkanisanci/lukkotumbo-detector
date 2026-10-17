import argparse
import json
import time
from pathlib import Path
from common import load_model

def main():
    import cv2
    import torch
    p=argparse.ArgumentParser()
    p.add_argument('--weights',required=True); p.add_argument('--source',required=True)
    p.add_argument('--output',required=True); p.add_argument('--device',default='cpu')
    p.add_argument('--generic-demo',action='store_true')
    p.add_argument('--max-frames',type=int,default=0)
    a=p.parse_args(); out=Path(a.output)
    if out.exists(): raise FileExistsError(out)
    model=load_model(a.weights,road=not a.generic_demo)
    out.mkdir(parents=True)
    source=int(a.source) if a.source.isdecimal() else a.source
    image=None if isinstance(source,int) else cv2.imread(source)
    capture=None if image is not None else cv2.VideoCapture(source)
    if capture is not None and not capture.isOpened(): raise ValueError('Cannot open source')
    writer=None; index=0
    try:
        with (out/'frames.jsonl').open('x',encoding='utf-8') as log:
            while True:
                if image is not None: frame=image
                else:
                    ok,frame=capture.read()
                    if not ok: break
                if a.device!='cpu': torch.cuda.synchronize()
                start=time.perf_counter()
                r=model.predict(frame,imgsz=640,rect=False,device=a.device,verbose=False)[0]
                if a.device!='cpu': torch.cuda.synchronize()
                elapsed=(time.perf_counter()-start)*1000
                rendered=r.plot()
                cv2.putText(rendered,f'{elapsed:.1f} ms',(10,25),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,255,255),2)
                objects=[]
                for i,box in enumerate(r.boxes):
                    objects.append({'class':r.names[int(box.cls.item())],'confidence':float(box.conf.item()),
                        'box':box.xyxy[0].tolist(),'polygon':r.masks.xyn[i].tolist() if r.masks is not None else None})
                log.write(json.dumps({'frame':index,'pipeline_ms':elapsed,'stages_ms':r.speed,
                                      'generic_demo':a.generic_demo,'objects':objects})+'\n')
                if image is not None:
                    if not cv2.imwrite(str(out/'prediction.jpg'),rendered): raise IOError('Save failed')
                    break
                if writer is None:
                    fps=capture.get(cv2.CAP_PROP_FPS)
                    fps=fps if 0<fps<240 else 30
                    writer=cv2.VideoWriter(str(out/'prediction.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),fps,
                                           (frame.shape[1],frame.shape[0]))
                    if not writer.isOpened(): raise IOError('Video writer failed')
                writer.write(rendered); index+=1
                if a.max_frames and index>=a.max_frames: break
    finally:
        if capture is not None: capture.release()
        if writer is not None: writer.release()

if __name__=='__main__': main()
