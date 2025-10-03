import json
import pytest
from unittest.mock import MagicMock
from resources.lib.tmdb_client import TMDbClient

# -------------------------
# Fixtures
# -------------------------
@pytest.fixture
def client():
    """Create a TMDbClient instance with fake API key."""
    return TMDbClient("FAKEAPIKEY", debug=True)

# -------------------------
# Tests
# -------------------------
def test_search_movie_no_api_key(monkeypatch):
    """Return None if API key is missing."""
    client = TMDbClient(api_key=None)
    result = client.search_movie("Inception")
    assert result is None

def test_search_movie_returns_first_result(client, monkeypatch):
    """Return the first movie in TMDb results."""
    fake_response = {"results": [{"id": 1, "title": "Fake Movie"}]}

    class MockHTTPResponse:
        def __enter__(self):
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
        def read(self):
            return json.dumps(fake_response).encode("utf-8")

    monkeypatch.setattr("urllib.request.urlopen", lambda url: MockHTTPResponse())

    result = client.search_movie("Fake Movie")
    assert result["title"] == "Fake Movie"

def test_search_movie_no_results(client, monkeypatch):
    """Return None if TMDb returns no results."""
    fake_response = {"results": []}

    class MockHTTPResponse:
        def __enter__(self):
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
        def read(self):
            return json.dumps(fake_response).encode("utf-8")

    monkeypatch.setattr("urllib.request.urlopen", lambda url: MockHTTPResponse())

    result = client.search_movie("Nonexistent Movie")
    assert result is None

def test_search_movie_handles_exception(client, monkeypatch):
    """Return None if urllib raises an exception."""
    def raise_error(url):
        raise Exception("Network error")

    monkeypatch.setattr("urllib.request.urlopen", raise_error)

    result = client.search_movie("Anything")
    assert result is None
