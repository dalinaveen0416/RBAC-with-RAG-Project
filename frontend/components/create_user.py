"""
Create User page — Admin can create any role, HR can create limited roles.
"""
import streamlit as st
from utils import api_client, auth, helpers

# Roles each actor can create
ADMIN_ROLES  = ["admin", "hr", "finance", "manager", "team_lead", "employee", "intern"]
HR_ROLES     = ["manager", "team_lead", "employee", "intern"]


def show():
    auth.require_roles("admin", "hr")

    st.markdown(
        """
        <h2 style="color:#1a1a2e;margin-bottom:4px">👤 Create User</h2>
        <p style="color:#666;font-size:14px;margin-bottom:24px">
            Onboard new team members. Accounts cannot be self-registered.
        </p>
        """,
        unsafe_allow_html=True,
    )

    role = auth.get_role()
    available_roles = ADMIN_ROLES if role == "admin" else HR_ROLES

    tab_create, tab_users = st.tabs(["➕ New User", "👥 All Users"])

    # ── Create Form ───────────────────────────────────────────────────────────
    with tab_create:
        with st.form("create_user_form"):
            st.subheader("New Account Details")

            col1, col2 = st.columns(2)
            with col1:
                full_name  = st.text_input("Full Name", placeholder="John Smith")
                username   = st.text_input("Username", placeholder="john.smith")
                department = st.text_input("Department", placeholder="Engineering")
            with col2:
                email      = st.text_input("Email", placeholder="john@company.com")
                password   = st.text_input("Temporary Password", type="password",
                                           placeholder="Min 8 characters")
                user_role  = st.selectbox("Role", available_roles)

            st.caption("⚠️ Share the temporary password securely with the new user.")
            submitted = st.form_submit_button(
                "Create Account ➤", type="primary", use_container_width=True
            )

        if submitted:
            errors = []
            if not full_name:  errors.append("Full name required")
            if not username:   errors.append("Username required")
            if not email:      errors.append("Email required")
            if not password:   errors.append("Password required")
            if len(password) < 8: errors.append("Password must be ≥ 8 characters")

            if errors:
                for e in errors:
                    st.error(e)
            else:
                with st.spinner(f"Creating account for {full_name}…"):
                    try:
                        user = api_client.create_user(
                            token=auth.get_token(),
                            email=email,
                            username=username,
                            password=password,
                            role=user_role,
                            full_name=full_name,
                            department=department,
                        )
                        helpers.info_banner(
                            f"Account created for **{user['full_name']}** "
                            f"(`{user['username']}`) as `{user['role']}`",
                            "success",
                        )
                        st.balloons()
                    except ValueError as e:
                        helpers.info_banner(str(e), "error")

    # ── User List ─────────────────────────────────────────────────────────────
    with tab_users:
        st.subheader("All Users")
        _render_user_list()


def _render_user_list():
    try:
        users = api_client.list_users(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not users:
        helpers.info_banner("No users yet.", "info")
        return

    search = st.text_input("🔍 Search", placeholder="name or username…")
    if search:
        users = [u for u in users
                 if search.lower() in u.get("username","").lower()
                 or search.lower() in (u.get("full_name") or "").lower()]

    # Role filter
    role_filter = st.multiselect("Filter by role", ADMIN_ROLES)
    if role_filter:
        users = [u for u in users if u["role"] in role_filter]

    st.caption(f"Showing {len(users)} user(s)")
    st.markdown("---")

    for user in users:
        status_icon = "🟢" if user["is_active"] else "🔴"
        with st.expander(
            f"{status_icon} {user.get('full_name') or user['username']}  "
            f"— @{user['username']}",
            expanded=False,
        ):
            col_info, col_action = st.columns([3, 2])
            with col_info:
                st.markdown(f"**Email:** {user['email']}")
                st.markdown(f"**Department:** {user.get('department') or '—'}")
                helpers.role_chip(user["role"])
                st.caption(f"Joined: {helpers.fmt_dt(user['created_at'])}")
                st.caption(f"Status: {'Active ✅' if user['is_active'] else 'Deactivated 🚫'}")

            with col_action:
                if auth.has_role("admin"):
                    btn = "🔴 Deactivate" if user["is_active"] else "🟢 Activate"
                    if st.button(btn, key=f"toggle_{user['id']}",
                                 use_container_width=True):
                        try:
                            api_client.toggle_user_active(
                                auth.get_token(), user["id"]
                            )
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))