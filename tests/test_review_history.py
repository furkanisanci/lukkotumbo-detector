import hashlib
import json
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import export_review_history as export
import restore_review_history as restore


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(restore,'ROOT',tmp_path)
    (tmp_path/'images').mkdir();(tmp_path/'images/a.png').write_bytes(b'synthetic')
    (tmp_path/'images/a.txt').write_text('original')
    record={'dataset_source':'synthetic','source_image_id':'one','image':'images/a.png','source_annotation':'images/a.txt','original_annotation':'original','annotation_version':1}
    (tmp_path/'manifest.json').write_text(json.dumps({'records':[record]}))
    base=tmp_path/'history';(base/'revisions').mkdir(parents=True)
    content=json.dumps(record).encode();(base/'revisions/a.json').write_bytes(content)
    index={'entries':[{'portable_file':'revisions/a.json','portable_sha256':hashlib.sha256(content).hexdigest()}]}
    (base/'index.json').write_text(json.dumps(index))
    return base,tmp_path/'manifest.json',record


def test_portable_review_keeps_decisions_and_geometry(monkeypatch,tmp_path):
    monkeypatch.setattr(export,'ROOT',tmp_path)
    value={'image':str(tmp_path/'images/a.png'),'review_status':'reviewed','polygon_points':[{'x':.2,'y':.7}]}
    out=export.portable(value)
    assert out['image']=='images/a.png' and out['polygon_points']==value['polygon_points'] and out['review_status']=='reviewed'
    target=tmp_path/'portable.json';export.write_portable(target,out)
    assert b'\r\n' not in target.read_bytes() and json.loads(target.read_bytes())==out


def test_restore_preflight_writes_nothing(tmp_path,monkeypatch):
    base,manifest,record=fixture(tmp_path,monkeypatch)
    jobs=restore.prepare(base/'index.json',manifest)
    assert len(jobs)==1 and not jobs[0][0].exists() and jobs[0][1]['original_annotation']=='original'


def test_restore_checksum_and_traversal_rejected(tmp_path,monkeypatch):
    base,manifest,record=fixture(tmp_path,monkeypatch)
    (base/'revisions/a.json').write_text('{}')
    with pytest.raises(ValueError):restore.prepare(base/'index.json',manifest)
    index={'entries':[{'portable_file':'../manifest.json','portable_sha256':'invalid'}]}
    (base/'index.json').write_text(json.dumps(index))
    with pytest.raises(ValueError):restore.prepare(base/'index.json',manifest)


def test_existing_revision_never_overwritten(tmp_path,monkeypatch):
    base,manifest,record=fixture(tmp_path,monkeypatch)
    destination,_=restore.prepare(base/'index.json',manifest)[0];destination.parent.mkdir(parents=True);destination.write_text('preserve me')
    with pytest.raises(FileExistsError):restore.prepare(base/'index.json',manifest)
    assert destination.read_text()=='preserve me'
