"""Official COCO8-seg plumbing test, never LukkoTumbo training."""
import argparse
import time
from pathlib import Path
from common import ROOT,load_model,write_json

def main():
    import torch
    import yaml
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--name',required=True)
    p.add_argument('--device',default='cpu'); a=p.parse_args()
    destination=ROOT/'experiments'/a.name
    if destination.exists(): raise FileExistsError(destination)
    model=load_model(ROOT/'models/yolo26n-seg.pt',road=False)
    dataset=ROOT/'datasets/raw/coco8-seg'
    if not dataset.exists():
        from ultralytics.utils.downloads import safe_download
        safe_download(url='https://ultralytics.com/assets/coco8-seg.zip',dir=str(ROOT/'datasets/raw'),delete=False)
    from ultralytics.utils import ROOT as ULTRA_ROOT
    data=yaml.safe_load((ULTRA_ROOT/'cfg/datasets/coco8-seg.yaml').read_text(encoding='utf-8'))
    data['path']=str(dataset)
    data.pop('download',None)
    destination.mkdir(parents=True)
    datafile=destination/'data.resolved.yaml'
    datafile.write_text(yaml.safe_dump(data),encoding='utf-8')
    start=time.perf_counter()
    if a.device!='cpu': torch.cuda.reset_peak_memory_stats()
    metrics=model.train(data=str(datafile),epochs=3,imgsz=640,batch=1,device=a.device,
                        workers=0,seed=42,amp=False,project=str(destination),name='run',plots=True)
    write_json(destination/'summary.json',{'purpose':'Official COCO8-seg integration smoke only',
        'elapsed_seconds':time.perf_counter()-start,'metrics':metrics.results_dict,
        'class_metrics':metrics.summary(),'peak_vram_bytes':torch.cuda.max_memory_allocated() if a.device!='cpu' else None,
        'class_box_map50_95':metrics.box.maps,'class_mask_map50_95':metrics.seg.maps,
        'weights_bytes':{f.name:f.stat().st_size for f in (destination/'run/weights').glob('*.pt')}})

if __name__=='__main__': main()
