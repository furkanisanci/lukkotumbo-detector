import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pytest
from common import polygon_valid,label_line,write_json
from convert_annotations import convert
from publish_reviewed import publish

@pytest.mark.parametrize('points',[[],[[0,0],[1,1]],[[0,0],[.5,.5],[1,1]],[[0,0],[1,0],[float('nan'),1]],[[0,0],[2,0],[1,1]]])
def test_invalid_polygons(points): assert not polygon_valid(points)

def test_polygon():
    assert label_line({'class_id':1,'polygon':[[0,0],[1,0],[1,1]]}).startswith('1 ')

def test_box_is_not_polygon(tmp_path):
    xml=tmp_path/'a.xml'
    xml.write_text('<annotation><size><width>10</width><height>10</height></size><object><name>D40</name><bndbox><xmin>1</xmin><ymin>2</ymin><xmax>8</xmax><ymax>9</ymax></bndbox></object></annotation>')
    r=convert(xml,tmp_path/'a.jpg','RDD2022','drive1','train',{'D40':0})
    assert r['instances'][0]['box']==[0,1,8,9]
    assert 'polygon' not in r['instances'][0]
    assert r['instances'][0]['source_class']=='D40'

def test_unreviewed_cannot_publish(tmp_path):
    file=tmp_path/'r.json'; write_json(file,{'status':'proposed'})
    with pytest.raises(ValueError): publish([file],tmp_path/'out')
    assert not (tmp_path/'out').exists()

def test_no_overwrite(tmp_path):
    file=tmp_path/'a.json'; write_json(file,{})
    with pytest.raises(FileExistsError): write_json(file,{'x':1})

def test_numpy_metric_serialization(tmp_path):
    import numpy as np
    from common import read_json
    file=tmp_path/'metric.json'; write_json(file,{'n':np.int64(1),'map':np.float64(.5),'maps':np.array([.1,.2])})
    assert read_json(file)=={'n':1,'map':.5,'maps':[.1,.2]}

def test_failed_serialization_leaves_no_file(tmp_path):
    file=tmp_path/'metric.json'
    with pytest.raises(TypeError): write_json(file,{'bad':object()})
    assert not file.exists()

def test_crossing_polygon_rejected():
    assert not polygon_valid([[0,0],[1,1],[0,1],[.8,0]])

def test_reviewed_round_trip(tmp_path):
    import numpy as np
    import cv2
    from validate_dataset import validate
    records=[]
    for seed,split in enumerate(('train','val','test')):
        image=tmp_path/f'{seed}.png'
        cv2.imwrite(str(image),np.random.default_rng(seed).integers(0,256,(40,40,3),dtype=np.uint8))
        record=tmp_path/f'{seed}.json'
        write_json(record,{'image':str(image),'source':'fixture','source_id':str(seed),'group_id':str(seed),
            'split':split,'status':'approved','reviewer':'test fixture','reviewed_at':'2026-10-13',
            'negative':False,'instances':[{'class_id':cid,'polygon':[[.1,.1],[.8,.1],[.8,.8]]} for cid in (0,1)]})
        records.append(record)
    publish(records,tmp_path/'dataset')
    assert validate(tmp_path/'dataset')['valid']

def test_empty_dataset_fails(tmp_path):
    from validate_dataset import validate
    write_json(tmp_path/'manifest.json',[])
    assert not validate(tmp_path)['valid']

def test_leakage_and_invalid_detection_label(tmp_path):
    import cv2
    import numpy as np
    from validate_dataset import validate
    records=[]
    for split in ('train','val','test'):
        image=tmp_path/'images'/split/'a.png'; image.parent.mkdir(parents=True)
        cv2.imwrite(str(image),np.zeros((16,16,3),dtype=np.uint8))
        label=tmp_path/'labels'/split/'a.txt'; label.parent.mkdir(parents=True)
        label.write_text('0 0.5 0.5 0.2 0.2')
        records.append({'image':image.relative_to(tmp_path).as_posix(),'label':label.relative_to(tmp_path).as_posix(),
            'split':split,'source':'test','group_id':'same_drive','status':'approved','reviewer':'tester','reviewed_at':'2026-10-13'})
    write_json(tmp_path/'manifest.json',records)
    report=validate(tmp_path)
    assert not report['valid']
    assert any('drive/group leakage' in e for e in report['errors'])
    assert any('invalid polygon' in e for e in report['errors'])
