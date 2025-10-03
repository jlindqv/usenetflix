"""
Actions module for Kodi plugin.

Handles user-triggered actions such as playing NZB files, sending them
to SABnzbd, cleaning the database, and testing SABnzbd connectivity.
"""

import os
import xbmc
import xbmcgui
from resources.lib.base import BasePluginClass
from resources.lib.sabnzbd_client import SABnzbdClient
from resources.lib.nzb_file import NZBFile
from resources.lib.db.nzb_entry import NZBEntry
from resources.lib.protocols import DatabaseProtocol, TMDbClientProtocol
from typing import Optional
from resources.lib.utils import notify, log_and_notify, end_directory
from resources.lib.kodi_independent_utils import normalize_sab_response
from resources.lib.types import SabResponse

class Actions(BasePluginClass):
    """
    Handles user-triggered actions within the Kodi plugin.

    Provides methods to send NZB files to SABnzbd, clean stale database
    entries, test SABnzbd connectivity, and update database with TMDb
    metadata.
    """

    db: Optional[DatabaseProtocol]
    sab: Optional[SABnzbdClient]

    def __init__(self, db: DatabaseProtocol) -> None:
        """
        Initialize the Actions handler.

        Args:
            db: Database instance for metadata storage.
        """
        super().__init__()

        self.db = db
        self.sab = None  # Will be initialized on demand

    # ---------------- SABnzbd Handling ----------------

    def _ensure_sab_client(self) -> bool:
        """
        Ensure SABnzbd client is initialized.

        Returns:
            bool: True if client is ready, False otherwise.
        """
        if not self.sab:
            try:
                self.sab = SABnzbdClient(
                    self.config.get_sabnzbd_host(),
                    self.config.get_sabnzbd_api_key()
                )
            except ValueError:
                return False
        return True

    def handle_play_action(self, filename: str, handle: int, nzb_path: str) -> None:
        """
        Send a selected NZB file to SABnzbd for download.

        Args:
            filename (str): NZB file name.
            handle (int): Kodi plugin handle for UI updates.
            nzb_path (str): Path to NZB file directory.
        """
        full_path: str = os.path.join(nzb_path, filename)

        if not os.path.isfile(full_path):
            notify(self.config.constants.ADDON_NAME, f"File not found:\n{full_path}", icon=xbmcgui.NOTIFICATION_ERROR)
            end_directory(handle)
            return

        if not self._ensure_sab_client():
            end_directory(handle)
            return

        try:
            nzbfile = NZBFile(full_path)
            category: str = nzbfile.detect_category(filename)

            response: SabResponse = normalize_sab_response(
                self.sab.send_nzb(full_path, category=category)
            )

            if not response.get("status"):
                raise Exception(f"SABnzbd returned unexpected response: {response}")

            self.db.update_status_for_nzb(filename, "sent")
            notify(self.config.constants.ADDON_NAME, "Sent to SABnzbd!")
            xbmc.executebuiltin("Container.Refresh")
            self.logger.info(f"Sent {filename} to SABnzbd with category {category}")

        except Exception as e:
            log_and_notify(self.logger, self.config.constants.ADDON_NAME, f"Could not send NZB. {e}")

        end_directory(handle)

    # ---------------- Database Cleanup ----------------

    def handle_clean_action(self, handle: int, end_after: bool = True) -> None:
        """
        Remove stale database entries for missing NZB files.

        Args:
            handle (int): Kodi plugin handle for UI updates.
        """
        removed = self.db.clean_missing_files_from_db()
        
        notify(
            self.config.constants.ADDON_NAME,
            f"Removed {removed} entr{'y' if removed == 1 else 'ies'} from database." if removed > 0 else "Database is already clean.",
            duration=3000,
            icon=xbmcgui.NOTIFICATION_ERROR
        )

        if end_after:
            end_directory(handle)

    # ---------------- SABnzbd Connection Test ----------------

    def test_sabnzbd_connection(self, handle: int) -> None:
        """
        Test connectivity with SABnzbd and show result in Kodi.

        Args:
            handle (int): Kodi plugin handle for UI updates.
        """
        if not self._ensure_sab_client():
            return

        success, msg = self.sab.test_connection()
        notify(self.config.constants.ADDON_NAME, msg, duration=3000)
        end_directory(handle)

    # ---------------- Database Update ----------------

    def handle_update_database(
        self,
        handle: int,
        nzb_path: str,
        tmdb_client: Optional[TMDbClientProtocol] = None,
        max_concurrent_tmdb: int = 5,
        end_after: bool = True
    ) -> None:
        """
        Scan NZB directory for new files and update the database.
        Optionally fetch TMDb metadata for missing entries or missing posters.

        Args:
            handle (int): Kodi plugin handle.
            nzb_path (str): Path to NZB files.
            tmdb_client (Optional[TMDbClientProtocol]): TMDb client for metadata.
            max_concurrent_tmdb (int): Maximum concurrent TMDb requests.
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        from resources.lib.nzb_manager import NZBManager

        nzb_manager = NZBManager(nzb_path)
        files: list[NZBEntry] = nzb_manager.list_files()
        added = 0
        tmdb_tasks = []

        for item in files:
            filename = item.filename
            nzb_entry = self.db.get_nzb_by_filename(filename)

            if not nzb_entry:
                # New file – add to the database
                entry = NZBEntry(
                    filename=filename,
                    title=item.title or filename,
                    year=item.year,
                    status="new",
                    tmdb_id=None,
                    category=None,
                    poster_url=None,
                    fanart_url=None,
                    metadata_json=None,
                )
                self.db.insert_or_update_nzb(entry.to_dict())
                added += 1

                if tmdb_client:
                    tmdb_tasks.append((filename, entry.title, entry.year))
            else:

                # Only fetch TMDb metadata if the NZB entry is missing a poster.
                # We rely on `poster_url` as the indicator for whether TMDb data
                # has already been applied. This avoids unnecessary lookups and
                # ensures that local posters or previously fetched TMDb posters
                # are not overwritten.

                if tmdb_client and not nzb_entry.get("poster_url"):
                    tmdb_tasks.append((filename, nzb_entry["title"], nzb_entry["year"]))

        # Concurrent TMDb-request
        if tmdb_client and tmdb_tasks:
            with ThreadPoolExecutor(max_workers=max_concurrent_tmdb) as executor:
                futures = {
                    executor.submit(self._fetch_metadata_for_file, tmdb_client, filename, title, year): filename
                    for filename, title, year in tmdb_tasks
                }
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        self.logger.error(f"TMDb fetch failed for {futures[future]}: {e}")

        notify(self.config.constants.ADDON_NAME, f"Database updated, {added} new NZB(s) added.", duration=3000)
        xbmc.executebuiltin("Container.Refresh")
        
        if end_after:
            end_directory(handle)

    def _fetch_metadata_for_file(
        self,
        tmdb_client: TMDbClientProtocol,
        filename: str,
        title: str,
        year: Optional[int],
    ) -> None:
        """
        Helper method to fetch metadata from TMDb for a single NZB file.

        Args:
            tmdb_client (TMDbClientProtocol): TMDb client instance.
            filename (str): NZB filename.
            title (str): Movie/show title.
            year (Optional[int]): Release year for search.
        """
        try:
            meta = tmdb_client.search_movie(title, int(year) if year else None)
            if not meta:
                return

            entry = NZBEntry(
                filename=filename,
                title=meta.get("title", title),
                year=int(meta.get("release_date", "0")[:4]) if meta.get("release_date") else year,
                tmdb_id=meta.get("id"),
                status="new",
                poster_url=f"{self.config.constants.TMDB_POSTER}{meta['poster_path']}" if meta.get("poster_path") else None,
                fanart_url=f"{self.config.constants.TMDB_FANART}{meta['backdrop_path']}" if meta.get("backdrop_path") else None,
                metadata_json=self.db.serialize_metadata(meta),
            )
            self.db.insert_or_update_nzb(entry.to_dict())

        except Exception as e:
            self.logger.error(f"Failed to fetch metadata for {filename}: {e}")
