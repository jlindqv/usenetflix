"""
Utility functions independent of Kodi GUI, for general plugin logic.
"""

from typing import Dict, Any, Optional
from resources.lib.types import SabResponse

def normalize_sab_response(data: Dict[str, Any]) -> SabResponse:
    """
    Normalize a SABnzbd response so that 'status' is always a boolean.

    Args:
        data (Dict[str, Any]): Raw SABnzbd JSON response.

    Returns:
        SabResponse: Normalized response dictionary with a boolean 'status' key.
    """
    raw_status = data.get("status")
    normalized_status: bool = False  # default if missing or invalid

    if isinstance(raw_status, str):
        normalized_status = raw_status.lower() == "true"
    elif isinstance(raw_status, bool):
        normalized_status = raw_status

    # Copy data to avoid mutating the input
    normalized_data: SabResponse = {**data, "status": normalized_status}
    return normalized_data

def to_bool(value: Optional[str]) -> bool:
    """
    Force bool-compliance on value

    Accepts "1", "true", "yes" (case-insensitive) as True; anything else as False.
    """

    return False if value is None else str(value).strip().lower() in ("1", "true", "yes")

