import argparse
from collections import Counter
from pathlib import Path
from common import write_json

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',required=True); p.add_argument('--output',required=True)
    a=p.parse_args(); files=list(Path(a.root).rglob('*'))
    write_json(a.output,{'files_by_extension':dict(Counter(f.suffix.lower() for f in files if f.is_file())),
                         'bytes':sum(f.stat().st_size for f in files if f.is_file()),
                         'note':'Inventory only; does not certify annotation quality'})

if __name__=='__main__': main()
