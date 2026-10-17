"""Generate MobileSAM proposals only; human review is mandatory."""
import argparse
from pathlib import Path
from common import read_json, write_json, polygon_valid

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prompts', required=True)
    p.add_argument('--weights', default='models/mobile_sam.pt')
    p.add_argument('--output', required=True)
    p.add_argument('--device', default='cpu')
    a = p.parse_args()
    if Path(a.weights).name not in ('mobile_sam.pt', 'sam2.1_t.pt') or not Path(a.weights).is_file():
        p.error('Local MobileSAM or SAM 2.1 Tiny checkpoint required')
    from ultralytics import SAM
    model = SAM(a.weights)
    record = read_json(a.prompts)
    record['status'] = 'proposed'
    record['mask_model'] = Path(a.weights).name
    for obj in record['instances']:
        result = model.predict(record['image'], bboxes=[obj['box']], device=a.device, verbose=False)[0]
        polygons = [] if result.masks is None else result.masks.xyn
        obj['polygon'] = polygons[0].tolist() if len(polygons) == 1 else []
        obj['review_flags'] = ['human_review_required']
        if not polygon_valid(obj['polygon']):
            obj['review_flags'].append('invalid_polygon')
        if len(polygons) != 1:
            obj['review_flags'].append('ambiguous_mask_count')
    write_json(a.output, record)

if __name__ == '__main__':
    main()
