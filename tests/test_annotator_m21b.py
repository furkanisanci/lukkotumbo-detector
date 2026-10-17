import json
from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_annotator_m21b import checked_entries,parse_detection,map_source,find_layout,import_review,read_classes,BKTree
from annotator_sam_job import validate_request,job_path,normalize_proposal


def test_exact_repeated_metadata_only(tmp_path):
    p=tmp_path/'data.zip'
    with zipfile.ZipFile(p,'w') as z:
        z.writestr('data.yaml','same');z.writestr('data.yaml','same')
    with zipfile.ZipFile(p) as z:
        entries,repeats=checked_entries(z);assert len(entries)==1 and len(repeats)==1


@pytest.mark.parametrize('name,value',[('data.yaml','different'),('train/images/a.jpg','same')])
def test_conflicting_or_nonmetadata_duplicate_rejected(tmp_path,name,value):
    p=tmp_path/'bad.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr(name,'same');z.writestr(name,value)
    with zipfile.ZipFile(p) as z:
        with pytest.raises(ValueError):checked_entries(z)


def test_detection_mapping_and_bbox_preserves_source():
    cid,box=parse_detection('1 .5 .5 .4 .2',['Speed Bump','Unmarked Bump'])
    assert cid==1 and box==pytest.approx([.3,.4,.7,.6])
    assert map_source('Unmarked Bump')==1 and map_source('Crosswalk') is None
    with pytest.raises(ValueError):map_source('unknown')


@pytest.mark.parametrize('row',['2 .5 .5 .2 .2','0 .5 .5 -1 .3','0 nan .5 .2 .2','0 .99 .5 .8 .2','0 .1 .1 .2 .2 .3 .3'])
def test_invalid_detection_rows(row):
    with pytest.raises(ValueError):parse_detection(row,['Speed Bump','Unmarked Bump'])


@pytest.mark.parametrize('layout',['train/images','images/train'])
def test_both_yolo_layouts(tmp_path,layout):
    (tmp_path/layout).mkdir(parents=True)
    result=find_layout(tmp_path);assert result[0][1]=='train' and result[0][2]==tmp_path/layout


def test_review_import_never_approves_or_clears_hold(tmp_path):
    records=[{'original_source_id':f'train/images/{i}.jpg','dataset_source':'farzad/v1','quarantined':i==0,'correction_required':i==1,'review_status':'quarantined' if i==0 else 'needs_correction' if i==1 else 'pending_review'} for i in range(20)]
    data={'reviewer':'synthetic-test','exported_at':'2026-10-17T00:00:00Z','decisions':[{'source_id':r['original_source_id'],'review_status':'reviewed'} for r in records]}
    p=tmp_path/'review.json';p.write_text(json.dumps(data),encoding='utf-8')
    assert import_review(records,p)['imported']
    assert records[0]['quarantined'] and records[0]['review_status']=='quarantined'
    assert records[1]['review_status']=='needs_correction' and records[1]['human_review_status']=='reviewed'
    assert all(r['review_status']!='approved_for_training' for r in records)


def test_missing_review_is_not_fabricated(tmp_path):
    assert not import_review([],tmp_path/'missing.json')['imported']


def test_bktree_hamming_candidates():
    tree=BKTree();tree.add(0,0);tree.add(3,1);tree.add(255,2)
    assert set(tree.query(0,2))=={0,1}


def test_class_config_matches_training_yaml():
    import yaml
    root=Path(__file__).resolve().parents[1]
    config=yaml.safe_load((root/'configs/data.yaml').read_text())
    assert {v['id']:v['name'] for v in read_classes()}==config['names']


@pytest.mark.parametrize('path',['../escape.json','C:/outside/request.json','datasets/raw/request.json','.runtime/annotator-jobs/../escape.json'])
def test_job_boundary(path):
    with pytest.raises(ValueError):job_path(path)


def test_sam_prompt_remains_class_selected_not_classified():
    data={'job_id':'a'*32,'class_id':1,'box':[10,10,50,60]}
    assert validate_request(data,(100,100,3))==(1,[10,10,50,60])
    with pytest.raises(ValueError):validate_request({**data,'class_id':2},(100,100,3))
    with pytest.raises(ValueError):validate_request({**data,'box':[-1,10,50,60]},(100,100,3))


def test_sam_redundant_closure_is_not_a_fake_mask_approval():
    points,flags,hold=normalize_proposal([[.1,.1],[.9,.1],[.5,.8],[.1,.1]],100,100)
    assert len(points)==3 and not hold and flags==[]
    with pytest.raises(ValueError):normalize_proposal([[.1,.1],[.5,.5],[.9,.9]],100,100)
