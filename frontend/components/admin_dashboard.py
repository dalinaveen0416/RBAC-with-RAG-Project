"""
Admin dashboard — users, stats, logs, and access management.
"""
import streamlit as st
import pandas as pd
from utils import api_client, auth, helpers


def show():
    auth.require_roles("admin")

    st.markdown(
        """
        <h2 style="color:#1a1a2e;margin-bottom:4px">🛡️ Admin Dashboard</h2>
        <p style="color:#666;font-size:14px;margin-bottom:24px">
            System overview, user management, and audit logs.
        </p>
        """,
        unsafe_allow_html=True,
    )

    tab_stats, tab_users, tab_docs, tab_logs = st.tabs(
        ["📊 Stats", "👥 Users", "📁 Documents", "📋 Audit Logs"]
    )

    with tab_stats:
        _stats_section()

    with tab_users:
        _users_section()

    with tab_docs:
        _docs_section()

    with tab_logs:
        _logs_section()


# ─── Stats ────────────────────────────────────────────────────────────────────

def _stats_section():
    st.subheader("System Overview")
    try:
        stats = api_client.get_stats(auth.get_token())
        docs  = api_client.list_documents(auth.get_token())
        users = api_client.list_users(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        helpers.card("Total Users",     stats.get("total_users", 0),     icon="👥")
    with col2:
        helpers.card("Total Documents", stats.get("total_documents", 0), icon="📁")
    with col3:
        helpers.card("Total Queries",   stats.get("total_queries", 0),   icon="💬")
    with col4:
        processed = sum(1 for d in docs if d.get("is_processed"))
        helpers.card("Embedded Docs",   processed, icon="⚡")

    st.markdown("---")

    # Role distribution bar chart
    if users:
        role_counts = {}
        for u in users:
            role_counts[u["role"]] = role_counts.get(u["role"], 0) + 1
        df = pd.DataFrame(
            {"Role": list(role_counts.keys()), "Count": list(role_counts.values())}
        )
        st.subheader("Users by Role")
        st.bar_chart(df.set_index("Role"))


# ─── User Management ──────────────────────────────────────────────────────────

def _users_section():
    st.subheader("User Management")

    try:
        users = api_client.list_users(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not users:
        helpers.info_banner("No users found.", "info")
        return

    # Search
    search = st.text_input("🔍 Search users", placeholder="username or email…")
    if search:
        users = [u for u in users
                 if search.lower() in u["username"].lower()
                 or search.lower() in u["email"].lower()]

    for user in users:
        with st.expander(
            f"{'🟢' if user['is_active'] else '🔴'} {user['username']} — {user['email']}",
            expanded=False,
        ):
            col_info, col_actions = st.columns([3, 2])

            with col_info:
                st.markdown(f"**ID:** `{user['id']}`")
                st.markdown(f"**Email:** {user['email']}")
                helpers.role_chip(user["role"])
                st.caption(f"Joined: {helpers.fmt_dt(user['created_at'])}")

            with col_actions:
                # Toggle active
                btn_label = "🔴 Deactivate" if user["is_active"] else "🟢 Activate"
                if st.button(btn_label, key=f"toggle_{user['id']}", use_container_width=True):
                    try:
                        api_client.update_user(
                            auth.get_token(), user["id"],
                            {"is_active": not user["is_active"]}
                        )
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

                # Change role
                new_role = st.selectbox(
                    "Change role",
                    ["employee", "hr", "finance", "admin"],
                    index=["employee", "hr", "finance", "admin"].index(user["role"]),
                    key=f"role_{user['id']}",
                )
                if new_role != user["role"]:
                    if st.button("💾 Save role", key=f"save_{user['id']}",
                                 use_container_width=True):
                        try:
                            api_client.update_user(
                                auth.get_token(), user["id"], {"role": new_role}
                            )
                            helpers.info_banner(
                                f"Role updated: {user['username']} → {new_role}", "success"
                            )
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))


# ─── Document Overview ────────────────────────────────────────────────────────

def _docs_section():
    st.subheader("All Documents")
    try:
        docs = api_client.list_documents(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not docs:
        helpers.info_banner("No documents uploaded yet.", "info")
        return

    df = pd.DataFrame([{
        "Name":      d["original_name"],
        "Type":      d["file_type"].upper(),
        "Size":      helpers.fmt_bytes(d["file_size"]),
        "Chunks":    d["chunk_count"],
        "Embedded":  "✅" if d["is_processed"] else "⏳",
        "Uploaded":  helpers.fmt_dt(d["created_at"]),
    } for d in docs])

    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption(f"Total: {len(docs)} documents  ·  "
               f"{sum(d['chunk_count'] for d in docs)} chunks")


# ─── Audit Logs ───────────────────────────────────────────────────────────────

def _logs_section():
    st.subheader("Query Audit Log")
    try:
        logs = api_client.query_history(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not logs:
        helpers.info_banner("No queries logged yet.", "info")
        return

    # Filter
    status_filter = st.selectbox("Filter by status", ["all", "success", "denied", "error"])
    if status_filter != "all":
        logs = [l for l in logs if l["status"] == status_filter]

    for log in logs:
        with st.expander(
            f"{log['query'][:70]}{'…' if len(log['query']) > 70 else ''}",
            expanded=False,
        ):
            col1, col2 = st.columns([1, 3])
            with col1:
                helpers.status_chip(log["status"])
                st.caption(helpers.fmt_dt(log["created_at"]))
            with col2:
                if log.get("response"):
                    st.markdown(f"**Answer:** {log['response'][:400]}")