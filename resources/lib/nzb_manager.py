"""
NZB Manager module.

Provides the `NZBManager` class for listing and parsing NZB files
from a given directory. Relies on `NZBFile` for metadata extraction.
"""

import os
from typing import List
from resources.lib.nzb_file import NZBFile
from resources.lib.db.nzb_entry import NZBEntry
from .logger import Logger

class NZBManager:
    """
    Manages NZB files located in a specified directory.

    Provides methods to list NZB files and extract metadata using NZBFile.
    """

    log: Logger
    nzb_path: str

    def __init__(self, nzb_path: str) -> None:
        """
        Initialize the NZBManager.

        Args:
            nzb_path (str): Directory containing NZB files.
        """
        self.log = Logger()
        self.nzb_path = nzb_path

    def list_files(self) -> List[NZBEntry]:
        """
        List all NZB files in the directory and parse their metadata.

        Returns:
            List[NZBEntry]: List of NZBEntry objects representing each NZB file.
        """
        if not os.path.isdir(self.nzb_path):
            self.log.error(f"NZB path does not exist or is not a directory: {self.nzb_path}")
            return []

        result: List[NZBEntry] = []

        try:
            for f in os.listdir(self.nzb_path):
                if f.lower().endswith(".nzb"):
                    nzb_file = NZBFile(os.path.join(self.nzb_path, f))
                    meta = nzb_file.to_dict()
                    result.append(
                        NZBEntry(
                            filename=meta["filename"],
                            title=meta.get("title"),
                            year=meta.get("year"),
                            category=meta.get("category"),
                        )
                    )
        except Exception as e:
            self.log.error(f"Could not list NZB files: {e}")
        
        return result
