"""Read-only recursive migration inventory; exclusive local reports, no Git mutations."""
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
 1: 'Source code', 2: 'Dataset source archives', 3: 'Extracted dataset images',
 4: 'Original labels', 5: 'Processed and staging datasets', 6: 'Human review and revisions',
 7: 'Model weights and checkpoints', 8: 'Reports and reproducible experiment artifacts',
 9: 'Annotator source and tests', 10: 'Rebuildable environment/cache/build files',
 11: 'Sensitive machine-specific/private records and Git internals', 12: 'External licensed assets',
}
BINARY = {'.zip','.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.pt','.pth',
          '.onnx','.safetensors','.mp4','.avi','.mov','.mkv','.npy','.npz','.pdf','.bin'}
TEXT = {'.py','.cs','.axaml','.json','.yaml','.yml','.md','.txt','.log','.ps1','.cjs',
        '.xml','.config','.ini','.toml','.csv','.html','.gitignore','.gitattributes','.props','.targets'}
PATTERNS = {
 'github_token': re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b'),
 'api_secret': re.compile(rb'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}'),
 'aws_access_key': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
 'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
 'credential_literal': re.compile(rb'''(?i)\b(?:api[_-]?key|access[_-]?token|password|secret)\b["']?\s*[:=]\s*["'][A-Za-z0-9_+/=-]{20,}["']'''),
 'personal_absolute_path': re.compile(rb'(?:[A-Za-z]:[/\\]+Users[/\\]+[^/\\\s"\']+|/(?:home|Users)/[^/\s"\']+/)'),
}

