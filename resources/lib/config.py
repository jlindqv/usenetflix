"""
Configuration management for the UsenetFlix Kodi plugin.

This module provides a singleton Config class that handles access to
addon settings, constants, API keys, and category mappings. It also
offers helpers to load or populate settings from external files or
SABnzbd.
"""

import os
from typing import Optional, List, Dict, Tuple
import xbmcvfs
import xbmcaddon
from resources.lib import constants
from .logger import Logger
from resources.lib.sabnzbd_client import SABnzbdClient

class Config:
    """
    Singleton configuration manager for the plugin.

    Responsibilities:
    - Access addon settings safely with defaults.
    - Resolve paths (NZB directory, addon data directory).
    - Retrieve API keys and SABnzbd host information.
    - Build and populate category mappings.
    - Load missing keys from text files in the NZB directory.
    """

    _instance: Optional["Config"] = None

    def __new__(cls, *args, **kwargs) -> "Config":
        """
        Ensure only one instance of Config exists (singleton pattern).
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init(*args, **kwargs)
        return cls._instance

    def _init(self) -> None:
        """
        Initialize the Config instance.

        Sets up:
        - Constants from the constants module.
        - Logger instance.
        - xbmcaddon.Addon instance for reading/writing addon settings.
        """
        self.constants = constants
        self.log: Logger = Logger()
        self.addon: xbmcaddon.Addon = xbmcaddon.Addon(id=constants.ADDON_ID)

    # ---------- Core Settings ----------
    def get_addon(self) -> xbmcaddon.Addon:
        """Return the xbmcaddon.Addon instance."""
        return self.addon

    def get_setting(self, id: str, default: str = "") -> str:
        """
        Retrieve a setting value by key, returning a default if missing or empty.

        Args:
            id (str): Setting key.
            default (str): Fallback value if the setting is empty.

        Returns:
            str: The setting value.
        """
        try:
            value: str = self.addon.getSetting(id).strip() or default
        except Exception:
            value = default
        return value

    def get_tmdb_api_key(self) -> str:
        """Return the stored TMDb API key."""
        return self.get_setting(constants.TMDB_API_KEY)

    def get_sabnzbd_api_key(self) -> str:
        """Return the stored SABnzbd API key."""
        return self.get_setting(constants.SABNZBD_API_KEY)

    def get_sabnzbd_host(self) -> str:
        """Return the SABnzbd host setting."""
        return self.get_setting(constants.SABNZBD_HOST)

    def get_nzb_path(self) -> Optional[str]:
        """
        Return the NZB path if it exists and is a directory, else None.

        Returns:
            Optional[str]: Valid NZB path or None.
        """
        path: str = self.get_setting(constants.NZB_PATH)
        return path if path and os.path.isdir(path) else None

    def get_default_category(self) -> str:
        """Return the default category for NZBs (default: 'movies')."""
        return self.get_setting("default_category", default="movies")

    def show_admin_tools(self) -> bool:
        """Return True if admin tools should be displayed, False otherwise."""
        return self.get_setting(constants.SHOW_ADMIN_TOOLS, default="false").lower() == "true"

    def get_category_mapping(self) -> Dict[str, List[str]]:
        """
        Parse the category-to-tags mapping from settings.

        Returns:
            Dict[str, List[str]]: Mapping of category names to lowercase tags.
        """
        raw_mapping: str = self.get_setting(constants.CATEGORY_MAPPING)
        mapping: Dict[str, List[str]] = {}
        if not raw_mapping:
            return mapping

        for pair in raw_mapping.split(";"):
            if ":" not in pair:
                continue
            cat, tags = pair.split(":")
            mapping[cat.strip()] = [t.strip().lower() for t in tags.split(",") if t.strip()]
        return mapping

    def get_data_dir(self) -> str:
        """
        Return the path to the plugin's data directory.

        Returns:
            str: Absolute path to addon data directory.
        """
        return xbmcvfs.translatePath(f"special://profile/addon_data/{constants.ADDON_ID}")

    # ---------- API Key Helpers ----------
    def try_load_api_keys_from_files(self) -> List[str]:
        """
        Load API keys (and optional hosts) from text files in the NZB directory.

        If keys are found and differ from current settings, store them
        in addon settings.

        Returns:
            List[str]: Services for which keys/hosts were newly set.
        """
        nzb_path: Optional[str] = self.get_nzb_path()
        if not nzb_path:
            return []

        loaded_services: List[str] = []

        api_services: List[Tuple[str, Optional[str], str, str]] = [
            (constants.SERVICE_SABNZBD, constants.SABNZBD_HOST, constants.SABNZBD_API_KEY, constants.SABNZBD_API_KEY_FILE),
            (constants.SERVICE_TMDB,    None,                   constants.TMDB_API_KEY,    constants.TMDB_API_KEY_FILE),
        ]

        for label, host_setting, key_setting, filename in api_services:
            host_set: Optional[str] = host_setting and self.get_setting(host_setting)
            key_set: str = self.get_setting(key_setting)

            path: str = os.path.join(nzb_path, filename)
            if not os.path.isfile(path):
                continue

            try:
                with open(path, "r", encoding="utf-8") as f:
                    content: str = f.read().strip()
                if not content:
                    continue

                key: str = content
                host: Optional[str] = None
                if "@" in content:
                    parts: List[str] = content.split("@", 1)
                    if len(parts) == 2:
                        key, host = parts

                updated: bool = False
                if key and key_set != key:
                    self.addon.setSetting(key_setting, key)
                    updated = True
                if host_setting and host and host_set != host:
                    self.addon.setSetting(host_setting, host)
                    updated = True
                if updated:
                    loaded_services.append(label)

            except Exception as e:
                self.log.error(f"Error reading {filename}: {e}")

        return loaded_services

    # ---------- Category Mapping Helpers ----------
    def try_populate_category_mapping(self) -> Optional[str]:
        """
        Populate category mapping if empty.

        Tries the following sources in order:
            1. File in NZB directory
            2. SABnzbd API

        Returns:
            Optional[str]: Source used ("file", "sabnzbd") or None if no mapping could be set.
        """
        if self.get_setting(constants.CATEGORY_MAPPING):
            return None

        # Step 1: File in NZB folder
        nzb_path: Optional[str] = self.get_nzb_path()
        if nzb_path:
            mapping_file: str = os.path.join(nzb_path, constants.CATEGORY_MAPPING_FILE)
            if os.path.isfile(mapping_file):
                try:
                    with open(mapping_file, "r", encoding="utf-8") as f:
                        lines: List[str] = [line.strip() for line in f if ":" in line and not line.startswith("#")]
                        if lines:
                            self.addon.setSetting(constants.CATEGORY_MAPPING, ";".join(lines))
                            return "file"
                except Exception as e:
                    self.log.error(f"Failed to read {constants.CATEGORY_MAPPING_FILE}: {e}")
        
        # Step 2: SABnzbd categories
        try:
            host: str = self.get_sabnzbd_host()
            api_key: str = self.get_sabnzbd_api_key()
            if host and api_key:
                sab: SABnzbdClient = SABnzbdClient(host, api_key)
                categories: List[str] = sab.get_categories()
                if categories:
                    default_tags: Dict[str, str] = {
                        "uhd": "2160p,UHD",
                        "tv": "hdtv",
                        "hd": "1080p",
                        "sd": "XviD, DVD"
                    }
                    result: List[str] = [f"{cat}:{default_tags.get(cat.lower(), '')}" for cat in categories]
                    self.addon.setSetting(self.constants.CATEGORY_MAPPING, ";".join(result))
                    return "sabnzbd"
        except Exception as e:
            self.log.error(f"Could not get categories from SABnzbd: {e}")

        return None
