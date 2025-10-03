"""
Database protocol definitions for NZB Kodi plugin.

This module defines the DatabaseProtocol, which specifies the interface
that any database class must implement to be compatible with the plugin.

It allows Views and Actions to interact with a database in a uniform way
without depending on a specific implementation (e.g., SQLite, in-memory).
"""

from typing import Protocol, Optional, Dict

class DatabaseProtocol(Protocol):
    """
    Protocol that defines the methods required from a database backend.

    Any class implementing this protocol should provide methods to:
    - Retrieve NZB entries by filename
    - Insert or update NZB entries
    - Serialize/deserialize metadata
    - Update status of NZB entries
    - Clean up stale entries for missing files
    """

    def get_nzb_by_filename(self, filename: str) -> Optional[Dict]:
        """
        Retrieve an NZB entry by its filename.

        Args:
            filename (str): Filename of the NZB file to query.

        Returns:
            Optional[Dict]: Dictionary containing NZB metadata, or None if not found.
        """
        ...

    def insert_or_update_nzb(self, nzb_data: Dict) -> None:
        """
        Insert a new NZB entry or update an existing one.

        Args:
            nzb_data (Dict): Dictionary containing NZB metadata fields.
        """
        ...

    def serialize_metadata(self, meta: Dict) -> str:
        """
        Serialize a metadata dictionary into a string for storage.

        Args:
            meta (Dict): Metadata dictionary to serialize.

        Returns:
            str: Serialized metadata string (JSON or similar format).
        """
        ...

    def deserialize_metadata(self, meta_json: str) -> Dict:
        """
        Deserialize a metadata string back into a dictionary.

        Args:
            meta_json (str): Serialized metadata string.

        Returns:
            Dict: Parsed metadata dictionary.
        """
        ...

    def update_status_for_nzb(self, filename: str, status: str) -> None:
        """
        Update the status field for a given NZB entry.

        Args:
            filename (str): Filename of the NZB.
            status (str): New status value (e.g., "new", "sent").
        """
        ...

    def clean_missing_files_from_db(self) -> int:
        """
        Remove NZB entries that no longer exist in the filesystem.

        Returns:
            int: Number of database entries removed.
        """
        ...
