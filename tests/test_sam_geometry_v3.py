import json
import sys
from pathlib import Path
from types import SimpleNamespace
import cv2
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import polygon_valid
from sam_geometry_v2 import convert as convert_v2, rasterize
from sam_geometry_v3 import VERSION, convert
import sam_raster_job_v2
import sam_raster_job_v3

SHAPE=(64,96)
BOX=[20,10,80,40]


def rectangle():
    a=np.zeros(SHAPE,np.uint8);a[10:40,20:80]=1;return a


def test_clean_mask_passes_without_flags():
    points,m=convert(rectangle(),SHAPE,BOX,.95)
    assert polygon_valid(points) and m['version']==VERSION=='raster-v3.0'
    assert m['fidelity_pass'] and m['iou']>.95 and not m['requires_correction'] and not m['reasons']
    assert m['sam_score']==.95 and not m['semantic_approval'] and not m['training_approval']


@pytest.mark.parametrize('kind,raw_reason',[
    ('hole','holes_not_representable_by_single_polygon'),
    ('stray_pixel','disconnected_or_empty_raster'),
    ('both','holes_not_representable_by_single_polygon')])
def test_hole_or_stray_pixel_no_longer_discards_mask(kind,raw_reason):
    a=rectangle()
    if kind in ('hole','both'):a[20:25,30:35]=0
    if kind in ('stray_pixel','both'):a[42,82]=1
    assert convert_v2(a,SHAPE)[0]==[]
    before=a.copy();points,m=convert(a,SHAPE,BOX,.9)
    assert polygon_valid(points) and m['geometry_valid'] and m['iou']>.9 and not m['requires_correction']
    assert raw_reason in m['raw_reasons'] and raw_reason not in m['reasons']
    assert np.array_equal(a,before)


def test_largest_part_kept_and_big_difference_flagged():
    a=np.zeros(SHAPE,np.uint8);a[10:40,20:55]=1;a[10:40,62:80]=1
    points,m=convert(a,SHAPE,BOX,.9)
    r=rasterize(points,SHAPE)
    assert r[25,30]==1 and r[25,70]==0 and m['components']==2
    assert m['iou']<.85 and not m['fidelity_pass'] and m['reasons']==['polygon_differs_from_raw_mask'] and m['requires_correction']


def test_empty_mask_has_no_polygon_and_needs_correction():
    points,m=convert(np.zeros(SHAPE,np.uint8),SHAPE,BOX,.9)
    assert points==[] and not m['geometry_valid'] and not m['fidelity_pass'] and m['requires_correction']
    assert m['reasons']==['no_valid_polygon'] and m['polygon_area']==0


def test_spill_outside_box_is_clipped_to_margin():
    box=[20,10,50,40];points,m=convert(rectangle(),SHAPE,box,.9)
    r=rasterize(points,SHAPE);xs=np.where(r.any(0))[0];ys=np.where(r.any(1))[0]
    assert xs.max()<=50+.10*30+1 and xs.min()>=20-.10*30-1 and ys.max()<=40+.10*30+1
    assert m['reasons']==['polygon_differs_from_raw_mask'] and m['requires_correction']


@pytest.mark.parametrize('score,flag',[(.2,True),(.599,True),(.6,False),(.95,False),(None,False)])
def test_low_score_flags_but_keeps_polygon(score,flag):
    points,m=convert(rectangle(),SHAPE,BOX,score)
    assert polygon_valid(points) and ('low_sam_score' in m['reasons'])==flag==m['requires_correction']


@pytest.mark.parametrize('a,shape',[(np.zeros((3,3)),(4,4)),(np.full((3,3),np.nan),(3,3)),(np.full((3,3),.5),(3,3))])
def test_bad_raster_still_rejected(a,shape):
    with pytest.raises(ValueError):convert(a,shape,[0,0,3,3],.9)


class Array(np.ndarray):
    def detach(self):return self
    def cpu(self):return self
    def numpy(self):return np.asarray(self)


class FakeSam:
    def __init__(self,mask,score):self.mask,self.score,self.calls=mask,score,[]
    def predict(self,image,**kw):
        self.calls.append(kw)
        masks=None if self.mask is None else SimpleNamespace(data=[self.mask.view(Array)],xyn=[np.array([[.2,.2],[.8,.2],[.8,.6]])])
        return [SimpleNamespace(masks=masks,boxes=SimpleNamespace(conf=[self.score]))]


def test_job_keeps_raw_mask_files_and_contract(tmp_path):
    image=tmp_path/'input.png';cv2.imwrite(str(image),np.zeros((*SHAPE,3),np.uint8))
    a=rectangle().astype(bool);a[20:25,30:35]=False
    out={}
    for name,job in (('v2',sam_raster_job_v2),('v3',sam_raster_job_v3)):
        folder=tmp_path/name;folder.mkdir();model=FakeSam(a.copy(),.42)
        out[name]=job.infer(model,image,BOX,folder),sorted(p.name for p in folder.iterdir()),model.calls[0]
        assert np.array_equal(np.load(folder/'raw-model-mask.npy',allow_pickle=False),a)
        assert np.array_equal(cv2.imread(str(folder/'raw-mask.png'),0)>0,a)
    (points,metrics,raw,legacy),files,call=out['v3']
    assert files==out['v2'][1] and len(out['v2'][0])==4 and legacy==out['v2'][0][3]
    assert set(out['v2'][0][1])<=set(metrics) and metrics['raw_sha256']==out['v2'][0][1]['raw_sha256']
    assert call['conf']==1e-6 and call['bboxes']==[BOX] and call['retina_masks'] is True
    assert metrics['sam_score']==pytest.approx(.42) and metrics['reasons']==['low_sam_score'] and np.array_equal(raw,a)
    assert out['v2'][0][0]==[] and polygon_valid(points)
    saved=json.loads((tmp_path/'v3/polygon.json').read_text(encoding='utf-8'))
    assert saved['polygon']==points and saved['metrics']['version']=='raster-v3.0'
    with pytest.raises(FileExistsError):sam_raster_job_v3.infer(FakeSam(a.copy(),.42),image,BOX,tmp_path/'v3')


def test_job_rejects_missing_mask(tmp_path):
    image=tmp_path/'input.png';cv2.imwrite(str(image),np.zeros((*SHAPE,3),np.uint8))
    with pytest.raises(ValueError):sam_raster_job_v3.infer(FakeSam(None,0),image,BOX,tmp_path)


def test_desktop_job_uses_v3():
    source=(Path(__file__).resolve().parents[1]/'scripts/annotator_sam_job.py').read_text(encoding='utf-8')
    assert 'from sam_raster_job_v3 import infer' in source and 'sam_raster_job_v2' not in source
