"""
UsenetFlixController - Main entry point for the UsenetFlix Kodi plugin.

This module defines the UsenetFlixController class, which handles:
- Initialization of configuration, logging, database, and TMDb client.
- Reading user settings and external API keys.
- Managing plugin routes (playback, admin actions, default views).
- Ensuring prerequisites (API keys, NZB path) are set before use.

It is loaded directly by Kodi when the plugin is launched.
"""

import sys
import urllib.parse
from resources.lib.kodi_independent_utils import to_bool
import xbmcgui
from typing import Optional, Callable, Dict

from resources.lib.base import BasePluginClass
from resources.lib.db.database import Database
from resources.lib.ui.actions import Actions
from resources.lib.ui.views import Views
from resources.lib.tmdb_client import TMDbClient
from resources.lib.utils import end_directory, notify

class UsenetFlixController(BasePluginClass):
    """
    Main controller for the UsenetFlix Kodi plugin.

    Responsibilities:
    - Bootstraps core components: Config, Logger, TMDb, Database, Views, Actions.
    - Loads API keys and category mappings from files or SABnzbd.
    - Handles plugin routing: playback, database maintenance, SABnzbd test, or main view.
    - Performs initial setup tasks such as cleaning the database and verifying prerequisites.
    """

    tmdb: TMDbClient
    db: Database
    views: Views
    handle: int
    params: Dict[str, str]
    action: Optional[str]
    filename: Optional[str]
    nzb_path: str
    actions: Optional[Actions]

    def __init__(self) -> None:
        """
        Initialize the UsenetFlixController.

        Sets up TMDb client, database, views, plugin handle, and URL parameters.
        """
        super().__init__()

        self.tmdb = TMDbClient(self.config.get_tmdb_api_key())
        self.db = Database()
        self.views = Views(self.db, self.tmdb)

        self.handle = int(sys.argv[1])
        self.params = dict(urllib.parse.parse_qsl(sys.argv[2][1:])) if len(sys.argv) > 2 else {}
        self.action = self.params.get("action")
        self.filename = self.params.get("file")
        self.nzb_path = self.config.get_nzb_path()
        self.actions: Optional[Actions] = None

    def initialize(self) -> None:
        """
        Perform one-time initialization tasks before routing.

        Tasks include:
        - Loading API keys from local files if missing in settings.
        - Populating category mapping from file or SABnzbd.
        - Initializing logger and database.
        - Cleaning database if auto-clean is enabled.
        - Verifying required settings (API keys, NZB path).
        """

        # Load API keys from files if needed
        loaded_keys = self.config.try_load_api_keys_from_files()
        if loaded_keys:
            notify(title=self.config.constants.ADDON_NAME, message=f"Read key from file: {', '.join(loaded_keys)}")

        # Populate category mapping if needed
        source = self.config.try_populate_category_mapping()
        if source == "file":
            self.logger.info(f"Populated {self.config.constants.CATEGORY_MAPPING} from {self.config.constants.CATEGORY_MAPPING_FILE}")
            notify(title=self.config.constants.ADDON_NAME, message=f"Got categories from {self.config.constants.CATEGORY_MAPPING_FILE}")
        elif source == "sabnzbd":
            self.logger.info(f"Populated {self.config.constants.CATEGORY_MAPPING} from {self.config.constants.SERVICE_SABNZBD}")
            notify(title=self.config.constants.ADDON_NAME, message=f"Imported Categories from {self.config.constants.SERVICE_SABNZBD}")

        # Initialize logger and database
        self.logger.init(extra_info_fn=self._log_category_mapping)
        self.db._init_db()

        # Auto-clean database if enabled
        if to_bool(self.config.get_setting(self.config.constants.AUTO_CLEAN_DB, default="true")):
            self.db.clean_missing_files_from_db()

        # Startup prerequisite check: only API keys, and only if help is enabled
        if to_bool(self.config.get_setting(self.config.constants.SHOW_API_KEY_HELP, default="false")):
            self._check_prerequisites(required_keys={
                self.config.constants.SERVICE_TMDB: self.config.get_tmdb_api_key,
                self.config.constants.SERVICE_SABNZBD: self.config.get_sabnzbd_api_key,
            })

        # Only check NZB path in initialize
        if not self.nzb_path:
            xbmcgui.Dialog().ok(self.config.constants.ADDON_NAME, "Please set your NZB-directory in settings.")
            end_directory(self.handle)
            sys.exit()

    def _log_category_mapping(self) -> None:
        """
        Log current category mappings for debugging.

        Called automatically during logger initialization.
        """
        for category, tags in self.config.get_category_mapping().items():
            self.logger.info(f"Category '{category}' has tags: {', '.join(tags)}")

    def _get_required_keys(self) -> Dict[str, Callable[[], Optional[str]]]:
        """
        Determine which API keys are required for the current action.

        Returns:
            Dict[str, Callable]: Mapping from key label to getter function.
        """
        if self.action == "play":
            return {
                self.config.constants.SERVICE_TMDB: self.config.get_tmdb_api_key,
                self.config.constants.SERVICE_SABNZBD: self.config.get_sabnzbd_api_key
            }
        elif self.action == "test_sab_connection":
            return {self.config.constants.SERVICE_SABNZBD: self.config.get_sabnzbd_api_key}
        elif self.action == "refresh_database":
            return {self.config.constants.SERVICE_TMDB: self.config.get_tmdb_api_key} 
        return {}

    def _check_prerequisites(self, required_keys: Optional[Dict[str, Callable[[], Optional[str]]]] = None) -> None:
        """
        Verify that all essential API keys or settings are present.

        Args:
            required_keys (Optional[Dict[str, Callable]]): Optional mapping of label -> getter function.
        """
        required_keys = required_keys or {}
        if not required_keys:
            return  # nothing to check
        
        missing_keys = []

        for label, getter in required_keys.items():
            self.logger.info(f"keys: {label}")
            try:
                if not getter():
                    missing_keys.append(label)
            except Exception:
                missing_keys.append(label)

        if missing_keys:
            xbmcgui.Dialog().ok(
                f"{self.config.constants.ADDON_NAME} - Missing API Key(s)",
                f"Missing: {', '.join(missing_keys)}\n\n"
                "You can place plain-text API key files in your NZB folder:\n"
                f"- {self.config.constants.TMDB_API_KEY_FILE}\n"
                f"- {self.config.constants.SABNZBD_API_KEY_FILE}"
            )

    def route(self) -> None:
        """
        Route the plugin request based on URL parameters.

        Initializes actions and dispatches playback, database update, SABnzbd test, or default view.
        """
        required_keys = self._get_required_keys()
        self._check_prerequisites(required_keys)

        # Initialize Actions only when needed
        if self.action in ("play", "test_sab_connection", "refresh_database"):
            self.actions = Actions(self.db)

        if self.action == "refresh_database":
            self.actions.handle_clean_action(self.handle, False)
            self.actions.handle_update_database(
                self.handle,
                self.config.get_nzb_path(),
                tmdb_client=self.views.tmdb
            )
        elif self.action == "test_sab_connection":
            self.actions.test_sabnzbd_connection(self.handle)
        elif self.action == "play" and self.filename:
            self.actions.handle_play_action(
                urllib.parse.unquote_plus(self.filename),
                self.handle,
                self.nzb_path
            )
        else:
            self.views.render_main_list(self.handle, self.nzb_path)


if __name__ == "__main__":
    controller = UsenetFlixController()
    controller.initialize()
    controller.route()
