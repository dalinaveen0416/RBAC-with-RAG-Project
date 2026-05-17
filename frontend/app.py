"""
RBAC + RAG Chatbot — app.py (clean rewrite)
Sidebar: Brand → User card → Nav → CHATS + New button → History list → Logout (pinned bottom)
Run: streamlit run frontend/app.py
"""
import streamlit as st

st.set_page_config(
    page_title="RBAC + RAG Chatbot",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* ── Global resets ───────────────────────────────────────────────────── */
#MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"],
button[kind="header"] { display: none !important; }

/* ── Sidebar shell ───────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #1a1a2e !important;
    min-width: 248px !important;
    max-width: 248px !important;
}
[data-testid="stSidebar"] > div:first-child {
    height: 100vh !important;
    display: flex !important;
    flex-direction: column !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    padding: 0 !important;
    scrollbar-width: thin !important;
    scrollbar-color: rgba(255,255,255,.15) transparent !important;
}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar { width: 3px; }
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,.15); border-radius: 3px;
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: visible !important;
    padding: 0 !important;
    gap: 0 !important;
}

/* All sidebar text */
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div { color: #e8e8f0 !important; }

/* Remove default streamlit gaps inside sidebar */
[data-testid="stSidebar"] .stButton { margin: 0 !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0 !important; }

/* ── ALL sidebar buttons base ────────────────────────────────────────── */
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: 1px solid rgba(255,255,255,.12) !important;
    color: #e8e8f0 !important;
    border-radius: 8px !important;
    font-size: 13px !important;
    padding: 8px 12px !important;
    width: 100% !important;
    text-align: left !important;
    transition: background .15s, border-color .15s !important;
    margin: 2px 0 !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,.08) !important;
    border-color: rgba(255,255,255,.28) !important;
}

/* Active nav page */
[data-testid="stSidebar"] .active-nav .stButton > button {
    background: rgba(255,255,255,.15) !important;
    border-color: rgba(255,255,255,.45) !important;
    font-weight: 700 !important;
}

/* History scroll — sidebar itself scrolls naturally */

/* History title buttons */
[data-testid="stSidebar"] .hist-title .stButton > button {
    font-size: 12px !important;
    padding: 6px 10px !important;
    border-color: transparent !important;
    border-radius: 7px !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    color: #c8c8dc !important;
}
[data-testid="stSidebar"] .hist-title .stButton > button:hover {
    background: rgba(255,255,255,.07) !important;
    border-color: rgba(255,255,255,.12) !important;
    color: #e8e8f0 !important;
}
[data-testid="stSidebar"] .hist-title.active-hist .stButton > button {
    background: rgba(255,255,255,.12) !important;
    border-color: rgba(255,255,255,.25) !important;
    color: #e8e8f0 !important;
    font-weight: 500 !important;
}

/* Delete ✕ button */
[data-testid="stSidebar"] .hist-del .stButton > button {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: rgba(255,100,100,.6) !important;
    font-size: 11px !important;
    padding: 4px 5px !important;
    border-radius: 6px !important;
    min-width: 24px !important;
    max-width: 24px !important;
    text-align: center !important;
}
[data-testid="stSidebar"] .hist-del .stButton > button:hover {
    background: rgba(255,60,60,.2) !important;
    border-color: rgba(255,80,80,.4) !important;
    color: #ff8080 !important;
}

/* Column layout fixes for history rows */
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
    gap: 3px !important;
    align-items: center !important;
    flex-wrap: nowrap !important;
    padding: 0 8px !important;
}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child {
    flex: 1 1 auto !important;
    min-width: 0 !important;
    overflow: hidden !important;
}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:last-child {
    flex: 0 0 24px !important;
    min-width: 24px !important;
    max-width: 24px !important;
    padding: 0 !important;
}

/* New Chat inline button */
[data-testid="stSidebar"] .new-chat-btn .stButton > button {
    font-size: 11px !important;
    padding: 3px 10px !important;
    border-radius: 6px !important;
    border-color: rgba(255,255,255,.22) !important;
    text-align: center !important;
    margin: 0 !important;
}

/* Clear all */
[data-testid="stSidebar"] .clear-all .stButton > button {
    font-size: 11px !important;
    padding: 4px 8px !important;
    border-color: rgba(255,80,80,.22) !important;
    color: rgba(255,130,130,.8) !important;
    margin: 4px 8px 0 !important;
    width: calc(100% - 16px) !important;
}
[data-testid="stSidebar"] .clear-all .stButton > button:hover {
    background: rgba(255,60,60,.14) !important;
    border-color: rgba(255,80,80,.5) !important;
}

