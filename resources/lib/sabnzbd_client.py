"""
SABnzbd Client module.

Provides the `SABnzbdClient` class to interact with a SABnzbd server
via its HTTP API. Supports connection testing, category retrieval,
and uploading NZB files.
"""

import urllib.request
import urllib.parse
import json
import uuid
import os
from typing import TYPE_CHECKING, Any, Union, Optional, Dict, List, Tuple, Mapping
from resources.lib.logger import Logger
from resources.lib.types import SabResponse
from resources.lib.kodi_independent_utils import normalize_sab_response

if TYPE_CHECKING:
    from resources.lib.nzb_file import NZBFile  # Type checking only

class SABnzbdClient:
    """
    Client for interacting with a SABnzbd server via its HTTP API.

    Responsibilities:
    - Test connection and retrieve SABnzbd version.
    - Retrieve available categories.
    - Upload NZB files to the server with optional category assignment.
    """

    host: str
    api_key: str
    timeout: int
    log: Logger

    def __init__(self, host: str, api_key: str, timeout: int = 20) -> None:
        """
        Initialize a SABnzbdClient instance.

        Args:
            host (str): SABnzbd server URL.
            api_key (str): SABnzbd API key.
            timeout (int): Request timeout in seconds (default: 20).

        Raises:
            ValueError: If host or api_key is missing.
        """
        if not host or not api_key:
            raise ValueError("SABnzbd host and api_key are required")

        self.host = host.strip().rstrip('/')
        self.api_key = api_key.strip()
        self.timeout = timeout
        self.log = Logger()

    def _build_url(self, params: Mapping[str, str]) -> str:
        """
        Build a SABnzbd API URL with the given query parameters.

        Args:
            params (Mapping[str, str]): Query parameters for the API request.

        Returns:
            str: Full URL including API key and output=json.
        """
        return f"{self.host}/api?{urllib.parse.urlencode({**params, 'apikey': self.api_key, 'output': 'json'})}"

    def _request_get(self, params: Mapping[str, str]) -> Dict[str, Any]:
        """
        Make a GET request to the SABnzbd API and parse the JSON response.

        Args:
            params (Mapping[str, str]): Query parameters for the GET request.

        Returns:
            Dict[str, Any]: Parsed JSON response.

        Raises:
            RuntimeError: If the request or JSON parsing fails.
        """
        url: str = self._build_url(params)
        self.log.debug(f"SABnzbd GET: {url}")
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise RuntimeError(f"SABnzbd GET request failed: {e}")

    def _build_multipart_body(self, filename: str, content: bytes, boundary: str) -> bytes:
        """
        Construct a multipart/form-data body for uploading NZB files.

        Args:
            filename (str): Name of the NZB file.
            content (bytes): Raw NZB file content.
            boundary (str): Boundary string for multipart encoding.

        Returns:
            bytes: Multipart body ready for HTTP POST.
        """
        pre: bytes = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="nzbfile"; filename="{filename}"\r\n'
            "Content-Type: application/x-nzb\r\n\r\n"
        ).encode("utf-8")
        post: bytes = f"\r\n--{boundary}--\r\n".encode("utf-8")
        return pre + content + post

    # --- Public API methods ---
    def test_connection(self) -> Tuple[bool, str]:
        """
        Test the SABnzbd connection by requesting its version.

        Returns:
            Tuple[bool, str]: (success flag, message or version info)
        """
        try:
            data: Dict = self._request_get({'mode': 'version'})
            version: Optional[str] = data.get("version")
            if version:
                return True, f"Connection succeeded! SABnzbd version: {version}"
            return False, f"Unexpected response: {data}"
        except Exception as e:
            self.log.error(f"test_connection error: {e}")
            return False, f"Connection failed: {e}"

    def get_categories(self) -> List[str]:
        """
        Retrieve the list of available categories from SABnzbd.

        Returns:
            List[str]: List of category names, excluding empty or wildcard entries.
        """
        try:
            data: Dict = self._request_get({'mode': 'get_cats'})
            cats: Optional[List[str]] = data.get('categories')
            if isinstance(cats, list):
                filtered: List[str] = [c.strip() for c in cats if isinstance(c, str) and c.strip() != "*"]
                self.log.debug(f"Found SABnzbd categories: {filtered}")
                return filtered
            self.log.error(f"Unexpected get_cats result: {data}")
            return []
        except Exception as e:
            self.log.error(f"get_categories error: {e}")
            return []

    def send_nzb(self, nzb: Union[str, "NZBFile"], category: Optional[str] = None) -> SabResponse:
        """
        Upload an NZB file to SABnzbd.

        Args:
            nzb (Union[str, NZBFile]): Path to the NZB file or NZBFile instance.
            category (Optional[str]): Category to assign the NZB in SABnzbd.

        Returns:
            SabResponse: Parsed response indicating success or failure.

        Raises:
            RuntimeError: If the upload fails or SABnzbd responds with an error.
        """
        from resources.lib.nzb_file import NZBFile  # Runtime import

        if isinstance(nzb, str):
            nzb = NZBFile(nzb)

        content: bytes = nzb.clean_content()
        filename: str = os.path.basename(nzb.path)

        params: Dict[str, str] = {'mode': 'addfile'}
        if category:
            params['cat'] = category
        url: str = self._build_url(params)

        boundary: str = uuid.uuid4().hex
        body: bytes = self._build_multipart_body(filename, content, boundary)

        req: urllib.request.Request = urllib.request.Request(url, data=body)
        req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
        req.add_header("Content-Length", str(len(body)))

        self.log.info(f"Sending NZB '{filename}' to SABnzbd (url={url})")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data: SabResponse = json.loads(resp.read().decode('utf-8'))

            data = normalize_sab_response(data)

            if not data["status"]:
                raise RuntimeError(f"SABnzbd replied with error: {data}")

            return data

        except Exception as e:
            self.log.error(f"SABnzbd send_nzb failed for {filename}: {e}")
            raise
