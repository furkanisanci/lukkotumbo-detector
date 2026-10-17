"""Pascal VOC boxes -> provenance-preserving SAM prompts, never fake polygons."""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from common import write_json

def convert(xml, image, source, group, split, mapping):
    tree = ET.parse(xml).getroot()
    width, height = (int(tree.findtext('size/' + key)) for key in ('width', 'height'))
    if min(width, height) <= 0:
        raise ValueError('Invalid image size')
    instances, excluded = [], []
    for index, obj in enumerate(tree.findall('object')):
        name = obj.findtext('name')
        box = [float(obj.findtext('bndbox/' + k)) for k in ('xmin', 'ymin', 'xmax', 'ymax')]
        # VOC is one-based inclusive; SAM uses zero-based image coordinates.
        box = [box[0]-1, box[1]-1, box[2], box[3]]
        if not (0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height):
            raise ValueError('Invalid bounding box')
        record = {'source_class': name, 'source_object_id': index, 'box': box}
        if name in mapping:
            record['class_id'] = mapping[name]
            instances.append(record)
        else:
            excluded.append(record)
    return {'image': str(Path(image).resolve()), 'source': source,
            'source_annotation': str(Path(xml).resolve()), 'source_id': Path(xml).stem,
            'group_id': group, 'split': split, 'width': width, 'height': height,
            'status': 'unreviewed', 'negative': False, 'instances': instances,
            'excluded_objects': excluded}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('xml', 'image', 'source', 'group', 'output'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--split', choices=['train','val','test'], required=True)
    p.add_argument('--mapping', default='{"D40": 0}')
    a = p.parse_args()
    import json
    mapping = json.loads(a.mapping)
    if any(v not in (0,1) for v in mapping.values()):
        p.error('Mapping values must be 0 or 1')
    write_json(a.output, convert(a.xml,a.image,a.source,a.group,a.split,mapping))

if __name__ == '__main__':
    main()
