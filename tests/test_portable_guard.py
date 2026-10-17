import importlib.util
import os
from pathlib import Path

import pytest

file = Path(__file__).resolve().parents[1] / '.isolation/portable/sitecustomize.py'
spec = importlib.util.spec_from_file_location('portable_guard_for_tests', file)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def test_policy_allows_local_writes_and_system_queries(tmp_path):
    guard.check_path(tmp_path, set(), [], tmp_path / 'new.txt', True)
    guard.check_path(tmp_path, set(), [], tmp_path.parent / 'system-query', False)


@pytest.mark.parametrize('kind', ['outside', 'traversal', 'preserved', 'protected_read'])
def test_policy_blocks_unsafe_access(tmp_path, kind):
    immutable = {(tmp_path / 'preserved.txt').resolve()}
    protected = [(tmp_path.parent / 'private-sibling').resolve()]
    targets = {'outside': tmp_path.parent / 'outside.txt',
               'traversal': tmp_path / '../outside.txt',
               'preserved': tmp_path / 'preserved.txt',
               'protected_read': protected[0] / 'file.txt'}
    with pytest.raises(PermissionError):
        guard.check_path(tmp_path, immutable, protected, targets[kind], kind != 'protected_read')


def test_null_exemption_is_exact():
    assert guard.is_null_device(os.devnull) == (os.name == 'nt')
    assert not guard.is_null_device('arbitrary/NUL')
    assert not guard.is_null_device('ordinaryNUL')
