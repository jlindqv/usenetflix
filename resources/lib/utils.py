"""
Utility functions for Kodi plugin operations.

Provides helpers for notifications, logging, directory handling, and
adding items (files/folders) to Kodi plugin lists.
"""

import xbmcgui
import xbmcplugin
from typing import Any, Dict, Optional


def notify(title: str, message: str, duration: int = 4000, icon: int = xbmcgui.NOTIFICATION_INFO) -> None:
    """
    Show a standard Kodi notification.

    Args:
        title (str): Notification title.
        message (str): Notification message.
        duration (int, optional): Display duration in milliseconds. Defaults to 4000.
        icon (int, optional): Icon type (INFO, WARNING, ERROR). Defaults to INFO.
    """
    xbmcgui.Dialog().notification(title, message, icon, duration)


def log_and_notify(logger: Any, title: str, message: str, duration: int = 4000, icon: int = xbmcgui.NOTIFICATION_ERROR) -> None:
    """
    Log an error message and display a Kodi notification.

    Args:
        logger (Any): Logger instance with an `error` method.
        title (str): Notification title.
        message (str): Message to log and display.
        duration (int, optional): Display duration in milliseconds. Defaults to 4000.
        icon (int, optional): Notification icon type. Defaults to ERROR.
    """
    logger.error(message)
    notify(title, message, duration, icon)


def end_directory(handle: int) -> None:
    """
    End the current Kodi plugin directory listing.

    Args:
        handle (int): Kodi plugin handle.
    """    
    xbmcplugin.endOfDirectory(handle)


# --------- Core function ----------
def add_directory_item(
    handle: int,
    url: str,
    listitem: "xbmcgui.ListItem",
    art: Optional[Dict] = None,
    is_folder: bool = False
) -> None:
    """
    Add a file or folder item to a Kodi plugin directory.

    Args:
        handle (int): Kodi plugin handle.
        url (str): URL associated with the item.
        listitem (xbmcgui.ListItem): Kodi ListItem object.
        art (Optional[Dict], optional): Artwork dictionary. Defaults to None.
        is_folder (bool, optional): Whether item is a folder. Defaults to False.
    """
    if art:
        listitem.setArt(art)
    
    xbmcplugin.addDirectoryItem(handle=handle, url=url, listitem=listitem, isFolder=is_folder)


# --------- Wrappers functions ----------
def add_file_item(handle: int, url: str, listitem: "xbmcgui.ListItem", art: Optional[Dict] = None) -> None:
    """
    Add a file item to a Kodi plugin directory.

    Args:
        handle (int): Kodi plugin handle.
        url (str): URL associated with the file.
        listitem (xbmcgui.ListItem): Kodi ListItem object.
        art (Optional[Dict], optional): Artwork dictionary. Defaults to None.
    """
    add_directory_item(handle, url, listitem, art, is_folder=False)


def add_folder_item(handle: int, url: str, listitem: "xbmcgui.ListItem", art: Optional[Dict] = None) -> None:
    """
    Add a folder item to a Kodi plugin directory.

    Args:
        handle (int): Kodi plugin handle.
        url (str): URL associated with the folder.
        listitem (xbmcgui.ListItem): Kodi ListItem object.
        art (Optional[Dict], optional): Artwork dictionary. Defaults to None.
    """
    add_directory_item(handle, url, listitem, art, is_folder=True)
