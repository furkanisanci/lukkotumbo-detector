"""Read-only historical and frozen-pilot analysis; exclusive sidecar output."""
import json
from collections import Counter
import numpy as np
from common import ROOT, write_json
from annotator_sam_job import normalize_proposal
from sam_geometry_v2 import rasterize
from sam_m21c_pilot import OUT, snapshot


def main():
    historical=json.loads((OUT/'historical-audit.json').read_text())
    details=[]
    for entry in historical:
        folder=ROOT/'.runtime/annotator-jobs'/entry['job']
        p=json.loads((folder/'sam-proposal.json').read_text())['instances'][0]['polygon']
        clean=[]
        for v in p:
            if not clean or v!=clean[-1]:clean.append(v)
        if len(clean)>1 and clean[0]==clean[-1]:clean.pop()
        edges=Counter((tuple(clean[i]),tuple(clean[(i+1)%len(clean)])) for i in range(len(clean)))
        reverse=sum(1 for (a,b) in edges if a!=b and (b,a) in edges)//2
        norm_bad=any(not np.isfinite(v) or not 0<=v<=1 for point in p for v in point)
        a=np.array(clean);proper=False
        # Strict crossings separately from repeated endpoints / retraced edges.
        if len(a)>2:
            c=a;d=np.roll(a,-1,axis=0)
            cross=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0]
            for i in range(len(a)):
                b=d[i];v=b-a[i]
                x=cross(v,c-a[i]);y=cross(v,d-a[i]);z=cross(d-c,a[i]-c);t=cross(d-c,b-c)
                if np.any((x*y < -1e-18)&(z*t < -1e-18)):proper=True;break
        details.append(dict(**entry,retraced_edge_pairs=reverse,proper_crossing=proper,normalization_invalid=norm_bad,
            artifact_mtime=(folder/'sam-proposal.json').stat().st_mtime))
    chronological=sorted(details,key=lambda e:e['artifact_mtime'])
    first=chronological[:47]
    comparable=[]
    results=json.loads((OUT/'results.json').read_text())['results']
    for r in results:
        folder=OUT/f"case-{r['case']:02d}"
        raw=np.load(folder/'raw-model-mask.npy',allow_pickle=False).astype(bool)
        legacy=json.loads((folder/'legacy-contour.json').read_text())['polygon']
        try:
            p,flags,hold=normalize_proposal(legacy,raw.shape[1],raw.shape[0])
            rendered=rasterize(p,raw.shape).astype(bool)
            iou=float((raw&rendered).sum()/(raw|rendered).sum())
            old=dict(valid=True,iou=iou,correction_hold=hold,vertices=len(p))
        except ValueError:old=dict(valid=False,iou=None)
        comparable.append(dict(case=r['case'],legacy=old,new_geometry_valid=r['metrics']['geometry_valid'],new_fidelity_pass=r['metrics']['fidelity_pass']))
    out=dict(historical=details,chronological_first47=dict(results=sum(e['has_result'] for e in first),
        rejected=sum(not e['has_result'] for e in first),unique_success_images=len(set(e['source_image_id'] for e in first if e['has_result'])),
        caveat='Chronology inferred from artifact mtimes and matches old report; immutable run membership file absent'),
        later_jobs=[e['job'] for e in chronological[47:]],comparable=comparable,
        preserved=json.loads((OUT/'preservation-before.json').read_text())==snapshot(),
        semantic_visual_observations={'1':'thin painted strip; verify full bump extent',
            '2':'partial painted crossing/road region; confirm source semantics',
            '3':'main painted bump plus islands', '4':'painted bump; foreground finger/occlusion',
            '5':'painted bump plus specks/holes', '6':'strong glare, fragmented mask',
            '7':'large road band, semantic extent uncertain; visually related scene to case6',
            '8':'rough earth road, fragmented bump region', '9':'oblique view, fragmented road band',
            '10':'foreground road band, noisy mask; verify bump extent'},
        semantic_observations_are_human_approval=False)
    write_json(OUT/'geometry-evidence.json',out)
    print('Historical',len(details),'first47',out['chronological_first47'])
    print('Rejected categories',Counter((d['duplicate_nonadjacent'],bool(d['retraced_edge_pairs']),d['proper_crossing']) for d in details if not d['has_result']))
    print('Comparable',comparable)
    print('Preserved',out['preserved'])


if __name__=='__main__':main()
