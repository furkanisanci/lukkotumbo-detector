"""Validate a local desktop manifest without publishing, modifying, or approving data."""
import argparse
import json
from common import ROOT, polygon_valid, write_json
from import_farzad_m21a import local_path

def validate(path):
    data=json.loads(local_path(path).read_text(encoding='utf-8'));errors=[];identities=set();polygons=prompts=0
    if data.get('schema_version')!=1 or data.get('classes_file')!='configs/annotation_classes.json':raise ValueError('Unsupported manifest contract')
    for record in data['records']:
        identity=record['dataset_source']+':'+record['source_image_id']
        if identity in identities:errors.append('duplicate identity: '+identity)
        identities.add(identity)
        for field in ('image','source_annotation'):
            if not local_path(ROOT/record[field]).is_file():errors.append('missing '+field+': '+identity)
        ids=set()
        for instance in record['instances']:
            if instance['instance_id'] in ids:errors.append('duplicate instance: '+identity)
            ids.add(instance['instance_id'])
            if isinstance(instance['class_id'],bool) or instance['class_id'] not in (0,1):errors.append('invalid class: '+identity)
            points=instance['polygon_points']
            if not points and record['source_format']=='detection':prompts+=1;continue
            polygons+=1
            if not polygon_valid([[p['x'],p['y']] for p in points]):errors.append('invalid polygon: '+identity)
        if record.get('review_status')=='approved_for_training' and (record.get('quarantined') or record.get('correction_required') or not record['instances'] or any(not i['polygon_points'] for i in record['instances'])):
            errors.append('invalid approval: '+identity)
    return {'valid':not errors,'records':len(identities),'polygons':polygons,'detection_prompts':prompts,'errors':errors,'data_modified':False,'training_started':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    result=validate(ROOT/a.manifest);write_json(local_path(ROOT/a.output),result);print(json.dumps(result));raise SystemExit(0 if result['valid'] else 1)

if __name__=='__main__':main()
