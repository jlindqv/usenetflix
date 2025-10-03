"""
TMDb Client module.

Provides a wrapper for The Movie Database (TMDb) API. Supports searching
movies by title and optional release year.
"""

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional
from resources.lib.constants import TMDB_BASE_URL, TMDB_SEARCH_MOVIE
from resources.lib.logger import Logger
from resources.lib.types import TMDbMovieResult

class TMDbClient:
    """
    Client for interacting with The Movie Database (TMDb) API.

    Provides methods to search for movies by title and optional year.
    """

    log: Logger
    api_key: str
    language: str
    debug: bool

    def __init__(self, api_key: str, language: str = "en-US", debug: bool = False) -> None:
        """
        Initialize TMDb client.

        Args:
            api_key (str): TMDb API key.
            language (str, optional): Language code for results. Defaults to "en-US".
            debug (bool, optional): Enable verbose logging of API responses. Defaults to False.
        """
        self.log = Logger()
        self.api_key = api_key
        self.language = language
        self.debug = debug

    def search_movie(self, title: str, year: Optional[int] = None) -> Optional[TMDbMovieResult]:
        """
        Search for a movie on TMDb.

        Args:
            title (str): Movie title to search for.
            year (Optional[int]): Release year to narrow down results.

        Returns:
            Optional[TMDbMovieResult]: First matching movie result from TMDb,
            or None if no results were found or an error occurred.
        """
        if not self.api_key:
            self.log.debug("TMDb API key not set.")
            return None

        query: Dict[str, Any] = {
            "api_key": self.api_key,
            "query": title,
            "language": self.language
        }
        if year:
            query["year"] = year

        url: str = f"{TMDB_BASE_URL}{TMDB_SEARCH_MOVIE}?{urllib.parse.urlencode(query)}"

        try:
            with urllib.request.urlopen(url) as response:
                data: Dict[str, Any] = json.loads(response.read().decode("utf-8"))
                if self.debug:
                    self.log.debug(f"TMDb response for '{title}': {json.dumps(data, indent=2)}")

                results: Optional[list[TMDbMovieResult]] = data.get("results")

                if not results:
                    self.log.debug(f"No TMDb match for: {title} ({year})")
                    return None

                return results[0]
        except Exception as e:
            self.log.error(f"TMDb API error: {e}")
            return None
