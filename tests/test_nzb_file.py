import sys
from unittest.mock import MagicMock
import os
import tempfile
import pytest

# -------------------------
# Mock Kodi modules
# -------------------------
sys.modules['xbmcvfs'] = MagicMock()
sys.modules['xbmcaddon'] = MagicMock()
sys.modules['xbmc'] = MagicMock()
sys.modules['xbmcgui'] = MagicMock()
sys.modules['xbmcplugin'] = MagicMock()


# -------------------------
# Import the code to be tested
# -------------------------
from resources.lib.nzb_file import NZBFile

# -------------------------
# Fixtures
# -------------------------
@pytest.fixture
def tmp_nzb_file():
    """Create a temporary NZB file for testing."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".nzb") as f:
        f.write(b"<?xml version='1.0'?><nzb></nzb>")
        f.flush()
        yield f.name
    os.unlink(f.name)

@pytest.fixture
def mock_config():
    """Provide a mock Config instance for NZBFile."""
    class MockConfig:
        constants = MagicMock(RELEASE_SUFFIXES=['1080p', '720p', 'BluRay', 'WEB', 'x264'])
        def get_category_mapping(self):
            return {"movies": ["1080p", "BluRay"], "tv": ["hdtv"]}
        def get_default_category(self):
            return "movies"
    return MockConfig()

# -------------------------
# Tests
# -------------------------
def test_nzbfile_initialization(tmp_nzb_file, mock_config):
    nzb = NZBFile(tmp_nzb_file)
    nzb.config = mock_config  # inject mock config
    # Rerun metadata parsing with mock config
    nzb._parse_movie_info()
    
    assert nzb.path == tmp_nzb_file
    assert nzb.filename.endswith(".nzb")
    assert nzb.title is not None
    assert nzb.category is not None

def test_clean_content_removes_bom(tmp_nzb_file, mock_config):
    with open(tmp_nzb_file, "wb") as f:
        f.write(b'\xef\xbb\xbf<test>content</test>')
    nzb = NZBFile(tmp_nzb_file)
    nzb.config = mock_config
    content = nzb.clean_content()
    assert not content.startswith(b'\xef\xbb\xbf')
    assert content.startswith(b'<test>')

def test_detect_category_fallback(tmp_nzb_file, mock_config):
    nzb = NZBFile(tmp_nzb_file)
    nzb.config = mock_config
    category = nzb.detect_category(nzb.filename)
    assert category == nzb.config.get_default_category()

@pytest.mark.parametrize(
    "filename, expected_category",
    [
        ("movie_1080p.nzb", "movies"),
        ("show_hdtv.nzb", "tv"),
        ("unknown_file.nzb", "movies"),
    ]
)
def test_detect_category(tmp_path, filename, expected_category, mock_config):
    file_path = tmp_path / filename
    file_path.write_bytes(b"<?xml version='1.0'?><nzb></nzb>")

    nzb = NZBFile(str(file_path))
    nzb.config = mock_config
    nzb.category = nzb.detect_category(str(file_path))

    assert nzb.category == expected_category

@pytest.mark.parametrize(
    "filename, expected_title, expected_year",
    [
        ("The.White.Zombie.1932.1080p.BluRay.nzb", "The White Zombie", 1932),
        ("Plan_9_From_Outer_Space_1959_720p.nzb", "Plan 9 From Outer Space", 1959),
        ("Reefer.Madness.1936.x264.nzb", "Reefer Madness", 1936),
        ("NoYearMovie_BluRay.nzb", "NoYearMovie", None),
    ]
)
def test_parse_movie_info(tmp_path, filename, expected_title, expected_year, mock_config):
    file_path = tmp_path / filename
    file_path.write_bytes(b"<?xml version='1.0'?><nzb></nzb>")

    nzb = NZBFile(str(file_path))
    nzb.config = mock_config
    nzb._parse_movie_info()  # rerun parsing with mock config

    assert nzb.title == expected_title
    assert nzb.year == expected_year
