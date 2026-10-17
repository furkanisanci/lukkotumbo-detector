"""Offline M1 verification in the independent root; no training or downloads."""
import importlib.metadata
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from common import ROOT,write_json,load_model

def run(args,log,expected=0):
    process=subprocess.run([sys.executable,'-B',*args],cwd=ROOT,env=os.environ.copy(),capture_output=True,text=True,encoding='utf-8',errors='replace')
    text=process.stdout+process.stderr
    with (ROOT/'reports'/log).open('x',encoding='utf-8') as handle:handle.write(text)
    if process.returncode!=expected:
        raise RuntimeError(f'{log}: expected exit {expected}, got {process.returncode}')
    return text

def main():
    import cv2
    import numpy as np
    import torch
    import ultralytics
    import ultralytics.utils as utils
    from ultralytics import SAM
    from validate_dataset import validate
    result={'checks':{},'training_started':False,'dataset_downloaded':False}
    try:
        assert ROOT==Path.cwd().resolve()
        assert Path(sys.executable).resolve().is_relative_to(ROOT)
        assert Path(sys.base_prefix).resolve().is_relative_to(ROOT)
        assert all(Path(p).resolve().is_relative_to(ROOT) for p in sys.path if p)
        import site
        assert not site.ENABLE_USER_SITE
        result['environment']={'python':sys.version,'executable':sys.executable,'prefix':sys.prefix,
            'base_prefix':sys.base_prefix,'torch':torch.__version__,'torchvision':importlib.metadata.version('torchvision'),
            'ultralytics':ultralytics.__version__,'cuda_runtime':torch.version.cuda,
            'config':os.environ['YOLO_CONFIG_DIR'],'temp':os.environ['TEMP']}
        locked=[]
        for line in (ROOT/'requirements.lock.txt').read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():continue
            package,expected=line.split('==');actual=importlib.metadata.version(package)
            assert actual==expected,(package,actual,expected)
            locked.append({'package':package,'version':actual})
        result['locked_packages']=locked
        result['checks']['lock_versions']='passed: '+str(len(locked))
        for attr,relative in [('DATASETS_DIR','datasets/raw'),('WEIGHTS_DIR','models'),('RUNS_DIR','experiments')]:
            assert getattr(utils,attr).resolve()==(ROOT/relative).resolve()
        assert Path(utils.SETTINGS_FILE).resolve().is_relative_to(ROOT)
        result['checks']['runtime_paths']='passed: fresh settings and frozen import-time paths inside root'
        # Deliberately invalid accesses must fail before reading or altering files.
        for location in [ROOT.parent/'outside-root-probe.txt',ROOT.parent/'external-data/probe.txt']:
            try:
                location.open('a')
            except PermissionError:pass
            else:raise AssertionError('Outside-root runtime write allowed')
        try:(ROOT/'configs/train.yaml').open('a')
        except PermissionError:pass
        else:raise AssertionError('Preserved config mutation allowed')
        result['checks']['runtime_boundary']='passed: outside-root and preserved-file writes denied'
        text=run(['-m','pytest','tests/test_foundation.py','-q','-p','no:cacheprovider','--basetemp',str(ROOT/'.runtime/isolation-pytest-new')],
                 'isolation-pytest.log')
        assert '15 passed' in text
        result['checks']['m1_tests']='15 passed'
        assert torch.cuda.is_available()
        tensor=torch.ones((8,8),device='cuda');total=float((tensor@tensor).sum().item())
        torch.cuda.synchronize();assert total==512.0
        prop=torch.cuda.get_device_properties(0)
        result['gpu']={'name':prop.name,'vram_bytes':prop.total_memory,'matmul_sum':total}
        result['checks']['cuda']='passed'
        model=load_model(ROOT/'models/yolo26n-seg.pt',road=False)
        assert model.task=='segment'
        result['yolo']={'parameters':sum(p.numel() for p in model.model.parameters()),'classes':len(model.names)}
        result['checks']['yolo_load']='passed'
        image=ROOT/'datasets/raw/coco8-seg/images/val/000000000036.jpg'
        frame=cv2.imread(str(image));assert frame is not None
        h,w=frame.shape[:2]
        sam=SAM(str(ROOT/'models/mobile_sam.pt'))
        started=time.perf_counter()
        masks=sam.predict(str(image),bboxes=[[0,0,w,h]],device='cpu',verbose=False)[0].masks
        assert masks is not None and len(masks.xyn)==1
        polygon=masks.xyn[0];assert len(polygon)>=3 and np.isfinite(polygon).all()
        result['sam']={'vertices':len(polygon),'elapsed_seconds':time.perf_counter()-started,
            'scope':'Generic COCO image, no road labels or human mask approval'}
        output=ROOT/'experiments/isolation-sam'
        if output.exists():raise FileExistsError(output)
        output.mkdir()
        overlay=frame.copy();cv2.fillPoly(overlay,[(polygon*[w,h]).astype(np.int32)],(0,180,255))
        assert cv2.imwrite(str(output/'overlay.jpg'),cv2.addWeighted(frame,.6,overlay,.4,0))
        result['checks']['mobilesam_mask']='passed'
        run(['scripts/predict.py','--weights','models/yolo26n-seg.pt','--source',str(image),
             '--output','experiments/isolation-image','--device','0','--generic-demo'],'isolation-image.log')
        rows=[json.loads(line) for line in (ROOT/'experiments/isolation-image/frames.jsonl').read_text().splitlines()]
        assert len(rows)==1 and rows[0]['generic_demo'] and len(rows[0]['objects'])>0
        assert cv2.imread(str(ROOT/'experiments/isolation-image/prediction.jpg')) is not None
        result['checks']['coco8_image']='passed'
        result['image_objects']=[obj['class'] for obj in rows[0]['objects']]
        run(['scripts/predict.py','--weights','models/yolo26n-seg.pt',
             '--source','experiments/integration-inputs/official-image-repeat.mp4',
             '--output','experiments/isolation-video','--device','0','--generic-demo'],'isolation-video.log')
        capture=cv2.VideoCapture(str(ROOT/'experiments/isolation-video/prediction.mp4'));count=0
        while True:
            ok,decoded=capture.read()
            if not ok:break
            count+=1
        capture.release()
        video_rows=[json.loads(line) for line in (ROOT/'experiments/isolation-video/frames.jsonl').read_text().splitlines()]
        assert count==len(video_rows)==3
        result['checks']['video']='passed: 3 decoded frames and 3 JSONL records'
        dataset=validate(ROOT/'datasets/processed')
        assert dataset['valid'] is False and dataset['errors']==['manifest.json missing']
        result['dataset']=dataset
        result['checks']['dataset_guard']='passed: empty real road dataset rejected; positive/negative fixtures covered by M1 tests'
        text=run(['scripts/train.py','--name','isolation-training-must-not-start'],'isolation-training-guard.log',expected=1)
        assert 'manifest.json missing' in text
        assert not (ROOT/'experiments/isolation-training-must-not-start').exists()
        result['checks']['training_guard']='passed: stopped before model training'
        text=run(['scripts/predict.py','--weights','models/yolo26n-seg.pt','--source',str(image),
                  '--output','experiments/isolation-road-must-not-start'],'isolation-class-guard.log',expected=1)
        assert 'verified pothole/speed_bump class mapping' in text
        assert not (ROOT/'experiments/isolation-road-must-not-start').exists()
        result['checks']['road_class_guard']='passed: generic COCO weights rejected for road inference'
        result['success']=True
    except Exception as error:
        result['success']=False
        result['error']=f'{type(error).__name__}: {error}'
        raise
    finally:
        write_json(ROOT/'reports/isolation-verification.json',result)
    print(json.dumps(result['checks'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
