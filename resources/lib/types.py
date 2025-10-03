"""
Type definitions for NZB Kodi plugin.

This module contains TypedDicts used throughout the plugin to represent
structured data from SABnzbd, NZB files, and TMDb API responses.

- `SabResponse`: Normalized SABnzbd API response.
- `NZBItem`: Metadata about an NZB file.
- `TMDbMovieResult`: Structure of TMDb movie search results.

These types are used for static type checking and for clearer code.
"""

from typing import List
from resources.lib.compat_typing import NotRequired, Optional, TypedDict

class SabResponse(TypedDict, total=False):
    """
    Represents a normalized response from SABnzbd.

    All SABnzbd responses are converted so that 'status' is always a bool.
    """    
    status: bool            # Normalized to always be True/False
    nzo_ids: List[str]      # List of NZB IDs returned by SABnzbd
    error: Optional[str]    # Optional error message

class NZBItem(TypedDict, total=False):
    """
    Represents an NZB file item, either on disk or in the database.

    Fields are optional unless otherwise stated.
    """
    path: Optional[str]     # Full path to NZB file (may not always be present)
    filename: str           # Filename of the NZB
    title: Optional[str]    # Display title, may be extracted from metadata
    year: Optional[int]     # Release year if available
    category: Optional[str] # NZB category (if assigned)

class TMDbMovieResult(TypedDict, total=False):
    """
    TypedDict for TMDb movie search results.

    Contains only the fields used in this plugin. Some fields are marked
    as NotRequired since they may not always be returned by the API.
    """    
    id: int
    title: str
    original_title: str
    release_date: str               # YYYY-MM-DD
    overview: str                   # Movie synopsis
    poster_path: Optional[str]      # Relative path to poster image
    backdrop_path: Optional[str]    # Relative path to backdrop image

    # Additional optional fields returned by TMDb that we do not currently use
    vote_average: NotRequired[float]
    vote_count: NotRequired[int]
    popularity: NotRequired[float]
    genre_ids: NotRequired[List[int]]   # List of TMDb genre IDs
