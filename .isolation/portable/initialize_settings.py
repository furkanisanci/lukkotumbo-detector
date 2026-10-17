"""Create fresh local Ultralytics settings, never overwrite an existing runtime."""
import json
from pathlib import Path
import sys
import uuid

root = Path(__file__).resolve().parents[2]
if Path.cwd().resolve() != root or not Path(sys.prefix).resolve().is_relative_to(root):
    raise SystemExit('Independent root and local venv required')
settings = {
    'settings_version': '0.0.8',
    'datasets_dir': str(root / 'datasets/raw'),
    'weights_dir': str(root / 'models'),
    'runs_dir': str(root / 'experiments'),
    'uuid': uuid.uuid4().hex,
    'sync': False,
    'api_key': '',
    'openai_api_key': '',
}
for key in ('clearml', 'comet', 'dvc', 'mlflow', 'raytune', 'tensorboard', 'wandb',
            'vscode_msg', 'openvino_msg'):
    settings[key] = False
target = root / '.runtime/ultralytics/Ultralytics/settings.json'
target.parent.mkdir(parents=True, exist_ok=True)
with target.open('x', encoding='utf-8') as f:
    json.dump(settings, f, indent=2)
print('Created fresh project-local settings; external integrations disabled')
