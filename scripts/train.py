import argparse
import time
from pathlib import Path
from common import ROOT, CLASSES, write_json, load_model
from validate_dataset import validate

def main():
    import torch
    import yaml
    p=argparse.ArgumentParser()
    p.add_argument('--data',default=str(ROOT/'configs/data.yaml'))
    p.add_argument('--weights',default=str(ROOT/'models/yolo26n-seg.pt'))
    p.add_argument('--name',required=True)
    a=p.parse_args()
    if Path(a.weights).name!='yolo26n-seg.pt': p.error('M1 requires yolo26n-seg.pt')
    config=yaml.safe_load((ROOT/'configs/train.yaml').read_text(encoding='utf-8'))
    if config['epochs']!=3: p.error('M1 permits only 3 epochs; full training needs separate authorization')
    data=yaml.safe_load(Path(a.data).read_text(encoding='utf-8'))
    if data.get('names')!=CLASSES: p.error('Class mapping mismatch')
    dataset=Path(data['path'])
    if not dataset.is_absolute(): dataset=ROOT/dataset
    report=validate(dataset)
    if not report['valid']: raise ValueError(report['errors'])
    destination=ROOT/'experiments'/a.name
    if destination.exists(): raise FileExistsError(destination)
    model=load_model(a.weights,road=False)
    device=0 if torch.cuda.is_available() else 'cpu'
    if device=='cpu': config['batch']=1
    else: torch.cuda.reset_peak_memory_stats()
    # Resolve dataset explicitly; training never relies on Ultralytics global datasets_dir.
    destination.mkdir(parents=True)
    resolved={**data,'path':str(dataset.resolve())}
    datafile=destination/'data.resolved.yaml'
    datafile.write_text(yaml.safe_dump(resolved),encoding='utf-8')
    start=time.perf_counter()
    metrics=model.train(data=str(datafile),device=device,project=str(destination),name='run',**config)
    write_json(destination/'summary.json',{'elapsed_seconds':time.perf_counter()-start,
        'device':device,'peak_vram_bytes':torch.cuda.max_memory_allocated() if device!= 'cpu' else None,
        'metrics':metrics.results_dict,'class_metrics':metrics.summary(),
        'class_box_map50_95':metrics.box.maps,'class_mask_map50_95':metrics.seg.maps,
        'weights_bytes':{f.name:f.stat().st_size for f in (destination/'run/weights').glob('*.pt')},
        'loss_history':'run/results.csv'})

if __name__=='__main__': main()
