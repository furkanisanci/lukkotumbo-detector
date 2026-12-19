"""Audit explicit candidate files or Git index blobs; never print secret values."""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

from common import ROOT, write_json

WEIGHTS = {
    'models/yolo26n-seg.pt': '361fbfabab285c3237700b6bb91d7ecfa602cd945fffda8dbe1242829b71e73f',
    'models/mobile_sam.pt': '6dbb90523a35330fedd7f1d3dfc66f995213d81b29a5ca8108dbcdd4e37d6c2f',
}

ANNOTATOR_ARCHIVE = 'releases/annotator/Annotator-1.5.3-KayitDuzeltmesi.zip'
ANNOTATOR_SHA256 = '35eac2bd6e07e55a109b85e7b35e511912aa23a1232c5217c0711aec222d3e6b'
REVIEW_TEMPLATES = {
    'scripts/pretraining/Araclar/kalite_karar.js',
    'scripts/pretraining/Araclar/kalite_karar.sablon',
    'scripts/pretraining/Araclar/kalite_sonuc.js',
    'scripts/pretraining/Araclar/kalite_sonuc.sablon',
    'scripts/pretraining/Araclar/negatif_sahne.sablon',
    'scripts/pretraining/Araclar/ornek50.sablon',
    'scripts/pretraining/Araclar/pozitif_sahne.js',
    'scripts/pretraining/Araclar/pozitif_sahne.sablon',
    'scripts/pretraining/Araclar/pozitif_sonuc.sablon',
    'scripts/pretraining/Araclar/sahne_raporu.sablon',
    'scripts/pretraining/Araclar/son6.js',
    'scripts/pretraining/Araclar/son6.sablon',
}


def allowed(name):
    path = Path(name)
    if path.is_absolute() or '\\' in name or any(p in ('', '.', '..') for p in name.split('/')):
        return False
    return (name in {'.gitignore', '.gitattributes', '.gitmodules', 'tools/annotator-desktop', 'NOTICE.md', 'THIRD_PARTY_NOTICES.md', 'AGENTS.md', 'ISOLATED_USAGE.md', 'README.md', 'configs/annotation_classes.json',
                     'requirements.txt', 'requirements.lock.txt', 'pytest.ini'}
            or (path.parts[0] in {'scripts', 'tests'} and path.suffix in {'.py', '.ps1', '.cjs'})
            or (path.parts[0] in {'configs','schemas','examples','review-history'} and path.suffix in {'.yaml','.json'})
            or name in WEIGHTS or name in REVIEW_TEMPLATES or name == ANNOTATOR_ARCHIVE
            or (path.parts[0] == 'docs' and path.suffix == '.md')
            or (path.parts[:2] == ('.isolation', 'portable') and path.suffix in {'.py', '.ps1', '.md'}))


PATTERNS = {
    'github_token': r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b',
    'api_secret': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'aws_access_key': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'private_key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    'personal_windows_path': r'[A-Za-z]:[/\\]+Users[/\\]+[^/\\\s]+',
    'personal_unix_path': r'/(?:home|Users)/[A-Za-z0-9_.-]+/',
    'email_address': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
}
ASSIGNMENT = re.compile(r'''(?i)["']?\b(?:api[_-]?key|access[_-]?token|password|secret|credential)\b["']?\s*[:=]\s*["']([^"'\n]+)["']''')


