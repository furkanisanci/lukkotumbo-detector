import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_git_index import ANNOTATOR_ARCHIVE, allowed, inspect


def test_annotator_distribution_is_exact_and_data_remains_excluded():
    assert allowed(ANNOTATOR_ARCHIVE)
    assert not allowed(ANNOTATOR_ARCHIVE.replace('1.5.3', '1.5.4'))
    assert not allowed('releases/annotator/dataset.zip')
    assert not allowed('scripts/pretraining/Araclar/private.js')
    assert allowed('scripts/pretraining/Araclar/son6.sablon')
    assert inspect(ANNOTATOR_ARCHIVE, b'wrong file')[0]['rule'] == 'annotator_checksum_or_size_mismatch'
    assert inspect(ANNOTATOR_ARCHIVE, (Path(__file__).resolve().parents[1] / ANNOTATOR_ARCHIVE).read_bytes()) == []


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