/* ── Logout — pinned at very bottom ──────────────────────────────────── */
[data-testid="stSidebar"] .logout-wrap .stButton > button {
    border-color: rgba(255,80,80,.3) !important;
    color: rgba(255,155,155,.88) !important;
    margin: 0 !important;
}
[data-testid="stSidebar"] .logout-wrap .stButton > button:hover {
    background: rgba(255,60,60,.16) !important;
    border-color: rgba(255,80,80,.65) !important;
    color: #ff9898 !important;
}

/* ── Main content ────────────────────────────────────────────────────── */
.main .block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 0.5rem !important;
    max-width: 860px !important;
}
[data-testid="stForm"] {
    background: #fafbfc;
    border-radius: 12px;
    padding: 20px;
    border: 1px solid #eee;
}
</style>
""", unsafe_allow_html=True)

# ── Imports ───────────────────────────────────────────────────────────────────
from utils.auth import (
    is_logged_in, get_role, get_username,
    role_badge_color, logout,
)
from utils.chat_store import (
    get_user_sessions, create_session,
    delete_session, delete_all_sessions,
)
from components import (
    login, chatbot, upload_documents,
    admin_dashboard, create_user,
)

# ── Page registry ─────────────────────────────────────────────────────────────
PAGES = {
    "💬 Chatbot":          {"fn": chatbot.show,          "roles": None},
    "📁 Upload Documents": {"fn": upload_documents.show, "roles": ["admin", "hr", "finance"]},
    "👤 Create User":      {"fn": create_user.show,      "roles": ["admin", "hr"]},
    "🛡️ Admin Dashboard":  {"fn": admin_dashboard.show,  "roles": ["admin"]},
}


# ── Session helpers ───────────────────────────────────────────────────────────

def _ensure_sessions():
    username = get_username()
    if not username:
        return
    if st.session_state.get("_sessions_loaded_for") != username:
        sessions = get_user_sessions(username)
        st.session_state["chat_sessions"]        = sessions
        st.session_state["_sessions_loaded_for"] = username
        if sessions:
            cur = st.session_state.get("active_session_id")
            if cur not in [s["id"] for s in sessions]:
                st.session_state["active_session_id"] = sessions[0]["id"]
        else:
            sess = create_session(username)
            st.session_state["chat_sessions"]     = [sess]
            st.session_state["active_session_id"] = sess["id"]

    if not st.session_state.get("chat_sessions"):
        sess = create_session(username)
        st.session_state["chat_sessions"]     = [sess]
        st.session_state["active_session_id"] = sess["id"]

    active_id = st.session_state.get("active_session_id")
    ids = [s["id"] for s in st.session_state.get("chat_sessions", [])]
    if active_id not in ids and ids:
        st.session_state["active_session_id"] = ids[0]


def _new_session():
    username = get_username()
    sess     = create_session(username)
    sessions = get_user_sessions(username)
    st.session_state["chat_sessions"]     = sessions
    st.session_state["active_session_id"] = sess["id"]


def _delete_session(sid: str):
    username = get_username()
    delete_session(username, sid)
    sessions = get_user_sessions(username)
    st.session_state["chat_sessions"] = sessions
    if st.session_state.get("active_session_id") == sid:
        if sessions:
            st.session_state["active_session_id"] = sessions[0]["id"]
        else:
            _new_session()


def _clear_all_sessions():
    delete_all_sessions(get_username())
    _new_session()


# ── Sidebar ───────────────────────────────────────────────────────────────────

def render_sidebar() -> str:
    _ensure_sessions()

    with st.sidebar:

        # 1. Brand
        st.markdown("""
        <div style="padding:18px 0 12px;text-align:center;
                    border-bottom:1px solid rgba(255,255,255,.08);flex-shrink:0">
            <div style="font-size:32px">🔐</div>
            <div style="font-size:14px;font-weight:700;color:#e8e8f0;
                        letter-spacing:.4px;margin-top:5px">RBAC + RAG</div>
            <div style="font-size:10px;color:rgba(255,255,255,.3);margin-top:2px">
                Secure AI Assistant
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 2. User card
        role  = get_role()
        uname = get_username()
        color = role_badge_color(role)
        st.markdown(f"""
        <div style="background:rgba(255,255,255,.07);border-radius:10px;
                    padding:10px 12px;margin:12px 10px 4px">
            <div style="font-size:13px;font-weight:600;color:#e8e8f0">👤 {uname}</div>
            <div style="margin-top:5px">
                <span style="background:{color};color:#fff;padding:2px 9px;
                             border-radius:10px;font-size:10px;font-weight:700;
                             letter-spacing:.5px">{role.upper()}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 3. Nav label
        st.markdown(
            "<div style='font-size:9px;color:rgba(255,255,255,.35);letter-spacing:1.4px;"
            "padding:12px 14px 5px'>NAVIGATION</div>",
            unsafe_allow_html=True,
        )

        current = st.session_state.get("current_page", "💬 Chatbot")

        # 4. Nav buttons
        for name, cfg in PAGES.items():
            if cfg["roles"] and role not in cfg["roles"]:
                continue
            is_active = (name == current)
            st.markdown(
                f'<div style="padding:0 10px" class="{"active-nav" if is_active else ""}">',
                unsafe_allow_html=True,
            )
            if st.button(name, key=f"nav_{name}", use_container_width=True):
                st.session_state["current_page"] = name
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        # 5. CHATS section — only on Chatbot page
        if current == "💬 Chatbot":

            # CHATS label
            st.markdown(
                "<div style='font-size:9px;color:rgba(255,255,255,.35);"
                "letter-spacing:1.4px;padding:12px 14px 4px'>CHATS</div>",
                unsafe_allow_html=True,
            )
            # New Chat — single full-width button, no columns
            st.markdown(
                "<div style='padding:0 10px 4px'>",
                unsafe_allow_html=True,
            )
            if st.button("＋  New Chat", key="new_chat_btn", use_container_width=True):
                _new_session()
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

            # Scrollable history list

            sessions   = st.session_state.get("chat_sessions", [])
            active_sid = st.session_state.get("active_session_id", "")

            if not sessions:
                st.markdown(
                    "<p style='font-size:11px;color:rgba(255,255,255,.3);"
                    "padding:8px 14px;margin:0'>No chats yet.</p>",
                    unsafe_allow_html=True,
                )
            else:
                for sess in sessions:
                    sid    = sess["id"]
                    title  = sess.get("title", "New chat")
                    is_act = (sid == active_sid)

                    col_t, col_d = st.columns([5, 1])
                    with col_t:
                        cls = "hist-title active-hist" if is_act else "hist-title"
                        st.markdown(f'<div class="{cls}">', unsafe_allow_html=True)
                        if st.button(
                            ("▶ " if is_act else "💬 ") + title,
                            key=f"hist_{sid}",
                            use_container_width=True,
                        ):
                            st.session_state["active_session_id"] = sid
                            st.session_state["current_page"]      = "💬 Chatbot"
                            st.rerun()
                        st.markdown('</div>', unsafe_allow_html=True)

                    with col_d:
                        st.markdown('<div class="hist-del">', unsafe_allow_html=True)
                        if st.button("✕", key=f"del_{sid}",
                                     help=f"Delete '{title}'",
                                     use_container_width=True):
                            _delete_session(sid)
                            st.rerun()
                        st.markdown('</div>', unsafe_allow_html=True)

                if len(sessions) > 1:
                    st.markdown('<div class="clear-all">', unsafe_allow_html=True)
                    if st.button("🗑️ Clear all", key="clear_all_btn",
                                 use_container_width=True):
                        _clear_all_sessions()
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)


        # 6. Spacer + Logout pinned at bottom
        st.markdown("<div style='flex:1;min-height:16px'></div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='border-top:1px solid rgba(255,255,255,.08);"
            "padding:10px 10px 16px'>",
            unsafe_allow_html=True,
        )
        st.markdown('<div class="logout-wrap">', unsafe_allow_html=True)
        if st.button("🚪 Logout", key="logout_btn", use_container_width=True):
            logout()
            for k in ["current_page", "chat_sessions",
                       "active_session_id", "_sessions_loaded_for"]:
                st.session_state.pop(k, None)
            st.rerun()
        st.markdown('</div></div>', unsafe_allow_html=True)

    return current


# ── Main router ───────────────────────────────────────────────────────────────

def main():
    if not is_logged_in():
        st.markdown(
            "<style>[data-testid='stSidebar']{display:none !important}</style>",
            unsafe_allow_html=True,
        )
        login.show()
        return

    current = render_sidebar()

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "💬 Chatbot"
        current = "💬 Chatbot"

    cfg = PAGES.get(current)
    if not cfg or (cfg["roles"] and get_role() not in cfg["roles"]):
        st.session_state["current_page"] = "💬 Chatbot"
        st.rerun()

    PAGES[st.session_state["current_page"]]["fn"]()


if __name__ == "__main__":
    main()
