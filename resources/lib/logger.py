"""
Simple singleton logger for Kodi plugin.

Provides standardized logging for info, error, and debug messages,
including optional extra context dumps from external APIs.
"""

import xbmc
from .constants import ADDON_NAME

class Logger:
    """
    Singleton logger for the Kodi plugin.

    Usage:
        log = Logger()
        log.info("Plugin started")
        log.error(Exception("Something went wrong"))
        log.debug("Debug info")

    Args:
        addon_name (str): Name to prefix log messages with (default: ADDON_NAME)
    """
    _instance = None

    def __new__(cls, addon_name=ADDON_NAME) -> "Logger":
        if cls._instance is None:
            cls._instance = super(Logger, cls).__new__(cls)
            cls._instance.addon_name = addon_name
        return cls._instance

    def init(self, extra_info_fn=None) -> None:
        """
        Initialize logging.

        Optionally executes an extra function to log additional info
        (e.g., category mapping).

        Args:
            extra_info_fn (callable, optional): Function that outputs extra log info
        """
        self.info("Plugin started.")
        if extra_info_fn:
            extra_info_fn()

    def info(self, message: str) -> None:
        """Log an informational message."""
        xbmc.log(f"[{self.addon_name}] {message}", xbmc.LOGINFO)

    def error(self, message_or_exception) -> None:
        """
        Log an error message or exception.

        Args:
            message_or_exception (str | Exception): Error description or Exception instance
        """
        if isinstance(message_or_exception, Exception):
            xbmc.log(f"[{self.addon_name}] ERROR: {repr(message_or_exception)}", xbmc.LOGERROR)
        else:
            xbmc.log(f"[{self.addon_name}] ERROR: {message_or_exception}", xbmc.LOGERROR)

    def debug(self, message: str) -> None:
        """Log a debug message."""
        xbmc.log(f"[{self.addon_name} DEBUG] {message}", xbmc.LOGDEBUG)

    def response_dump(self, context: str, response_text: str) -> None:
        """
        Dump raw API response for debugging purposes.

        Args:
            context (str): Name of the API or context
            response_text (str): Raw response text to log
        """
        xbmc.log(f"[{self.addon_name}] Reply from {context}:\n{response_text}", xbmc.LOGDEBUG)
