from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import streamlit as st


@dataclass(frozen=True)
class AuthUser:
    """Provider-agnostic identity used as the key for per-user data."""

    user_id: str
    email: str
    name: str
    provider: str


class AuthProvider(Protocol):
    """Interface every auth backend must implement.

    To add a new provider (Supabase, Auth0, Firebase, ...), implement this
    Protocol and register it in auth.factory.get_auth_provider().
    """

    name: str

    def render_login_widget(self) -> None:
        """Render the sign-in UI. Must be called on every run."""
        ...

    def get_current_user(self) -> AuthUser | None:
        """Return the authenticated user, or None for anonymous visitors."""
        ...

    def render_user_chip(self) -> None:
        """Render the header widget: user info + sign out, or a sign-in hint."""
        ...


__all__ = ["AuthUser", "AuthProvider"]
