"""Security and annotation regressions for offline M2-1A import."""
import sys
from pathlib import Path
import stat
import zipfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from import_farzad_m21a import extract, parse_polygon, preflight, safe_member, similarity_groups


@pytest.mark.parametrize('name', [
    '../escape.txt', 'a/../../escape.txt', '/absolute.txt', 'C:/escape.txt',
    'C:relative.txt', '//host/share/file', 'a\\..\\escape.txt',
    'a/file:stream', 'a/NUL.txt', 'a/nul', 'a/file.', 'a/file ',
    'a//file', 'a/./file', 'a/CON', 'a/COM1.txt', 'a/hidden\x00suffix',
])
def test_reject_unsafe_member(name):
    with pytest.raises(ValueError):
        safe_member(zipfile.ZipInfo(name))


def test_reject_link_and_case_collision():
    link = zipfile.ZipInfo('a/link')
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(ValueError):
        safe_member(link)
    with pytest.raises(ValueError):
        preflight([zipfile.ZipInfo('a/image.jpg'), zipfile.ZipInfo('a/IMAGE.jpg')])
    with pytest.raises(ValueError):
        preflight([zipfile.ZipInfo('a'), zipfile.ZipInfo('a/image.jpg')])


@pytest.mark.parametrize('row', [
    '0 .5 .5 .2 .2',  # detection box, not segmentation
    '1 0 0 1 0 1 1', '0.0 0 0 1 0 1 1',
    '0 0 0 nan 0 1 1', '0 0 0 2 0 1 1',
    '0 0 0 .5 .5 1 1',  # zero area
    '0 0 0 1 1 0 1 1 0',  # self intersection
])
def test_reject_invalid_polygon(row):
    with pytest.raises(ValueError):
        parse_polygon(row)


def test_closed_ring_canonicalization_preserves_geometry():
    points, line, removed = parse_polygon('0 0 0 1 0 1 1 0 0')
    assert points == [(0., 0.), (1., 0.), (1., 1.)]
    assert removed == 1
    assert parse_polygon(line)[0] == points


def test_archive_preflight_before_writing(tmp_path):
    archive = tmp_path / 'malicious.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('safe.txt', 'safe')
        z.writestr('../escaped.txt', 'bad')
    target = tmp_path / 'extract'
    with pytest.raises(ValueError):
        extract(archive, target)
    assert not target.exists()
    assert not (tmp_path / 'escaped.txt').exists()


def test_extraction_is_byte_identical_and_exclusive(tmp_path):
    archive = tmp_path / 'source.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('folder/file.txt', b'original\x00bytes')
    target = tmp_path / 'new'
    inventory = extract(archive, target)
    assert (target / 'folder/file.txt').read_bytes() == b'original\x00bytes'
    assert len(inventory) == 1
    with pytest.raises(FileExistsError):
        extract(archive, target)


def test_similarity_connects_all_augmentation_siblings():
    records = [{'group_id': 'a', 'pixel_sha256': '1'},
               {'group_id': 'a', 'pixel_sha256': '2'},
               {'group_id': 'b', 'pixel_sha256': '3'},
               {'group_id': 'c', 'pixel_sha256': '4'}]
    groups = similarity_groups(records, [{'indices': [1, 2]}])
    assert sorted(sorted(g) for g in groups) == [[0, 1, 2], [3]]
