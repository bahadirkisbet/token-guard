"""Local example-based routing. A match is advisory, never an authorization."""

from .policy import Decision, TokenGuard

__all__ = ["Decision", "TokenGuard"]