def inspect(name, data):
    findings = []
    if not allowed(name):
        findings.append({'path': name, 'rule': 'not_in_source_allowlist'})
    if name == ANNOTATOR_ARCHIVE:
        import hashlib
        # Only the reviewed, data-free Windows release can occupy this path.
        if len(data) != 47947349 or hashlib.sha256(data).hexdigest() != ANNOTATOR_SHA256:
            findings.append({'path': name, 'rule': 'annotator_checksum_or_size_mismatch'})
        return findings
    if name in WEIGHTS:
        import hashlib
        if len(data)>=100*1024**2 or hashlib.sha256(data).hexdigest()!=WEIGHTS[name]:
            findings.append({'path':name,'rule':'weight_checksum_or_size_mismatch'})
        # Inspect pickle string opcodes without deserializing/executing the model.
        import io, pickletools, zipfile
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.namelist():
                if member.endswith('data.pkl'):
                    for op,value,offset in pickletools.genops(archive.read(member)):
                        if isinstance(value,str):
                            for rule,pattern in PATTERNS.items():
                                if re.search(pattern,value):
                                    # Exact public upstream artifact, verified against the
                                    # publisher's SHA256: these are publisher Linux paths,
                                    # not local/project metadata. Never used for resume.
                                    if name=='models/yolo26n-seg.pt' and hashlib.sha256(data).hexdigest()==WEIGHTS[name] and rule=='personal_unix_path' and offset in {206280,208799,262172}:continue
                                    findings.append({'path':name,'rule':'model_metadata_'+rule,'offset':offset})
        return findings
    if len(data) > 1024 * 1024 or b'\x00' in data:
        return findings + [{'path': name, 'rule': 'large_or_binary_blob'}]
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return findings + [{'path': name, 'rule': 'non_utf8_source'}]
    for rule, pattern in PATTERNS.items():
        for match in re.finditer(pattern, text):
            findings.append({'path': name, 'rule': rule, 'line': text.count('\n', 0, match.start()) + 1})
    for match in ASSIGNMENT.finditer(text):
        value = match.group(1).strip().lower()
        if value not in {'none', 'false', 'true', 'api_key', 'your_api_key', 'placeholder'}:
            findings.append({'path': name, 'rule': 'nonempty_credential_literal',
                             'line': text.count('\n', 0, match.start()) + 1})
    if name.endswith('.py'):
        ast.parse(text, filename=name)
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidates', help='Private JSON array of explicit worktree paths; omitted = staged blobs')
    parser.add_argument('--output', required=True)
    parser.add_argument('--repository',help='Explicit main-root or project-local verification worktree')
    args = parser.parse_args()
    if Path.cwd().resolve() != ROOT:
        raise SystemExit('Independent root required')
    audit_root=Path(args.repository).resolve() if args.repository else ROOT
    if not audit_root.is_relative_to(ROOT):raise SystemExit('Audit repository outside authorized project boundary')
    def git(*values):
        return subprocess.check_output(['git', '-c', 'core.fsmonitor=false', *values], cwd=audit_root)
    gitlinks=[]
    if args.candidates:
        names = json.loads(Path(args.candidates).read_text(encoding='utf-8-sig'))
        for name in names:
            if not allowed(name) or not (ROOT / name).resolve().is_relative_to(ROOT):
                raise SystemExit('Unsafe candidate path rejected')
        blobs = [(name, (ROOT / name).read_bytes()) for name in names]
        mode = 'explicit_worktree_candidates'
    else:
        if Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve() != audit_root:
            raise SystemExit('Different Git root detected')
        names = git('diff', '--cached', '--name-only', '-z', '--diff-filter=ACM').decode().split('\x00')
        blobs=[]
        for name in filter(None,names):
            entry=git('ls-files','--stage','--',name).decode().split()
            if entry and entry[0]=='160000':
                if name!='tools/annotator-desktop':raise SystemExit('Unexpected submodule')
                gitlinks.append({'path':name,'commit':entry[1]})
            else:blobs.append((name,git('show',':'+name)))
        mode = 'actual_index_blobs'
    findings = [item for name, data in blobs for item in inspect(name, data)]
    report = {'mode': mode, 'files': len(blobs), 'bytes': sum(len(d) for _, d in blobs),
              'largest_blob_bytes': max((len(d) for _, d in blobs), default=0),
              'findings': findings, 'secret_values_logged': False,
              'submodules':gitlinks,
              'public_upstream_metadata_notice':'Canonical YOLO digest-bound publisher Linux path offsets 206280/208799/262172 are preserved; local/custom checkpoint paths are not allowed; automatic resume is prohibited.',
              'limitation': 'Pattern and allowlist scan plus manual diff review; not a proof that arbitrary secrets cannot exist.'}
    write_json(args.output, report)
    print(json.dumps(report, indent=2))
    if findings:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
