"""Optional login gate for local or deployed instances."""

from __future__ import annotations


def ensure_authenticated() -> None:
    """Stop the page if AUTH_ENABLED and the user is not logged in."""
    try:
        from app.config_manager import get
    except ImportError:
        from config_manager import get

    enabled = get("AUTH_ENABLED", "false").lower() in ("true", "1", "yes")
    if not enabled:
        return

    try:
        from app.auth import check_authentication, login_widget, show_auth_header
    except ImportError:
        from auth import check_authentication, login_widget, show_auth_header

    import streamlit as st

    if not check_authentication():
        st.title("AppOracle Pro")
        st.markdown("Sign in to continue. Demo user: **demo** / **password123** (change in `config/credentials.yaml`).")
        login_widget()
        st.stop()

    show_auth_header()
