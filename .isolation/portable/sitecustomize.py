"""Optional startup guard for NEW project-local environments; not an OS sandbox.

Install by copying into .venv/Lib/site-packages, never by editing a live guard.
Local policy files are private and deliberately excluded from version control.
"""
import json
import os
from pathlib import Path
import sys


def is_null_device(value):
    return (os.name == 'nt' and isinstance(value, (str, bytes, os.PathLike))
            and os.fsdecode(value).casefold() in ('nul', '\\\\.\\nul'))


def check_path(root, immutable, protected, value, writing=False):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return
    location = Path(os.fsdecode(value)).resolve()
    if any(location.is_relative_to(p) for p in protected):
        raise PermissionError('Isolation: configured protected location denied')
    if writing and (not location.is_relative_to(root) or location in immutable):
        raise PermissionError('Isolation: outside-root or preserved-file mutation denied')


def install():
    root = Path(__file__).resolve().parents[3]
    if (Path.cwd().resolve() != root or not Path(sys.prefix).resolve().is_relative_to(root)
            or not Path(sys.base_prefix).resolve().is_relative_to(root)):
        sys.exit('Run from the independent root using its local Python environment')
    for key, relative in {
        'YOLO_CONFIG_DIR': '.runtime/ultralytics', 'UV_CACHE_DIR': '.runtime/cache',
        'UV_PYTHON_INSTALL_DIR': '.runtime/python', 'UV_PYTHON_BIN_DIR': '.runtime/bin',
        'TEMP': '.runtime/temp', 'TMP': '.runtime/temp', 'TMPDIR': '.runtime/temp',
        'MPLCONFIGDIR': '.runtime/matplotlib', 'TORCH_HOME': '.runtime/torch',
        'HF_HOME': '.runtime/huggingface', 'XDG_CACHE_HOME': '.runtime/xdg',
    }.items():
        directory = root / relative
        directory.mkdir(parents=True, exist_ok=True)
        os.environ[key] = str(directory)
    os.environ.update(PYTHONNOUSERSITE='1', UV_LINK_MODE='copy', UV_NO_CONFIG='1',
                      YOLO_AUTOINSTALL='false', YOLO_OFFLINE='true')
    os.environ.pop('PYTHONHOME', None)
    os.environ.pop('PYTHONPATH', None)
    immutable = set()
    policy = root / '.isolation/preserved-files.json'
    if policy.exists():
        for name in json.loads(policy.read_text(encoding='utf-8-sig')):
            entry = (root / name).resolve()
            if not entry.is_relative_to(root):
                sys.exit('Preserved-file policy must contain project-local paths')
            immutable.add(entry)
    protected = []
    private_policy = root / '.isolation/protected-roots.json'
    if private_policy.exists():
        protected = [Path(p).resolve() for p in json.loads(private_policy.read_text(encoding='utf-8-sig'))]
        if any(root.is_relative_to(p) or p.is_relative_to(root) for p in protected):
            sys.exit('Protected roots must be separate from this project')

    def checked(value, writing=False):
        check_path(root, immutable, protected, value, writing)

    def audit(event, args):
        if event == 'open':
            file, mode, flags = args
            writing = bool(mode and any(c in mode for c in 'wax+')) or bool(
                flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            if not is_null_device(file):
                checked(file, writing)
        elif event in ('os.listdir', 'os.scandir'):
            checked(args[0])
        elif event in ('os.remove', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.utime'):
            checked(args[0], True)
        elif event in ('os.link', 'os.symlink'):
            raise PermissionError('Isolation: filesystem links denied')
        elif event in ('os.rename', 'os.replace'):
            checked(args[0], True)
            checked(args[1], True)
        elif event == 'socket.connect':
            raise OSError('Isolation: runtime is offline; download assets explicitly')

    sys.addaudithook(audit)


if __name__ == 'sitecustomize':
    install()
