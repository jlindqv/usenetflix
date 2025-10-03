"""
NZBFile module.

Provides the `NZBFile` class which represents a single NZB file with
metadata extraction, category detection, and cleaned binary content.
"""

import os
import re
from typing import Optional
from resources.lib.base import BasePluginClass
from resources.lib.types import NZBItem

class NZBFile(BasePluginClass):
    """
    Represents an NZB file and provides utility methods for metadata
    extraction, category detection, and content cleaning.

    Attributes:
        path (str): Full path to the NZB file.
        filename (str): File name without path.
        title (str): Parsed movie/show title.
        year (Optional[int]): Parsed release year.
        category (str): Detected category based on mapping or default.
    """

    path: str
    filename: str
    title: str
    year: Optional[int]
    category: str

    def __init__(self, path):
        """
        Initialize NZBFile with path, parse metadata, and detect category.

        Args:
            path (str): Full path to the NZB file.
        """
        super().__init__()

        self.path: str = path
        self.filename: str = os.path.basename(path)

        # Parse metadata and detect category
        self._parse_movie_info()

    def _remove_release_suffixes(self, title) -> str:
        """
        Remove common release tags from a movie/show title.

        Args:
            title (str): Original title string.

        Returns:
            str: Cleaned title with release suffixes removed.
        """
        if not self.config.constants.RELEASE_SUFFIXES:
            return title.strip()
        pattern = r'\b(' + '|'.join(self.config.constants.RELEASE_SUFFIXES) + r')\b'
        return re.sub(pattern, '', title, flags=re.IGNORECASE).strip()

    def _parse_movie_info(self) -> None:
        """
        Parse title and year from the filename and assign attributes.

        Extracts the year if present (format 19xx or 20xx), cleans the
        title from release suffixes, and assigns the category using
        `detect_category`.
        """
        name: str = os.path.splitext(self.filename)[0]
        clean_name: str = name.replace(".", " ").replace("_", " ")

        # Find year 19xx or 20xx
        match = re.search(r'\b(19|20)\d{2}\b', clean_name)
        year: Optional[int] = None

        if match:
            year_str = match.group(0)
            year_index: int = clean_name.find(year_str)
            title: str = clean_name[:year_index].strip()
            try:
                year = int(year_str)
            except ValueError:
                year = None
        else:
            title: str = clean_name.strip()
            year = None

        title = self._remove_release_suffixes(title)

        if not title and year:
            title = str(year)

        # Assign attributes
        self.title = title
        self.year = year
        self.category = self.detect_category()

    def detect_category(self, filename: Optional[str] = None) -> str:
        """
        Detect NZB category based on filename and configured tags.

        Args:
            filename (Optional[str]): Filename to use for detection. Defaults
                                      to self.filename if not provided.

        Returns:
            str: Detected category or default category if no match found.
        """
        mapping = self.config.get_category_mapping()
        default_cat = self.config.get_default_category()
        name = filename or self.filename

        for category, tags in mapping.items():
            if any(tag in name for tag in tags):
                self.logger.debug(f"Detected category '{category}' for file '{name}'")
                return category

        self.logger.debug(f"No category match for '{name}', using default '{default_cat}'")
        return default_cat

    def clean_content(self) -> bytes:
        """
        Return cleaned binary content of the NZB file.

        BOM is removed if present and leading whitespace/newlines are stripped.

        Returns:
            bytes: Cleaned NZB content.
        """
        try:
            with open(self.path, "rb") as f:
                content = f.read()

            # Remove UTF-8 BOM if present
            if content.startswith(b'\xef\xbb\xbf'):
                content = content[3:]

            return content.lstrip()
        except Exception as e:
            self.logger.error(f"Failed to clean NZB file: {self.path} - {e}")
            return b""

    def to_dict(self) -> NZBItem:
        """
        Convert NZBFile to a dictionary representation.

        Returns:
            NZBItem: Dictionary containing metadata of the NZB file.
        """
        return {
            "path": self.path,
            "filename": self.filename,
            "title": self.title,
            "year": self.year,
            "category": self.category
        }

    def __repr__(self) -> str:
        """
        Return detailed representation for debugging.

        Returns:
            str: Formatted string representing the NZBFile object.
        """
        return f"<NZBFile filename={self.filename} title={self.title!r} year={self.year} category={self.category}>"
