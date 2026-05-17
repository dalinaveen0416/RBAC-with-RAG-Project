"""
Session + JWT helpers for Streamlit.
Fixed: role hierarchy and badge colours now cover ALL 7 roles.
"""
import streamlit as st
from typing import Optional


# Full 7-level hierarchy
ROLE_HIERARCHY = {
    "admin":     7,
    "hr":        6,
    "finance":   5,
    "manager":   4,
    "team_lead": 3,
    "employee":  2,
    "intern":    1,
}


def is_logged_in() -> bool:
    return bool(st.session_state.get("token"))


def get_token() -> Optional[str]:
    return st.session_state.get("token")


def get_role() -> Optional[str]:
    return st.session_state.get("role")


def get_username() -> Optional[str]:
    return st.session_state.get("username")


def has_role(*required_roles: str) -> bool:
    """Return True if current user's role is in the required_roles list."""
    return get_role() in required_roles


def has_min_role(min_role: str) -> bool:
    """Return True if current user's role is >= min_role in hierarchy."""
    user_level     = ROLE_HIERARCHY.get(get_role(), 0)
    required_level = ROLE_HIERARCHY.get(min_role, 99)
    return user_level >= required_level


def login_user(token: str, role: str, username: str):
    st.session_state["token"]    = token
    st.session_state["role"]     = role
    st.session_state["username"] = username


def logout():
    for key in ["token", "role", "username"]:
        st.session_state.pop(key, None)


def require_auth():
    """Call at top of any protected page — stops rendering if not authed."""
    if not is_logged_in():
        st.error("🔒 Please log in to access this page.")
        st.stop()


def require_roles(*roles: str):
    """Call at top of role-restricted pages."""
    require_auth()
    if not has_role(*roles):
        st.error(f"⛔ Access denied. This page requires: {', '.join(roles)}")
        st.stop()


def role_badge_color(role: str) -> str:
    """Badge colour for every role in the system."""
    return {
        "admin":     "#e74c3c",
        "hr":        "#9b59b6",
        "finance":   "#2980b9",
        "manager":   "#16a085",
        "team_lead": "#d35400",
        "employee":  "#27ae60",
        "intern":    "#7f8c8d",
    }.get(role, "#7f8c8d")