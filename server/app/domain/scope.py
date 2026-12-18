"""Store authorization scope value object."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    """Application user roles with strictly defined access boundaries."""

    STORE_MANAGER = "store_manager"
    REGIONAL_ANALYST = "regional_analyst"
    HQ_PLANNER = "hq_planner"
    ADMIN = "admin"


@dataclass(frozen=True)
class Scope:
    """Server-derived store access scope passed into every store-scoped repository call.

    Invariants:
        - `allowed_store_ids` is immutable (`frozenset`).
        - An empty `allowed_store_ids` yields zero store-scoped records.
    """

    user_id: str
    role: Role
    allowed_store_ids: frozenset[str]

    def is_empty(self) -> bool:
        """Return True when the scope permits access to no stores."""
        return len(self.allowed_store_ids) == 0

    def allows_store(self, store_id: str) -> bool:
        """Return True when `store_id` is explicitly within this scope."""
        return store_id in self.allowed_store_ids

    def filter_store_ids(self, requested: Iterable[str] | None = None) -> frozenset[str]:
        """Intersect optional requested store ids with the caller's allowed store ids."""
        if requested is None:
            return self.allowed_store_ids
        return self.allowed_store_ids.intersection(requested)
