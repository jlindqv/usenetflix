"""
NZB Entry module.

Provides the `NZBEntry` dataclass to represent an NZB file
and its associated metadata, including title, year, TMDb info,
status, category, poster/fanart URLs, and serialized metadata.

Includes helper methods for creating instances from database records
and converting to dictionary representations.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Dict, Optional, Any

@dataclass
class NZBEntry:
    """
    Represents a single NZB file entry with associated metadata.

    Attributes:
        filename (str): Name of the NZB file.
        title (str): Human-readable title for the NZB.
        year (Optional[int]): Release year, if known.
        tmdb_id (Optional[int]): TMDb movie ID, if metadata is available.
        status (str): Current status of the NZB (default: "new").
        category (Optional[str]): NZB category or type.
        poster_url (Optional[str]): URL or local path to poster image.
        fanart_url (Optional[str]): URL or local path to fanart image.
        metadata_json (Optional[str]): Serialized JSON with full metadata.
    """
    filename: str
    title: str
    year: Optional[int] = None
    tmdb_id: Optional[int] = None
    status: str = "new"
    category: Optional[str] = None
    poster_url: Optional[str] = None
    fanart_url: Optional[str] = None
    metadata_json: Optional[str] = None

    @classmethod
    def from_db(cls, db_record: Optional[Dict[str, Any]]) -> Optional[NZBEntry]:
        """
        Create an NZBEntry instance from a database record.

        Args:
            db_record (Optional[Dict[str, Any]]): Dictionary representing a DB row.

        Returns:
            Optional[NZBEntry]: NZBEntry instance, or None if input is None.
        """
        if not db_record:
            return None
        return cls(
            filename=db_record.get("filename", ""),
            title=db_record.get("title") or db_record.get("filename", ""),
            year=db_record.get("year"),
            tmdb_id=db_record.get("tmdb_id"),
            status=db_record.get("status", "new"),
            category=db_record.get("category"),
            poster_url=db_record.get("poster_url"),
            fanart_url=db_record.get("fanart_url"),
            metadata_json=db_record.get("metadata_json"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the NZBEntry to a dictionary representation.

        Returns:
            Dict[str, Any]: Dictionary of all fields suitable for storage or JSON serialization.
        """
        return asdict(self)

    def set_poster(self, tmdb_poster_path: Optional[str], tmdb_constants: Any) -> None:
        """
        Set the poster URL for this entry using TMDb constants.

        Args:
            tmdb_poster_path (Optional[str]): Relative path returned from TMDb API.
            tmdb_constants (Any): Object or config containing TMDb URL prefix (TMDB_POSTER).

        Notes:
            If tmdb_poster_path is None, the poster_url is left unchanged.
        """
        if tmdb_poster_path:
            self.poster_url = f"{tmdb_constants.TMDB_POSTER}{tmdb_poster_path}"
