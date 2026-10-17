import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_git_index import allowed, inspect


def test_source_allowlist_excludes_private_outputs_and_traversal():
    for name in ['datasets/raw/export.zip', 'models/model.pt', 'reports/local.md',
                 '.isolation/execute.mjs', 'scripts/../datasets/data.py', '/scripts/a.py']:
        assert not allowed(name)
    assert allowed('.isolation/portable/sitecustomize.py')
    assert allowed('scripts/train.py')
    assert allowed('configs/annotation_classes.json')


def test_scanner_detects_synthetic_credential_without_logging_value():
    synthetic = 'gh' + 'p_' + 'a' * 36
    findings = inspect('docs/example.md', synthetic.encode())
    assert any(x['rule'] == 'github_token' for x in findings)
    assert synthetic not in str(findings)


def test_scanner_catches_dictionary_credential_and_binary():
    source = "{'" + 'password' + "': '" + 'synthetic-test-only' + "'}"
    assert any(x['rule'] == 'nonempty_credential_literal' for x in inspect('docs/example.md', source.encode()))
    assert any(x['rule'] == 'large_or_binary_blob' for x in inspect('scripts/example.py', b'\x00binary'))
