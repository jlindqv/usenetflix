"""
TMDb client protocol for NZB Kodi plugin.

This module defines the TMDbClientProtocol, specifying the interface that
any TMDb client implementation must provide. This allows Views, Actions,
and other parts of the plugin to query TMDb for movie metadata without
depending on a specific implementation.
"""

from typing import Protocol, Optional, Dict

class TMDbClientProtocol(Protocol):
    """
    Protocol that defines the interface for TMDb client classes.

    Any class implementing this protocol should provide methods to search
    for movies and retrieve relevant metadata in a consistent dictionary format.
    """

    def search_movie(self, title: str, year: Optional[int] = None) -> Optional[Dict]:
        """
        Search for a movie on TMDb by title and optional release year.

        Args:
            title (str): Movie title to search for.
            year (Optional[int]): Release year to filter results, if known.

        Returns:
            Optional[Dict]: Dictionary containing metadata for the first matching
                            movie (e.g., id, title, release_date, poster_path),
                            or None if no match is found.
        """
        ...
