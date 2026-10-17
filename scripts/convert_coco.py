"""COCO polygon annotations -> review records; bbox/RLE never masquerade as polygons."""
import argparse
from pathlib import Path
from common import read_json,write_json,polygon_valid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--annotations',required=True); p.add_argument('--images',required=True)
    p.add_argument('--output',required=True); p.add_argument('--source',required=True)
    p.add_argument('--groups',required=True,help='JSON: image source ID -> drive/group ID')
    p.add_argument('--split',choices=['train','val','test'],required=True)
    p.add_argument('--mapping',required=True,help='JSON source category name -> 0/1')
    a=p.parse_args(); import json
    mapping=json.loads(a.mapping); groups=read_json(a.groups); data=read_json(a.annotations)
    categories={c['id']:c['name'] for c in data['categories']}
    if any(v not in (0,1) for v in mapping.values()): p.error('Invalid class mapping')
    output=Path(a.output)
    if output.exists(): raise FileExistsError(output)
    prepared=[]
    for image in data['images']:
        w,h=image['width'],image['height']
        if min(w,h)<=0: raise ValueError('Invalid dimensions')
        group=groups[str(image['id'])]
        path=(Path(a.images)/image['file_name']).resolve()
        if not path.is_relative_to(Path(a.images).resolve()): raise ValueError('Unsafe image path')
        instances=[]; excluded=[]
        for obj in data['annotations']:
            if obj['image_id']!=image['id']: continue
            name=categories[obj['category_id']]
            if name not in mapping:
                excluded.append({'source_class':name,'source_object_id':obj['id']}); continue
            segment=obj.get('segmentation')
            if not isinstance(segment,list) or len(segment)!=1:
                raise ValueError('RLE/multipart/box-only instance requires explicit mask conversion and review')
            coords=segment[0]
            if len(coords)%2: raise ValueError('Odd polygon coordinate count')
            points=[[coords[i]/w,coords[i+1]/h] for i in range(0,len(coords),2)]
            if not polygon_valid(points): raise ValueError('Invalid polygon')
            x,y,bw,bh=obj['bbox']
            instances.append({'source_class':name,'source_object_id':obj['id'],'class_id':mapping[name],
                              'box':[x,y,x+bw,y+bh],'polygon':points})
        prepared.append({'image':str(path),'source':a.source,'source_id':str(image['id']),
            'source_annotation':str(Path(a.annotations).resolve()),'group_id':group,'split':a.split,
            'width':w,'height':h,'status':'unreviewed','negative':False,
            'instances':instances,'excluded_objects':excluded})
    output.mkdir(parents=True)
    for i,r in enumerate(prepared): write_json(output/f'{i:06d}.json',r)

if __name__=='__main__': main()