def git(*args, data=None):
    return subprocess.run(['git','-c','core.fsmonitor=false',*args],cwd=ROOT,input=data,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout

def classify(name):
    p=Path(name); parts=p.parts; low=name.lower(); suffix=p.suffix.lower()
    if parts[0]=='.git' or suffix in {'.pfx','.p12','.key','.pem'} or p.name.lower() in {'.env','credentials','id_rsa','id_ed25519'}:
        return 11
    if parts[0]=='.runtime' and len(parts)>1:
        if parts[1].startswith('annotator-v11-backup') or parts[1]=='legacy-annotator-audit-m21b':return 11
        if parts[1]=='annotator-jobs' and (len(parts)<3 or not parts[2].startswith('v11-tests-')):return 8
    if parts[0] in {'.runtime','.venv'} or any(x in {'bin','obj','__pycache__','.pytest_cache'} for x in parts):return 10
    if parts[0]=='tools' and len(parts)>1 and parts[1]=='annotator-desktop':return 9
    if parts[0]=='references':return 12
    if parts[0]=='.isolation' and (len(parts)<2 or parts[1]!='portable') or p.name=='PROJECT_ISOLATION_PLAN.md':return 11
    if suffix in {'.pt','.pth','.onnx','.safetensors'}:return 7
    if parts[0]=='datasets':
        if suffix=='.zip':return 2
        if len(parts)>1 and parts[1]=='raw':
            if suffix in {'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff'}:return 3
            if suffix=='.txt' and any(x in {'labels','annotations'} for x in parts):return 4
            return 12
        if 'review' in low and suffix=='.json':return 6
        return 5
    if parts[0]=='annotations':return 6
    if parts[0] in {'reports','experiments'}:return 8
    if parts[0]=='models':return 7
    return 1

def main():
    if Path.cwd().resolve()!=ROOT or Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()!=ROOT:
        raise SystemExit('Independent root required')
    output=ROOT/'reports'/('github-preflight-'+uuid.uuid4().hex)
    output.mkdir(exist_ok=False)
    files=[]; links=[]; errors=[]
    def walk(folder):
        try: entries=list(os.scandir(folder))
        except OSError as ex:errors.append({'path':str(Path(folder).relative_to(ROOT)),'error':type(ex).__name__});return
        for e in entries:
            p=Path(e.path); name=p.relative_to(ROOT).as_posix()
            try:
                stat=e.stat(follow_symlinks=False)
                if e.is_symlink() or getattr(stat,'st_file_attributes',0)&0x400:
                    links.append(name);continue
                if e.is_dir(follow_symlinks=False):walk(p)
                elif e.is_file(follow_symlinks=False):files.append({'path':name,'bytes':stat.st_size,'group':classify(name)})
            except OSError as ex:errors.append({'path':name,'error':type(ex).__name__})
    walk(ROOT)
    print(f'Enumerated {len(files)} files; reading Git states',flush=True)
    names=[r['path'] for r in files if not r['path'].startswith('.git/')]
    tracked=set(git('ls-files','-z').decode().rstrip('\0').split('\0'))
    ignored_result=subprocess.run(['git','-c','core.fsmonitor=false','check-ignore','--stdin','-z'],cwd=ROOT,
        input=('\0'.join(names)+'\0').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if ignored_result.returncode not in {0,1}:raise RuntimeError('check-ignore failed')
    ignored=set(ignored_result.stdout.decode().rstrip('\0').split('\0'))
    attrs=git('check-attr','-z','--stdin','filter',data=('\0'.join(names)+'\0').encode()).decode().rstrip('\0').split('\0')
    filters={attrs[i]:attrs[i+2] for i in range(0,len(attrs),3)}
    findings=[]; objects={}; scanned=0
    for index,r in enumerate(files):
        if index%10000==0:print(f'Classifying/hashing {index}/{len(files)}',flush=True)
        name=r['path']; p=ROOT/name; group=r['group']
        r['git']='internal' if name.startswith('.git/') else 'tracked' if name in tracked else 'ignored' if name in ignored else 'untracked'
        r['current_lfs']=filters.get(name)=='lfs';r['sha256']=''
        r['target']='annotator' if group==9 else 'local-only' if group in {10,11} else 'main'
        r['proposed_lfs']=r['target']!='local-only' and (p.suffix.lower() in BINARY or r['bytes']>50*1024**2 and p.suffix.lower() not in TEXT)
        r['disposition']='rights-review' if group in {7,9,12} else 'local-only' if group in {10,11} else 'candidate-security-review'
        if group not in {10,11}:
            try:
                with p.open('rb') as f:r['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
                if r['proposed_lfs']:objects.setdefault((r['target'],r['sha256']),r['bytes'])
                if p.suffix.lower() in TEXT or p.name.startswith('.'):
                    scanned+=1; found=set(); carry=b''
                    with p.open('rb') as f:
                        while chunk:=f.read(1024*1024):
                            chunk=carry+chunk
                            for rule,pattern in PATTERNS.items():
                                if rule not in found and pattern.search(chunk):found.add(rule)
                            carry=chunk[-512:]
                    for rule in sorted(found):findings.append({'path':name,'rule':rule})
            except OSError as ex:errors.append({'path':name,'error':type(ex).__name__})
        elif p.suffix.lower() in {'.pfx','.p12','.key','.pem'}:
            findings.append({'path':name,'rule':'certificate_or_key_filename_review_no_values_logged'})
    summary=[]
    for group,label in GROUPS.items():
        rows=[r for r in files if r['group']==group]; biggest=max(rows,key=lambda r:r['bytes'],default=None)
        summary.append({'group':group,'label':label,'files':len(rows),'bytes':sum(r['bytes'] for r in rows),
            'largest':None if biggest is None else {'path':biggest['path'],'bytes':biggest['bytes']},
            'git':dict(collections.Counter(r['git'] for r in rows)),'current_lfs_files':sum(r['current_lfs'] for r in rows),
            'targets':dict(collections.Counter(r['target'] for r in rows))})
    lfs={}
    for target in ['main','annotator']:
        rows=[r for r in files if r['target']==target and r['proposed_lfs']]
        lfs[target]={'path_count':len(rows),'path_bytes':sum(r['bytes'] for r in rows),
            'unique_objects':sum(t==target for t,h in objects),
            'unique_bytes':sum(n for (t,h),n in objects.items() if t==target),
            'largest':max(rows,key=lambda r:r['bytes'],default=None)}
    data={'snapshot_note':'Point-in-time file inventory; running processes may subsequently create files. Reports created after enumeration are not self-inventoried.',
          'file_count':len(files),'bytes':sum(r['bytes'] for r in files),'groups':summary,'lfs':lfs,
          'text_files_scanned':scanned,'findings':findings,'links_not_followed':links,'errors':errors,
          'source_archives':[r for r in files if r['group']==2],
          'normal_git_candidates_over_100_mib':[r for r in files if r['target']!='local-only' and not r['proposed_lfs'] and r['bytes']>100*1024**2],
          'lfs_over_2gb':[r for r in files if r['proposed_lfs'] and r['bytes']>2_000_000_000]}
    with (output/'summary.json').open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,ensure_ascii=False)
    with (output/'files.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(files[0]));writer.writeheader();writer.writerows(files)
    with (output/'excluded-or-held.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(files[0]));writer.writeheader();writer.writerows(r for r in files if r['disposition'] in {'local-only','rights-review'})
    print(json.dumps({'output':output.relative_to(ROOT).as_posix(),'file_count':data['file_count'],
        'bytes':data['bytes'],'groups':summary,'lfs':lfs,'findings':len(findings),
        'errors':len(errors),'links':len(links),'large_text_candidates':len(data['normal_git_candidates_over_100_mib'])},ensure_ascii=False))

if __name__=='__main__':main()
