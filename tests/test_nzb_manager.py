import os
import tempfile
import pytest
from unittest.mock import patch
from resources.lib.nzb_manager import NZBManager

# -------------------------
# Fixtures
# -------------------------
@pytest.fixture
def tmp_nzb_dir():
    """Create a temporary directory for NZB files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

# -------------------------
# Tests
# -------------------------
def test_list_files_returns_nzb_dicts(tmp_nzb_dir):
    # Create a test-NZB-file
    file_path = os.path.join(tmp_nzb_dir, "movie1.nzb")
    with open(file_path, "wb") as f:
        f.write(b"<nzb></nzb>")

    manager = NZBManager(tmp_nzb_dir)

    with patch("resources.lib.nzb_manager.NZBFile") as MockNZBFile:
        instance = MockNZBFile.return_value
        instance.to_dict.return_value = {"filename": "mocked", "title": "Mocked", "year": 2000, "category": "movies"}

        result = manager.list_files()
        assert MockNZBFile.call_count == 1
        assert all(item.filename == "mocked" for item in result)

def test_list_files_ignores_non_nzb(tmp_nzb_dir):
    # Create NZB + other file
    with open(os.path.join(tmp_nzb_dir, "movie1.nzb"), "wb") as f:
        f.write(b"<nzb></nzb>")
    with open(os.path.join(tmp_nzb_dir, "not_a_movie.txt"), "wb") as f:
        f.write(b"irrelevant")

    manager = NZBManager(tmp_nzb_dir)
    with patch("resources.lib.nzb_manager.NZBFile") as MockNZBFile:
        instance = MockNZBFile.return_value
        instance.to_dict.return_value = {"filename": "mocked", "title": "Mocked", "year": 2000, "category": "movies"}

        result = manager.list_files()
        # Only the .nzb file should have been used
        assert MockNZBFile.call_count == 1
        assert all(item.filename == "mocked" for item in result)

def test_list_files_directory_missing():
    manager = NZBManager("nonexistent_dir")
    result = manager.list_files()
    assert result == []

def test_list_files_handles_exception(tmp_nzb_dir):
    manager = NZBManager(tmp_nzb_dir)
    # Patch os.listdir to raise an exception
    with patch("os.listdir", side_effect=Exception("fail")):
        result = manager.list_files()
        assert result == []
