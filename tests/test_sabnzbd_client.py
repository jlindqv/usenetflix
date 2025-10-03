import pytest
import sys
from unittest.mock import MagicMock, patch
from resources.lib.sabnzbd_client import SABnzbdClient

# -------------------------
# Fixtures
# -------------------------
@pytest.fixture
def client():
    return SABnzbdClient("http://fakehost:8080", "FAKEAPIKEY")

@pytest.fixture(autouse=True)
def mock_nzb_file(monkeypatch):
    """Mock NZBFile in resources.lib.nzb_file så send_nzb inte kraschar."""
    mock_nzb_file_class = MagicMock()
    mock_nzb_file_instance = MagicMock()
    mock_nzb_file_instance.path = "/fake/path/movie.nzb"
    mock_nzb_file_instance.clean_content.return_value = b"<nzb></nzb>"
    mock_nzb_file_class.return_value = mock_nzb_file_instance

    # Put in i sys.modules
    monkeypatch.setitem(sys.modules, "resources.lib.nzb_file", MagicMock(NZBFile=mock_nzb_file_class))
    return mock_nzb_file_class

# -------------------------
# Tests
# -------------------------
def test_initialization_sets_attributes(client):
    assert client.host == "http://fakehost:8080"
    assert client.api_key == "FAKEAPIKEY"
    assert client.timeout == 20

def test_build_url_includes_apikey_and_output(client):
    url = client._build_url({"mode": "test"})
    assert "apikey=FAKEAPIKEY" in url
    assert "output=json" in url
    assert "mode=test" in url

def test_request_get_returns_json(client, monkeypatch):
    mock_response = MagicMock()
    mock_response.read.return_value = b'{"result": "ok"}'

    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: mock_response)
    monkeypatch.setattr(mock_response, "__enter__", lambda self: self)
    monkeypatch.setattr(mock_response, "__exit__", lambda self, exc_type, exc_value, traceback: None)

    data = client._request_get({"mode": "test"})
    assert data["result"] == "ok"

def test_send_nzb_success(client, mock_nzb_file, monkeypatch):
    """Test that send_nzb returns JSON when SABnzbd replies correctly."""
    # Mock urllib.request.urlopen
    class MockResponse:
        def __enter__(self): return self
        def __exit__(self, exc_type, exc_val, exc_tb): return None
        def read(self): return b'{"status": true}'

    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: MockResponse())
    
    nzb_path = "/fake/path/movie.nzb"
    data = client.send_nzb(nzb_path)
    assert data["status"] is True
    # Check that NZBFile has been called
    mock_nzb_file.assert_called_once_with(nzb_path)

def test_send_nzb_fails_on_bad_status(client, mock_nzb_file, monkeypatch):
    """Test that send_nzb raises RuntimeError on bad SABnzbd-status."""
    class MockResponse:
        def __enter__(self): return self
        def __exit__(self, exc_type, exc_val, exc_tb): return None
        def read(self): return b'{"status": false}'

    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: MockResponse())

    nzb_path = "/fake/path/movie.nzb"
    import pytest
    with pytest.raises(RuntimeError):
        client.send_nzb(nzb_path)
