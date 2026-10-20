import json
import sys
from pathlib import Path
import cv2
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import polygon_valid, write_json
from sam_geometry_v2 import convert, rasterize
from annotator_sam_job import validate_request

def rectangle():
    a=np.zeros((64,96),np.uint8);a[10:40,20:80]=1;return a

def test_exact_rectangle_normalization_iou_roundtrip(tmp_path):
    a=rectangle();p,m=convert(a,a.shape)
    assert m['iou']==1 and m['boundary_max_px']==0 and m['geometry_valid']
    assert np.array_equal(rasterize(p,a.shape),a)
    write_json(tmp_path/'p.json',{'polygon':p,'metrics':m})
    assert json.loads((tmp_path/'p.json').read_text())['polygon']==p
    assert not m['semantic_approval'] and not m['training_approval']
    full=np.ones((64,96),np.uint8)
    _,fm=convert(full,full.shape)
    assert fm['iou']==1 and fm['boundary_max_px']==0 and fm['fidelity_pass']

@pytest.mark.parametrize('kind',['holes','disconnected','tiny','empty','diagonal_touch'])
def test_nonrepresentable_held_without_mask_mutation(kind):
    a=rectangle()
    if kind=='holes': a[20:25,30:35]=0
    if kind=='disconnected': a[50:55,85:90]=1
    if kind=='tiny': a[:]=0;a[1,1]=1
    if kind=='empty': a[:]=0
    if kind=='diagonal_touch': a[:]=0;a[10:20,10:20]=1;a[20:30,20:30]=1
    before=a.copy();p,m=convert(a,a.shape)
    assert m['requires_correction'] and not m['training_approval']
    assert not p and np.array_equal(a,before)

@pytest.mark.parametrize('a,shape',[(np.zeros((3,3)),(4,4)),(np.zeros((3,3,1)),(3,3)),(np.full((3,3),np.nan),(3,3)),(np.full((3,3),.5),(3,3))])
def test_bad_raster(a,shape):
    with pytest.raises(ValueError):convert(a,shape)

@pytest.mark.parametrize('p',[[[0,0],[1,1],[0,1],[1,0]],[[0,0],[1,0],[.5,.5],[1,1],[0,1],[.5,.5]],[[0,0],[1,0],[1,0],[0,1]],[[0,0],[2,0],[0,1]]])
def test_invalid_contour_rejected(p):
    assert not polygon_valid(p)
    with pytest.raises(ValueError):rasterize(p,(64,96))

@pytest.mark.parametrize('box',[[0,0,0,5],[-1,0,5,5],[0,0,100,100],[0,0,float('nan'),5]])
def test_invalid_boxes(box):
    with pytest.raises(ValueError):validate_request({'job_id':'a'*32,'class_id':1,'box':box},(64,96,3))

def test_raw_preservation_exclusive(tmp_path):
    a=rectangle()
    with (tmp_path/'raw.npy').open('xb') as f:np.save(f,a,allow_pickle=False)
    convert(a,a.shape)
    assert np.array_equal(a,np.load(tmp_path/'raw.npy',allow_pickle=False))
    with pytest.raises(FileExistsError):
        with (tmp_path/'raw.npy').open('xb'):pass

def test_selection_deterministic_unique_quotas_and_preserves_holds():
    from sam_m21c_pilot import select
    records=[]
    for source in ('sb_cw_usbv1','speed-bumps-detection'):
        for subtype in ('Speed Bump','Unmarked Bump'):
            for n in range(5):
                records.append(dict(dataset_source=source,source_image_id=f'{source}{subtype}{n}',image=f'{source}/{subtype}/{n}.jpg',width=100,height=100,quarantined=True,similarity_group=f'{source}{subtype}{n}',instances=[dict(instance_id='x',original_class=subtype,box_prompt=[10,10,30+n,30+n])]))
    a=select(records);b=select(list(reversed(records)))
    assert a==b and len(a)==10
    assert sum(c['subtype']=='marked' for c in a)==5
    assert len({c['record']['similarity_group'] for c in a})==10
    assert all(c['record']['quarantined'] for c in a)

@pytest.mark.parametrize('options',[{'min_iou':0},{'min_iou':2},{'min_area':0},{'max_boundary_px':-1}])
def test_invalid_thresholds(options):
    with pytest.raises(ValueError):convert(rectangle(),(64,96),**options)

def test_infer_preserves_unrepresentable_raster_and_legacy(tmp_path):
    from sam_raster_job_v2 import infer
    import torch
    from types import SimpleNamespace
    a=rectangle();a[20:25,30:35]=0
    image=tmp_path/'source.png';cv2.imwrite(str(image),np.zeros((64,96,3),np.uint8))
    class FakeSam:
        def predict(self,*args,**kwargs):
            return [SimpleNamespace(masks=SimpleNamespace(data=torch.tensor(a)[None],xyn=[np.array([[.1,.1],[.9,.1],[.5,.9]])]))]
    p,m,raw,_=infer(FakeSam(),image,[0,0,96,64],tmp_path,'cpu')
    assert not p and m['requires_correction'] and m['holes']==1
    assert np.array_equal(np.load(tmp_path/'raw-model-mask.npy'),a)
    assert np.array_equal(cv2.imread(str(tmp_path/'raw-mask.png'),0)//255,a)
    assert json.loads((tmp_path/'polygon.json').read_text())['metrics']['training_approval'] is False
    assert (tmp_path/'legacy-contour.json').is_file()
