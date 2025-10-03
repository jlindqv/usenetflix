"""
Base plugin class providing common configuration and logging functionality
for all plugin components.
"""

from .config import Config
from .logger import Logger

class BasePluginClass:
    """
    Base class for UsenetFlix plugin components.

    Responsibilities:
    - Provides access to a shared Config instance.
    - Provides access to a shared Logger instance.
    - Ensures consistent initialization for all plugin components.
    """

    def __init__(self) -> None:
        """
        Initialize the base plugin class.

        This sets up:
        - `self.config`: an instance of Config for accessing plugin settings.
        - `self.logger`: an instance of Logger for logging messages.
        """
        self.config = Config()
        self.logger = Logger()
