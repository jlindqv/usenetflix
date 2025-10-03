"""
Constants for the UsenetFlix Kodi plugin.

This module defines all static values used throughout the plugin, including:

- Kodi setting keys for configuration
- Filenames for storing API keys locally
- Plugin metadata such as addon ID and default URLs
- Common release filename suffixes to strip from NZB titles
- Default plugin settings keys
"""

# ---------- Kodi setting keys ----------
# Keys used in Kodi's settings system for this plugin
NZB_PATH = "nzb_path"                       # Path to NZB files
TMDB_API_KEY = "tmdb_api_key"               # User-provided TMDb API key
SABNZBD_HOST = "sabnzbd_host"               # Hostname or IP of SABnzbd server
SABNZBD_API_KEY = "sabnzbd_api_key"         # SABnzbd API key
SHOW_API_KEY_HELP = "show_api_key_help"     # Toggle display of help for API keys

# ---------- Fallback API key filenames ----------
# Filenames used when storing/retrieving API keys locally
TMDB_API_KEY_FILE = "tmdb_api_key.txt"
SABNZBD_API_KEY_FILE = "sabnzbd_api_key.txt"

# ---------- Plugin metadata ----------
# Static plugin information and default TMDb URLs
ADDON_ID = "plugin.video.usenetflix"
ADDON_NAME = "UsenetFlix"
TMDB_POSTER = "https://image.tmdb.org/t/p/w500" # Base URL for poster images
TMDB_BASE_URL = "https://api.themoviedb.org/3"  # TMDb API base
TMDB_FANART = "https://image.tmdb.org/t/p/w780" # Base URL for fanart images
TMDB_SEARCH_MOVIE = "/search/movie"             # TMDb search endpoint
DB_FILENAME = "usenetflix.db"                   # Local SQLite DB filename

# ---------- Filename suffixes to strip ----------
# Common release tags to remove from NZB titles for cleaner display
RELEASE_SUFFIXES = [
    'DVDRip', 'BluRay', '720p', '1080p', '2160p', 'WEB', 'x264', 'XviD',
    'HDRip', 'BRRip', 'WEBRip', 'H264', 'HEVC', 'AC3', 'DTS', 'YIFY', 'RARBG'
]

# ---------- Default plugin settings ----------
# Keys for optional features or plugin behavior toggles
CATEGORY_MAPPING_FILE = "category_mapping.txt"  # Local file for category mapping
CATEGORY_MAPPING = "category_mapping"           # Setting key for category mapping
SHOW_ADMIN_TOOLS = "show_admin_tools"           # Toggle visibility of admin tools
AUTO_CLEAN_DB = "auto_clean_db"                 # Toggle automatic database cleanup

# ---------- External service labels ----------
SERVICE_TMDB = "TMDb"
SERVICE_SABNZBD = "SABnzbd"