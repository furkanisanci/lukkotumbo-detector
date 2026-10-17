"""Identify manually supplied ZIPs by checksum; no downloads/extraction/mutations."""
import hashlib
import json
from common import ROOT

def main():
    config=json.loads((ROOT/'configs/dataset_sources.json').read_text(encoding='utf-8'))
    found={}
    for path in (ROOT/'datasets/raw').glob('*.zip'):
        with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        found.setdefault(digest,[]).append(path.relative_to(ROOT).as_posix())
    results=[{'id':s['id'],'sha256':s['sha256'],'matches':found.get(s['sha256'],[])} for s in config['sources']]
    print(json.dumps(results,indent=2))
    if any(len(r['matches'])!=1 for r in results):raise SystemExit('Each source archive must have exactly one checksum match')

if __name__=='__main__':main()
