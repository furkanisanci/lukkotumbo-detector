import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
(ROOT / '.runtime' / 'ultralytics' / 'Ultralytics').mkdir(parents=True, exist_ok=True)
os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / '.runtime' / 'ultralytics'))
CLASSES = {0: 'pothole', 1: 'speed_bump'}

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write_json(path, data):
    def scalar(value):
        if hasattr(value,'tolist'): return value.tolist()
        if hasattr(value,'item'): return value.item()
        raise TypeError(f'Unsupported JSON type: {type(value).__name__}')
    serialized=json.dumps(data,ensure_ascii=False,indent=2,default=scalar,allow_nan=False)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        handle.write(serialized)

def polygon_valid(points):
    if len(points) < 3 or any(len(p) != 2 for p in points):
        return False
    if any(not math.isfinite(v) or not 0 <= v <= 1 for p in points for v in p):
        return False
    if len(set(tuple(p) for p in points)) < 3:
        return False
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def intersects(a,b,c,d):
        x,y,z,t=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
        if x*y<0 and z*t<0: return True
        for value,p,u,v in ((x,c,a,b),(y,d,a,b),(z,a,c,d),(t,b,c,d)):
            if abs(value)<1e-12 and min(u[0],v[0])<=p[0]<=max(u[0],v[0]) and min(u[1],v[1])<=p[1]<=max(u[1],v[1]):
                return True
        return False
    for i in range(len(points)):
        for j in range(i+1,len(points)):
            if j==i+1 or (i==0 and j==len(points)-1): continue
            if intersects(points[i],points[(i+1)%len(points)],points[j],points[(j+1)%len(points)]):
                return False
    area = abs(sum(points[i][0] * points[(i+1)%len(points)][1] -
                   points[(i+1)%len(points)][0] * points[i][1] for i in range(len(points))))
    return area > 1e-10

def label_line(instance):
    points = instance['polygon']
    cid = instance['class_id']
    if isinstance(cid, bool) or cid not in CLASSES or not polygon_valid(points):
        raise ValueError('Invalid class or polygon')
    return str(cid) + ' ' + ' '.join(f'{v:.8f}' for p in points for v in p)

def load_model(path, road=True):
    from ultralytics import YOLO
    from ultralytics import settings
    settings.update({'weights_dir':str(ROOT/'models'),'datasets_dir':str(ROOT/'datasets/raw'),
                     'runs_dir':str(ROOT/'experiments'),'sync':False})
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError('Local weights required; download explicitly first')
    model = YOLO(str(path), task='segment')
    if model.task != 'segment':
        raise ValueError('Segmentation model required')
    if road and model.names != CLASSES:
        raise ValueError('Weights do not contain verified pothole/speed_bump class mapping')
    return model
