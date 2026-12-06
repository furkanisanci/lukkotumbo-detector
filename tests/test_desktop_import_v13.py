import json
import sys
import zipfile
from pathlib import Path
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import import_desktop_v13 as adapter

@pytest.fixture
def dataset(tmp_path,monkeypatch):
    monkeypatch.setattr(adapter,'ROOT',tmp_path)
    root=tmp_path/'datasets/imports/input';root.mkdir(parents=True)
    return root

def image(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:Image.new('RGB',(32,24),(100,120,130)).save(f,format='PNG')

def text(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:f.write(value)

def test_plain_all_images_no_negative_and_duplicate_names(dataset):
    for name in ['a.png','nested/a.png','empty-label.png']:image(dataset/name)
    text(dataset/'empty-label.txt','')
    preview=adapter.inspect(dataset);manifest,reopened=adapter.register(preview,{})
    data=json.loads(manifest.read_text())
    assert len(data['records'])==3 and len({r['source_image_id'] for r in data['records']})==3
    assert all(not r['negative'] and r['source_format']=='detection' for r in data['records'])
    assert all(not r['instances'] for r in data['records']) and not reopened

@pytest.mark.parametrize('row,kind',[('0 .5 .5 .5 .5','detection'),('0 .1 .1 .8 .1 .5 .8','segmentation')])
def test_yolo_mapping_and_split_and_raw_unchanged(dataset,row,kind):
    image(dataset/'train/images/a.png');label=dataset/'train/labels/a.txt';text(label,row)
    text(dataset/'data.yaml','names: [pothole]\n')
    before=label.read_bytes();preview=adapter.inspect(dataset)
    with pytest.raises(ValueError):adapter.register(preview,{})
    manifest,_=adapter.register(preview,{'0':1});record=json.loads(manifest.read_text())['records'][0]
    assert record['instances'][0]['class_id']==1 and record['instances'][0]['original_class']=='pothole'
    assert record['original_split']=='train' and record['split']=='train' and record['source_format']==kind
    assert label.read_bytes()==before

def test_roboflow_zip_streamed_and_reregister(dataset):
    image(dataset/'original/train/images/a.png');text(dataset/'original/train/labels/a.txt','1 .5 .5 .2 .2');text(dataset/'original/data.yaml','names: {0: pothole, 1: bump}\n')
    archive=dataset/'data.zip'
    with zipfile.ZipFile(archive,'w') as z:
        for p in (dataset/'original').rglob('*'):
            if p.is_file():z.write(p,p.relative_to(dataset/'original').as_posix())
    preview=adapter.inspect(archive);m,_=adapter.register(preview,{'0':0,'1':1});old=m.read_bytes();again,reopened=adapter.register(adapter.inspect(archive),{'0':0,'1':1})
    assert again==m and reopened and again.read_bytes()==old

@pytest.mark.parametrize('name',['../escape.png','/absolute.png','C:/outside.png','train/NUL.txt','a./b.png','a\\..\\b.png'])
def test_zip_paths_rejected_before_extract(dataset,name):
    archive=dataset/'bad.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr(name,b'bad')
    with pytest.raises(ValueError):adapter.inspect(archive)
    assert not list(dataset.glob('extracted-*'))

def test_zip_symlink_and_case_collision(dataset):
    for number,entries in enumerate([[('A.txt',b'a'),('a.txt',b'b')],[('link',b'outside')]]):
        archive=dataset/f'bad{number}.zip'
        with zipfile.ZipFile(archive,'w') as z:
            for name,value in entries:
                info=zipfile.ZipInfo(name)
                if name=='link':info.create_system=3;info.external_attr=0o120777<<16
                z.writestr(info,value)
        with pytest.raises(ValueError):adapter.inspect(archive)

def test_corrupt_image_malformed_labels_missing_labels_accounted(dataset):
    image(dataset/'ok.png');image(dataset/'bad-label.png');text(dataset/'bad-label.txt','0 nan .5 .2 .2\n0 .1 .1 .2')
    text(dataset/'corrupt.png','not an image');text(dataset/'orphan.txt','0 .5 .5 .2 .2')
    preview=adapter.inspect(dataset)
    assert preview['images']==2 and preview['discovered_images']==3 and len(preview['errors'])==1
    assert preview['malformed_labels']==1 and preview['missing_or_empty_labels']==1
    manifest,_=adapter.register(preview,{'0':0});data=json.loads(manifest.read_text())
    assert next(r for r in data['records'] if r['source_image_id']=='bad-label.png')['correction_required']

@pytest.mark.parametrize('mapping',[{'0':4},{'0':True},{'0':None},[]])
def test_bad_mapping(dataset,mapping):
    image(dataset/'a.png');text(dataset/'a.txt','0 .5 .5 .3 .3')
    with pytest.raises(ValueError):adapter.register(adapter.inspect(dataset),mapping)

def test_existing_desktop_manifest_preserves_holds(dataset):
    image(dataset/'a.png');text(dataset/'a.txt','0 .1 .1 .8 .1 .5 .8')
    text(dataset/'manifest.json',json.dumps({'schema_version':1,'classes_file':'configs/annotation_classes.json','records':[{'dataset_source':'existing','source_image_id':'stable','image':'a.png','source_annotation':'a.txt','quarantined':True,'review_status':'rejected','instances':[]}]}))
    p=adapter.inspect(dataset/'manifest.json');manifest,_=adapter.register(p,{})
    record=json.loads(manifest.read_text())['records'][0]
    assert record['quarantined'] and record['review_status']=='rejected' and record['source_image_id']=='stable'

def test_coco_unsupported_and_outside_copy_denied(dataset,tmp_path):
    text(dataset/'coco.json','{"images":[],"annotations":[]}')
    with pytest.raises(ValueError):adapter.inspect(dataset/'coco.json')
    with pytest.raises(ValueError):adapter.inspect(tmp_path)

def test_non_utf8_label_keeps_image_and_correction_hold(dataset):
    image(dataset/'a.png');(dataset/'a.txt').write_bytes(b'\xff\xfe\x80')
    p=adapter.inspect(dataset);assert p['images']==1 and p['malformed_labels']==1
    manifest,_=adapter.register(p,{})
    assert json.loads(manifest.read_text())['records'][0]['correction_required']
    assert (dataset/'a.txt').read_bytes()==b'\xff\xfe\x80'

def test_registration_recovers_reserved_empty_placeholder(dataset):
    image(dataset/'a.png');p=adapter.inspect(dataset)
    import hashlib
    identity=hashlib.sha256(json.dumps({'entries':[(e['relative_image'],e['image_sha256'],e['original_annotation']) for e in p['entries']],'mapping':{},'manifest':None},sort_keys=True).encode()).hexdigest()[:24]
    reserved=adapter.ROOT/'datasets/imports/registered'/identity/'source-labels';reserved.mkdir(parents=True)
    (reserved/(hashlib.sha256(b'a.png').hexdigest()+'.txt')).write_bytes(b'')
    manifest,reopened=adapter.register(p,{})
    assert manifest.exists() and not reopened

def test_zip_excessive_expansion_rejected_before_extraction(dataset):
    archive=dataset/'bomb.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('bomb.txt',b'0'*2_000_000)
    with pytest.raises(ValueError):adapter.inspect(archive)
    assert not list(dataset.glob('extracted-*'))
