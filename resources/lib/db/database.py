"""
Database handler for storing and retrieving NZB metadata.

This module manages a local SQLite database that tracks NZB files,
their metadata (titles, year, status, artwork, etc.), and keeps the
database in sync with the actual files present on disk.
"""

import sqlite3
import os
import json
from typing import Any, Dict, List, Optional
from resources.lib.base import BasePluginClass

class Database(BasePluginClass):
    """
    SQLite database handler for storing NZB metadata.

    Provides methods to insert, update, fetch, serialize/deserialize metadata,
    and clean the database of missing NZB files.

    Attributes:
        db_path (str): Full path to the SQLite database file.
    """

    db_path: str

    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        Initialize the database handler.

        Args:
            db_path (str, optional): Path to the SQLite database file.
                                     If not provided, the default path
                                     from the config will be used.
        """
        super().__init__()

        self.db_path = db_path or os.path.join(
            self.config.get_data_dir(),
            self.config.constants.DB_FILENAME
        )

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        self.logger.debug(f"Using database path: {self.db_path}")
        self._init_db()

    def _init_db(self) -> None:
        """Create the metadata table if it does not exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nzb_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE,
                title TEXT,
                year INTEGER,
                tmdb_id INTEGER,
                status TEXT,
                category TEXT,
                poster_url TEXT,
                fanart_url TEXT,
                metadata_json TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
        self.logger.info("Database initialized and table ensured.")

    def insert_or_update_nzb(self, nzb_data: dict) -> None:
        """
        Insert a new NZB record or update an existing one in the database.

        Uses `INSERT OR REPLACE` to ensure filename uniqueness.

        Args:
            nzb_data (Dict[str, Any]): Dictionary containing NZB metadata with keys:
                - filename: str
                - title: str
                - year: int
                - tmdb_id: Optional[int]
                - status: Optional[str] (default: 'new')
                - category: Optional[str]
                - poster_url: Optional[str]
                - fanart_url: Optional[str]
                - metadata_json: Optional[str]
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
        INSERT OR REPLACE INTO nzb_metadata (
            filename, title, year, tmdb_id, status, category, poster_url, fanart_url, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            nzb_data['filename'],
            nzb_data['title'],
            nzb_data['year'],
            nzb_data.get('tmdb_id'),
            nzb_data.get('status', 'new'),
            nzb_data.get('category'),
            nzb_data.get('poster_url'),
            nzb_data.get('fanart_url'),
            nzb_data.get('metadata_json'),
        ))
        conn.commit()
        conn.close()

    def get_nzb_by_filename(self, filename: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a single NZB record by filename.

        Args:
            filename (str): The filename to search for.

        Returns:
            Optional[Dict[str, Any]]: Dictionary of metadata if found, otherwise None.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM nzb_metadata WHERE filename = ?', (filename,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def serialize_metadata(data: Dict[str, Any]) -> str:
        """
        Convert a metadata dictionary to a JSON string.

        Args:
            data (Dict[str, Any]): Metadata dictionary.

        Returns:
            str: JSON-encoded string of the metadata.
        """
        return json.dumps(data, ensure_ascii=False)

    @staticmethod
    def deserialize_metadata(data: str) -> Dict[str, Any]:
        """
        Convert a JSON string back into a metadata dictionary.

        Args:
            data (str): JSON string.

        Returns:
            Dict[str, Any]: Parsed metadata dictionary, or empty dict if parsing fails.
        """
        try:
            return json.loads(data)
        except Exception:
            return {}

    def remove_missing_files_from_db(self, current_files: List[str]) -> None:
        """
        Remove database entries for NZB files that no longer exist on disk.

        Args:
            current_files (List[str]): Filenames currently present on disk.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT filename FROM nzb_metadata")
        db_filenames = set(row[0] for row in cursor.fetchall())
        current_filenames = set(current_files)
        missing = db_filenames - current_filenames

        if missing:
            self.logger.info(f"Removing {len(missing)} stale entries from database: {', '.join(missing)}")
            cursor.executemany("DELETE FROM nzb_metadata WHERE filename = ?", [(fname,) for fname in missing])
            conn.commit()

        conn.close()

    def clean_missing_files_from_db(self) -> int:
        """
        Check the database against actual files and remove missing entries.

        Returns:
            int: Number of deleted entries.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, filename FROM nzb_metadata")
        rows = cursor.fetchall()
        deleted_count = 0

        for row in rows:
            file_path = os.path.join(self.config.get_nzb_path(), row[1])
            if not os.path.isfile(file_path):
                cursor.execute("DELETE FROM nzb_metadata WHERE id = ?", (row[0],))
                deleted_count += 1

        conn.commit()
        conn.close()
        return deleted_count

    def update_status_for_nzb(self, filename: str, status: str) -> None:
        """
        Update the status field for a given NZB entry.

        Args:
            filename (str): Filename of the NZB.
            status (str): New status value.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('UPDATE nzb_metadata SET status = ? WHERE filename = ?', (status, filename))
        conn.commit()
        conn.close()
        self.logger.info(f"Updated status for '{filename}' to '{status}'")
