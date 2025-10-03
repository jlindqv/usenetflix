"""
Helper class for Kodi UI elements and poster management.

Provides utilities to resolve poster paths/URLs for NZB files,
falling back to a default image if necessary.
"""

import os
from typing import Any
from resources.lib.db.nzb_entry import NZBEntry
import xbmcvfs
import xbmcaddon

class KodiUI:
    """
    Kodi UI helper for resolving poster images and other media elements.
    """

    config: Any
    addon_path: str

    def __init__(self, config: Any) -> None:
        """
        Initialize KodiUI with plugin configuration.

        Args:
            config: Instance of plugin configuration class
        """
        self.config = config
        self.addon_path = xbmcaddon.Addon().getAddonInfo("path")

    def get_default_poster_path(self) -> str:
        """
        Get the full path to the plugin's default poster image.

        Returns:
            str: Local filesystem path to default poster
        """
        return xbmcvfs.translatePath(
            os.path.join(self.config.get_addon().getAddonInfo('path'), "resources", "media", "default_poster.png")
        )

    def get_poster_url(self, nzb_path: str, nzb_entry: NZBEntry) -> str:
        """
        Return the poster URL for a given NZB entry.

        Resolution order:
            1. Local poster in NZB folder with matching name.
            2. TMDb poster if available.
            3. Plugin's default poster.
            4. Kodi built-in default video icon.

        Args:
            nzb_path (str): Path to NZB directory
            nzb_entry (NZBEntry): NZB entry object

        Returns:
            str: URL/path to poster image
        """

        # 1. Local poster matching NZB filename
        local_poster_path: str = os.path.join(nzb_path, f"{os.path.splitext(nzb_entry.filename)[0]}.jpg")
        if os.path.isfile(local_poster_path):
            return local_poster_path

        # 2. TMDb-poster
        if nzb_entry.poster_url:
            return nzb_entry.poster_url

        # 3. Default plugin poster
        addon_media_path: str = os.path.join(self.addon_path, "resources", "media", "default_poster.png")
        
        # Convert via xbmcvfs for Kodi 21+
        if xbmcvfs.exists(addon_media_path):
            return addon_media_path

        # 4. Fallback to Kodi default
        return "DefaultVideo.png"
