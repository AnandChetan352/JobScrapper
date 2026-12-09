from __future__ import annotations

import streamlit as st

from auth.base import AuthUser


class StreamlitOIDCProvider:
    """Auth via Streamlit's built-in st.login("oidc").

    Works with any OIDC-compliant provider (Auth0, Keycloak, Google Workspace,
    Entra ID, ...). Requires secrets: auth.OIDC_CLIENT_ID,
    auth.OIDC_CLIENT_SECRET, auth.OIDC_SERVER_URL.
    """

    name = "oidc"

    _REQUIRED_SECRETS = ("auth.OIDC_CLIENT_ID", "auth.OIDC_CLIENT_SECRET", "auth.OIDC_SERVER_URL")

    def _is_configured(self) -> bool:
        try:
            return all(st.secrets.get(k) for k in self._REQUIRED_SECRETS)
        except Exception:
            return False

    def render_login_widget(self) -> None:
        # Must run every rerun so Streamlit can process the OAuth callback.
        if not self._is_configured():
            st.caption("⚠️ Sign-in not configured — set `auth.OIDC_*` secrets to enable it.")
            return
        st.login("oidc")

    def get_current_user(self) -> AuthUser | None:
        user = getattr(st, "user", None)
        if user is None or not getattr(user, "is_logged_in", False):
            return None
        user_id = getattr(user, "user_id", None) or getattr(user, "sub", None)
        if not user_id:
            return None
        return AuthUser(
            user_id=str(user_id),
            email=str(getattr(user, "email", "") or ""),
            name=str(getattr(user, "name", "") or getattr(user, "email", "") or "User"),
            provider=self.name,
        )

    def render_user_chip(self) -> None:
        if not self._is_configured():
            st.caption("🔓 Open access — sign-in not configured")
            return
        user = self.get_current_user()
        if user is None:
            st.caption("🔒 Sign in to track applications")
            return
        label = user.name or user.email or "Signed in"
        st.caption(f"👤 **{label}**")
        st.logout("Sign out")
