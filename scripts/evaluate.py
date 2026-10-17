import argparse
from common import load_model,write_json
from validate_dataset import validate

def main():
    import yaml
    from pathlib import Path
    from common import ROOT
    p=argparse.ArgumentParser(); p.add_argument('--weights',required=True)
    p.add_argument('--data',required=True); p.add_argument('--output',required=True)
    p.add_argument('--device',default='cpu'); p.add_argument('--split',choices=['val','test'],default='test')
    a=p.parse_args(); config=yaml.safe_load(Path(a.data).read_text(encoding='utf-8'))
    root=Path(config['path']); root=root if root.is_absolute() else ROOT/root
    report=validate(root)
    if not report['valid']: raise ValueError(report['errors'])
    run=Path(a.output).with_suffix('')
    if run.exists() or Path(a.output).exists(): raise FileExistsError(run)
    resolved=run.parent/(run.name+'.data.yaml')
    with resolved.open('x',encoding='utf-8') as f: yaml.safe_dump({**config,'path':str(root.resolve())},f)
    metrics=load_model(a.weights).val(data=str(resolved),split=a.split,imgsz=640,device=a.device,
                                    project=str(run.parent),name=run.name)
    write_json(a.output,{'metrics':metrics.results_dict,'class_metrics':metrics.summary(),
                        'class_box_map50_95':metrics.box.maps,'class_mask_map50_95':metrics.seg.maps})

if __name__=='__main__': main()
