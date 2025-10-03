"""
Views module for Kodi plugin.

Responsible for rendering NZB files in Kodi directory, fetching metadata
from TMDb, caching results, and adding admin tools.
"""

import xbmcgui
import time
import urllib.parse
from typing import Any, Optional, Dict, List, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from resources.lib.base import BasePluginClass
from resources.lib.kodiui import KodiUI
from resources.lib.nzb_manager import NZBManager
from resources.lib.db.nzb_entry import NZBEntry
from resources.lib.protocols import TMDbClientProtocol, DatabaseProtocol
from resources.lib.utils import add_file_item, end_directory, notify
from resources.lib.kodi_independent_utils import to_bool

MAX_CONCURRENT_TMDB = 5

class Views(BasePluginClass):
    """
    Handles rendering Kodi lists with NZB files, fetching metadata from TMDb,
    caching results, and adding admin tools.
    """
    kodiui: KodiUI
    db: DatabaseProtocol
    tmdb: Optional[TMDbClientProtocol]
    _metadata_fetch_cache: Dict[str, Dict[str, Union[NZBEntry, None, float]]]
    _cache_ttl: int

    def __init__(self, database: DatabaseProtocol, tmdb_client: Optional[TMDbClientProtocol] = None) -> None:
        super().__init__()
        self.kodiui = KodiUI(self.config)
        self.db = database
        self.tmdb = tmdb_client

        # Cache structure: filename -> {"meta": NZBEntry | None, "timestamp": float}
        self._metadata_fetch_cache = {}
        self._cache_ttl = 60  # seconds before metadata can be fetched again

    # ---------------- Helpers ----------------

    @staticmethod
    def extract_year(meta: Optional[Dict[str, Any]], fallback: Optional[Union[str, int]]) -> Optional[int]:
        """
        Extract the release year from metadata or fallback value.

        Args:
            meta (Optional[Dict[str, Any]]): Metadata dictionary (may contain 'release_date').
            fallback (Optional[Union[str, int]]): Fallback year if metadata missing.

        Returns:
            Optional[int]: Year as integer, or None if unavailable.
        """
        try:
            if meta and meta.get("release_date"):
                return int(str(meta["release_date"])[:4])
            return int(fallback) if fallback else None
        except ValueError:
            return None

    def _get_cached_metadata(self, filename: str) -> Optional[NZBEntry]:
        """Return metadata from cache if still valid, else None."""
        cache_entry = self._metadata_fetch_cache.get(filename)
        if cache_entry:
            if time.time() - float(cache_entry['timestamp']) < self._cache_ttl:
                meta = cache_entry['meta']
                return meta if isinstance(meta, NZBEntry) else None
        return None

    def _deduplicate_files(self, files: List[NZBEntry]) -> List[NZBEntry]:
        """Remove duplicate NZB files by filename (keeps first occurrence)."""
        seen: set[str] = set()
        unique: List[NZBEntry] = []
        for entry in files:
            fname = entry.filename
            if not fname:
                self.logger.debug("Skipping NZB entry without filename.")
                continue
            if fname in seen:
                self.logger.debug(f"Skipping duplicate NZB: {fname}")
                continue
            seen.add(fname)
            unique.append(entry)
        return unique

    # ---------------- Main Render ----------------

    def render_main_list(self, handle: int, nzb_path: str) -> None:
        """
        Render the main Kodi list for NZB files in a directory.

        Args:
            handle (int): Kodi plugin handle.
            nzb_path (str): Path to NZB directory.
        """
        nzb_manager = NZBManager(nzb_path)
        
        files: List[NZBEntry] = self._deduplicate_files(nzb_manager.list_files())

        if not files:
            notify(self.config.constants.ADDON_NAME, "No files found in directory.", duration=3000)

        if self.config.show_admin_tools():
            self._add_admin_entries(handle)

        tmdb_tasks: List[NZBEntry] = []

        for entry in files:

            nzb_record = self.db.get_nzb_by_filename(entry.filename)
            if nzb_record:
                self._add_nzb_item(handle, nzb_path, NZBEntry.from_db(nzb_record))
                continue

            cached_entry = self._get_cached_metadata(entry.filename)
            if cached_entry:
                self._add_nzb_item(handle, nzb_path, cached_entry)
                continue

            self._add_nzb_item(handle, nzb_path, entry)

            if self.tmdb:
                self._metadata_fetch_cache[entry.filename] = {"meta": None, "timestamp": time.time()}
                tmdb_tasks.append(entry)

        if tmdb_tasks and self.tmdb:
            with ThreadPoolExecutor(max_workers=MAX_CONCURRENT_TMDB) as executor:
                futures = {
                    executor.submit(self._fetch_metadata_async, handle, nzb_path, entry): entry
                    for entry in tmdb_tasks
                }
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        failed_entry = futures.get(future)
                        fname = failed_entry.filename if failed_entry else "unknown"
                        self.logger.error(f"TMDb fetch failed for {fname}: {e}")

        end_directory(handle)

    # ---------------- TMDb Fetch ----------------

    def _fetch_metadata_async(self, handle: int, nzb_path: str, entry: NZBEntry) -> None:
        """
        Fetch metadata from TMDb asynchronously, update DB/cache, and add to Kodi list.

        Args:
            handle (int): Kodi plugin handle.
            nzb_path (str): Path to NZB directory.
            entry (NZBEntry): NZB entry to fetch metadata for.
        """
        try:
            cache_entry = self._metadata_fetch_cache.get(entry.filename)
            if cache_entry and cache_entry['meta']:
                entry_with_meta = cache_entry['meta']
                assert isinstance(entry_with_meta, NZBEntry)
            else:
                if not self.tmdb:
                    return

                meta = self.tmdb.search_movie(entry.title, int(entry.year) if entry.year else None)
                if not meta:
                    return

                entry_with_meta = NZBEntry(
                    filename=entry.filename,
                    title=meta.get("title", entry.title),
                    year=int(meta.get("release_date", "0")[:4]) if meta.get("release_date") else entry.year,
                    tmdb_id=meta.get("id"),
                    poster_url=f"{self.config.constants.TMDB_POSTER}{meta['poster_path']}" if meta.get("poster_path") else None,
                    fanart_url=None,
                    metadata_json=self.db.serialize_metadata(meta)
                )

                self.db.insert_or_update_nzb(entry_with_meta.to_dict())
                self._metadata_fetch_cache[entry.filename] = {"meta": entry_with_meta, "timestamp": time.time()}

            self._add_nzb_item(handle, nzb_path, entry_with_meta)

        except Exception as e:
            self.log.error(f"Failed to fetch metadata for {entry.filename}: {e}")

        end_directory(handle)

    # ---------------- Kodi UI ----------------

    def _add_nzb_item(self, handle: int, nzb_path: str, entry: NZBEntry) -> None:
        """
        Add a single NZB entry to the Kodi list.

        Args:
            handle (int): Kodi plugin handle.
            nzb_path (str): NZB directory path.
            entry (NZBEntry): Entry to add.
        """
        status_suffix: str = " [*]" if entry.status.lower() == "sent" else ""
        metadata: Dict[str, Any] = self.db.deserialize_metadata(entry.metadata_json) if entry.metadata_json else {}
        poster_url: str = self.kodiui.get_poster_url(nzb_path, entry)

        list_item = xbmcgui.ListItem(label=f"{entry.title} ({entry.year}){status_suffix}" if entry.year else f"{entry.title}{status_suffix}")
        info = list_item.getVideoInfoTag()
        info.setTitle(metadata.get("title", entry.title))
        info.setPlot(metadata.get("overview", ""))
        info.setGenres(["NZB"])
        info.setYear(self.extract_year(metadata, entry.year))
        
        add_file_item(
            handle=handle,
            url=f"plugin://{self.config.constants.ADDON_ID}/?action=play&file={urllib.parse.quote_plus(entry.filename)}",
            listitem=list_item,
            art={"thumb": poster_url, "icon": "DefaultVideo.png", "poster": poster_url}
        )

    def _add_admin_entries(self, handle: int) -> None:
        """
        Add admin tools entries to Kodi list (rescan DB, clean DB, test SAB connection).

        Args:
            handle (int): Kodi plugin handle.
        """
        add_file_item(
            handle=handle,
            url=f"plugin://{self.config.constants.ADDON_ID}/?action=refresh_database&path={urllib.parse.quote_plus(self.config.get_nzb_path())}",
            listitem=xbmcgui.ListItem(label="[Refresh database]"),
            art={"icon": "DefaultAddonsUpdates.png"}
        )

        # Test SABnzbd-connection
        show_help = to_bool(self.config.get_setting(self.config.constants.SHOW_API_KEY_HELP, default="false"))
        sab_key = self.config.get_sabnzbd_api_key()

        icon = "DefaultIconWarning.png" if show_help and not sab_key else "DefaultNetwork.png"
        sab_label = "[Test SABnzbd-connection]"
        
        if show_help and not sab_key:
            sab_label += " [MISSING API KEY]"

        add_file_item(
            handle=handle,
            url=f"plugin://{self.config.constants.ADDON_ID}/?action=test_sab_connection",
            listitem=xbmcgui.ListItem(label=sab_label),
            art={"icon": icon}
        )
