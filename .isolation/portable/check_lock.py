"""Read-only lock verification using the active local environment."""
import importlib.metadata
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
if Path.cwd().resolve() != root or not Path(sys.prefix).resolve().is_relative_to(root):
    raise SystemExit('Independent root and local venv required')
packages = []
for line in (root / 'requirements.lock.txt').read_text(encoding='utf-8-sig').splitlines():
    if not line.strip():
        continue
    name, expected = line.split('==')
    actual = importlib.metadata.version(name)
    packages.append(name)
    if actual != expected:
        raise SystemExit(f'Package version mismatch: {name}')
print(f'{len(packages)} locked package versions match')
