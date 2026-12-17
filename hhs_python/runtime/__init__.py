"""HHS Python runtime package initialization."""
from __future__ import annotations

from .hhs_pass205_native_freshness_guard import (
    PASS205_NATIVE_FRESHNESS_REPORT,
    ensure_pass205_native_freshness,
)

# Native build preparation is external to the exact frozen bridge; it is
# linker-only and does not create a second VM81/Hash72 authority.
from .hhs_pass205_native_linked_build_v1 import build_pass205_native_linked_library

PASS205_NATIVE_LINKED_LIBRARY = build_pass205_native_linked_library()

__all__ = [
    "PASS205_NATIVE_FRESHNESS_REPORT",
    "ensure_pass205_native_freshness",
    "build_pass205_native_linked_library",
    "PASS205_NATIVE_LINKED_LIBRARY",
]
