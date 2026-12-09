from __future__ import annotations

import os

import streamlit as st

from auth.base import AuthProvider
from auth.streamlit_oidc import StreamlitOIDCProvider


def _secret(key: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(key, default))
    except Exception:
        return os.environ.get(key, default)


def get_auth_provider() -> AuthProvider:
    """Single swap point for auth backends.

    Set AUTH_PROVIDER in .streamlit/secrets.toml (or env) to select a
    provider. Currently only "oidc" is implemented; future providers
    (supabase, firebase, auth0-direct, ...) register here.
    """
    provider_name = _secret("AUTH_PROVIDER", "oidc").strip().lower() or "oidc"

    if provider_name == "oidc":
        return StreamlitOIDCProvider()
    if provider_name in ("none", "off", "disabled"):
        return _NullProvider()

    raise ValueError(f"Unknown AUTH_PROVIDER '{provider_name}'. Supported: oidc, none.")


class _NullProvider:
    """No-op provider — app runs fully anonymous (useful for local dev)."""

    name = "none"

    def render_login_widget(self) -> None:
        return None

    def get_current_user(self):
        return None

    def render_user_chip(self) -> None:
        st.caption("🔓 Open access — sign-in disabled")
