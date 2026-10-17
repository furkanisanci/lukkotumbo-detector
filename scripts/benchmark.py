"""Local CPU/GPU measurement; no claims about unmeasured embedded devices."""
import argparse
import threading
import time
from pathlib import Path
from common import load_model,write_json

def main():
    import cv2
    import numpy as np
    import psutil
    import torch
    p=argparse.ArgumentParser(); p.add_argument('--weights',required=True)
    p.add_argument('--image',required=True); p.add_argument('--device',default='cpu')
    p.add_argument('--output',required=True); p.add_argument('--iterations',type=int,default=30)
    p.add_argument('--generic-demo',action='store_true')
    a=p.parse_args()
    if a.iterations<2: p.error('At least two iterations required')
    process=psutil.Process(); peak=[process.memory_info().rss]; stop=threading.Event()
    def sample():
        while not stop.wait(.01): peak[0]=max(peak[0],process.memory_info().rss)
    monitor=threading.Thread(target=sample,daemon=True); monitor.start()
    start=time.perf_counter(); model=load_model(a.weights,road=not a.generic_demo)
    load_ms=(time.perf_counter()-start)*1000
    start=time.perf_counter(); image=cv2.imread(a.image); decode_ms=(time.perf_counter()-start)*1000
    if image is None: raise ValueError('Unreadable image')
    model.predict(image,device=a.device,imgsz=640,rect=False,verbose=False)
    cuda=a.device!='cpu'
    if cuda: torch.cuda.reset_peak_memory_stats()
    total=[]; stages=[]; visualization=[]
    try:
        for _ in range(a.iterations):
            if cuda: torch.cuda.synchronize()
            start=time.perf_counter(); r=model.predict(image,device=a.device,imgsz=640,rect=False,verbose=False)[0]
            if cuda: torch.cuda.synchronize()
            total.append((time.perf_counter()-start)*1000); stages.append(r.speed)
            start=time.perf_counter(); r.plot(); visualization.append((time.perf_counter()-start)*1000)
    finally: stop.set(); monitor.join()
    from ultralytics.utils.torch_utils import get_flops
    write_json(a.output,{'device':a.device,'generic_demo':a.generic_demo,'iterations':a.iterations,'input_size':[640,640],
        'weights_bytes':Path(a.weights).stat().st_size,'parameters':sum(p.numel() for p in model.model.parameters()),
        'gflops':get_flops(model.model,imgsz=640),'load_ms':load_ms,'decode_ms':decode_ms,
        'pipeline_mean_ms':float(np.mean(total)),'pipeline_p95_ms':float(np.percentile(total,95)),
        'fps_without_render':1000/float(np.mean(total)),
        'fps_with_render':1000/float(np.mean(np.array(total)+visualization)),
        'stage_mean_ms':{k:float(np.mean([s[k] for s in stages])) for k in stages[0]},
        'visualization_mean_ms':float(np.mean(visualization)),'peak_sampled_rss_bytes':peak[0],
        'peak_vram_allocated_bytes':torch.cuda.max_memory_allocated() if cuda else None,
        'peak_vram_reserved_bytes':torch.cuda.max_memory_reserved() if cuda else None,
        'note':'Warm-up excluded; RAM sampled every 10 ms; repeated single image; no Pi measurement'})

if __name__=='__main__': main()
