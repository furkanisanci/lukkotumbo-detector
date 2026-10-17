"""Audit explicit candidate files or Git index blobs; never print secret values."""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

from common import ROOT, write_json


def allowed(name):
    path = Path(name)
    if path.is_absolute() or '\\' in name or any(p in ('', '.', '..') for p in name.split('/')):
        return False
    return (name in {'.gitignore', 'AGENTS.md', 'ISOLATED_USAGE.md', 'README.md',
                     'requirements.txt', 'requirements.lock.txt', 'pytest.ini'}
            or (path.parts[0] in {'scripts', 'tests'} and path.suffix in {'.py', '.ps1', '.cjs'})
            or (path.parts[0] == 'configs' and path.suffix == '.yaml')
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
    args = parser.parse_args()
    if Path.cwd().resolve() != ROOT:
        raise SystemExit('Independent root required')
    def git(*values):
        return subprocess.check_output(['git', '-c', 'core.fsmonitor=false', *values], cwd=ROOT)
    if args.candidates:
        names = json.loads(Path(args.candidates).read_text(encoding='utf-8-sig'))
        for name in names:
            if not allowed(name) or not (ROOT / name).resolve().is_relative_to(ROOT):
                raise SystemExit('Unsafe candidate path rejected')
        blobs = [(name, (ROOT / name).read_bytes()) for name in names]
        mode = 'explicit_worktree_candidates'
    else:
        if Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve() != ROOT:
            raise SystemExit('Different Git root detected')
        names = git('diff', '--cached', '--name-only', '-z', '--diff-filter=ACM').decode().split('\x00')
        blobs = [(name, git('show', ':' + name)) for name in names if name]
        mode = 'actual_index_blobs'
    findings = [item for name, data in blobs for item in inspect(name, data)]
    report = {'mode': mode, 'files': len(blobs), 'bytes': sum(len(d) for _, d in blobs),
              'largest_blob_bytes': max((len(d) for _, d in blobs), default=0),
              'findings': findings, 'secret_values_logged': False,
              'limitation': 'Pattern and allowlist scan plus manual diff review; not a proof that arbitrary secrets cannot exist.'}
    write_json(args.output, report)
    print(json.dumps(report, indent=2))
    if findings:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
