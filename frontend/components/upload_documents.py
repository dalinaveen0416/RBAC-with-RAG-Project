"""
Document upload + access management — admin, hr, finance only.
"""
import streamlit as st
from utils import api_client, auth, helpers


ALLOWED_ROLES = ("admin", "hr", "finance")


def show():
    auth.require_roles(*ALLOWED_ROLES)

    st.markdown(
        """
        <h2 style="color:#1a1a2e;margin-bottom:4px">📁 Document Manager</h2>
        <p style="color:#666;font-size:14px;margin-bottom:24px">
            Upload company documents and control which roles can access them.
        </p>
        """,
        unsafe_allow_html=True,
    )

    tab_upload, tab_docs, tab_access = st.tabs(
        ["⬆️ Upload Document", "📄 My Documents", "🔑 Grant Access"]
    )

    with tab_upload:
        _upload_section()

    with tab_docs:
        _documents_section()

    with tab_access:
        _access_section()


# ─── Upload ───────────────────────────────────────────────────────────────────

def _upload_section():
    st.subheader("Upload a Document")

    with st.form("upload_form"):
        uploaded = st.file_uploader(
            "Choose file",
            type=["pdf", "docx", "txt"],
            help="Max 20 MB — PDF, DOCX, or TXT",
        )
        description = st.text_area(
            "Description (optional)",
            placeholder="e.g. Q4 2024 Financial Report",
            height=80,
        )
        submitted = st.form_submit_button("Upload & Process ➤", type="primary",
                                          use_container_width=True)

    if submitted:
        if not uploaded:
            st.error("Please select a file.")
            return
        with st.spinner(f"Uploading and embedding **{uploaded.name}**…"):
            try:
                doc = api_client.upload_document(auth.get_token(), uploaded, description)
                helpers.info_banner(
                    f"Uploaded **{doc['original_name']}** — "
                    f"{doc['chunk_count']} chunks created ✅",
                    "success",
                )
                st.balloons()
            except ValueError as e:
                helpers.info_banner(str(e), "error")

    # Info cards
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        helpers.card("Supported Formats", "PDF · DOCX · TXT", icon="📎")
    with col2:
        helpers.card("Max File Size", "20 MB", icon="⚖️")
    with col3:
        helpers.card("Processing", "Auto-Chunked + Embedded", icon="⚡")


# ─── Document List ────────────────────────────────────────────────────────────

def _documents_section():
    st.subheader("Accessible Documents")

    if st.button("🔄 Refresh", use_container_width=False):
        st.cache_data.clear()

    try:
        docs = api_client.list_documents(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not docs:
        helpers.info_banner("No documents found. Upload one above.", "info")
        return

    for doc in docs:
        with st.container():
            col_info, col_status, col_del = st.columns([4, 2, 1])

            with col_info:
                icon = {"pdf": "📕", "docx": "📘", "txt": "📄"}.get(doc["file_type"], "📎")
                st.markdown(f"**{icon} {doc['original_name']}**")
                st.caption(
                    f"Size: {helpers.fmt_bytes(doc['file_size'])}  "
                    f"· Uploaded: {helpers.fmt_dt(doc['created_at'])}  "
                    f"· {doc['chunk_count']} chunks"
                )
                if doc.get("description"):
                    st.caption(f"📝 {doc['description']}")

            with col_status:
                if doc["is_processed"]:
                    st.success("✅ Embedded")
                else:
                    st.warning("⏳ Processing…")

            with col_del:
                if auth.has_role("admin"):
                    if st.button("🗑️", key=f"del_{doc['id']}", help="Delete document"):
                        _confirm_delete(doc["id"], doc["original_name"])

            st.markdown(
                "<hr style='margin:6px 0;border-color:#f0f0f0'>",
                unsafe_allow_html=True,
            )


def _confirm_delete(doc_id: str, name: str):
    if st.session_state.get(f"confirm_{doc_id}"):
        try:
            api_client.delete_document(auth.get_token(), doc_id)
            helpers.info_banner(f"Deleted **{name}**", "success")
            st.rerun()
        except ValueError as e:
            helpers.info_banner(str(e), "error")
    else:
        st.session_state[f"confirm_{doc_id}"] = True
        st.warning(f"Click 🗑️ again to confirm deleting **{name}**")


# ─── Access Grant ─────────────────────────────────────────────────────────────

def _access_section():
    if not auth.has_role("admin"):
        helpers.info_banner("Only admins can manage access permissions.", "warning")
        return

    st.subheader("Grant Role Access to Document")

    try:
        docs = api_client.list_documents(auth.get_token())
    except ValueError as e:
        st.error(str(e))
        return

    if not docs:
        helpers.info_banner("Upload documents first.", "info")
        return

    doc_map = {d["original_name"]: d["id"] for d in docs}
    ALL_ROLES = ["admin", "hr", "finance", "manager", "team_lead", "employee", "intern"]

    with st.form("access_form"):
        selected_doc = st.selectbox("Document", list(doc_map.keys()))

        # ← Multi-select instead of single dropdown
        selected_roles = st.multiselect(
            "Grant access to roles",
            ALL_ROLES,
            default=["employee"],
            help="Select one or more roles that should have access",
        )

        col1, col2 = st.columns(2)
        with col1:
            can_read   = st.checkbox("Can Read",   value=True)
        with col2:
            can_delete = st.checkbox("Can Delete", value=False)

        submitted = st.form_submit_button(
            "Grant Access ➤", type="primary", use_container_width=True
        )

    if submitted:
        if not selected_roles:
            st.error("Select at least one role.")
            return
        try:
            api_client.grant_multi_role_access(
                token=auth.get_token(),
                document_id=doc_map[selected_doc],
                roles=selected_roles,
                can_read=can_read,
                can_delete=can_delete,
            )
            helpers.info_banner(
                f"Access granted to **{len(selected_roles)} role(s)** "
                f"for **{selected_doc}**: `{', '.join(selected_roles)}`",
                "success",
            )
        except ValueError as e:
            helpers.info_banner(str(e), "error")