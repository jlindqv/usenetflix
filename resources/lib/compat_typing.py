"""
compat_typing.py

Compatibility shims for typing features across different Python versions.

- Provides NotRequired for TypedDict (Python < 3.11).
"""

from typing import Optional, TypedDict

try:
    # Python 3.11+
    from typing import NotRequired
except ImportError:
    # No NotRequired in stdlib typing
    try:
        from typing_extensions import NotRequired  # type: ignore
    except ImportError:
        # Fallback shim: treat NotRequired as an identity wrapper
        class _NotRequired:  # type: ignore
            def __class_getitem__(cls, item):
                # Behaves like "Optional[item]" to avoid type checker errors
                return Optional[item]

        NotRequired = _NotRequired
