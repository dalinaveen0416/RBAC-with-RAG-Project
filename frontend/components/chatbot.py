"""
ChatGPT-style chatbot with PERSISTENT chat history.
History saved to disk — survives page refresh and server restart.

IMPORTANT: render_chat_sidebar() has been REMOVED from this file.
Chat history sidebar is rendered exclusively in app.py → _render_chat_history()
to prevent the duplicate "New Chat" button bug.
"""
import streamlit as st
from utils import api_client, auth
from utils.chat_store import (
    get_user_sessions, get_session, create_session,
    update_session, delete_session,
    delete_all_sessions, set_session_title,
)


# ── Session state helpers ─────────────────────────────────────────────────────

def _username() -> str:
    return auth.get_username() or "unknown"


def _ensure_active_session():
    """
    On every page load:
    1. Load sessions from disk into session_state cache
    2. If no active session, create one
    """
    username = _username()

    if st.session_state.get("_sessions_loaded_for") != username:
        sessions = get_user_sessions(username)
        st.session_state["chat_sessions"]        = sessions
        st.session_state["_sessions_loaded_for"] = username
        if sessions:
            if "active_session_id" not in st.session_state:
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
    if active_id not in ids:
        st.session_state["active_session_id"] = ids[0] if ids else None


def _active_session() -> dict:
    sid  = st.session_state.get("active_session_id")
    sess = get_session(_username(), sid)
    if not sess:
        sess = create_session(_username())
        st.session_state["active_session_id"] = sess["id"]
        _reload_sessions()
    return sess


def _reload_sessions():
    """Refresh session_state cache from disk."""
    username = _username()
    st.session_state["chat_sessions"]        = get_user_sessions(username)
    st.session_state["_sessions_loaded_for"] = username


def _get_messages() -> list:
    return _active_session().get("messages", [])


def _append_and_save(role: str, content: str,
                     sources: list = None, confidence: float = 0.0):
    """Append a message to active session and persist to disk."""
    sess = _active_session()
    msg  = {"role": role, "content": content}
    if sources is not None:
        msg["sources"]    = sources
        msg["confidence"] = confidence
    sess["messages"].append(msg)
    update_session(_username(), sess["id"], sess["messages"])
    _reload_sessions()


# ── Main page ─────────────────────────────────────────────────────────────────

def show():
    """
    Renders the chatbot main area.
    The sidebar (New Chat + history) is rendered by app.py → _render_chat_history().
    Do NOT call render_chat_sidebar() here — it was removed to fix the
    duplicate 'New Chat' button bug.
    """
    auth.require_auth()
    _ensure_active_session()

    st.markdown(
        "<h3 style='margin:0;padding:4px 0 0'>💬 Chatbot</h3>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:var(--color-text-secondary);font-size:13px;"
        "margin:2px 0 16px'>"
        "Answers come only from documents you are authorised to access.</p>",
        unsafe_allow_html=True,
    )

    messages = _get_messages()

    if not messages:
        _render_empty_state()
    else:
        for msg in messages:
            _render_message(msg)

    # Fixed bottom input
    prompt = st.chat_input("Ask something about your documents…")
    if prompt:
        _handle_query(prompt.strip())


# ── Render helpers ────────────────────────────────────────────────────────────

def _render_message(msg: dict):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("sources"):
            _render_sources(msg["sources"], msg.get("confidence", 0))


def _render_sources(sources: list, confidence: float):
    src = " · ".join(f"📄 {s}" for s in sources)
    st.markdown(
        f"<div style='margin-top:8px;padding:8px 12px;"
        f"background:var(--color-background-secondary);"
        f"border-left:3px solid #2980b9;"
        f"border-radius:0 8px 8px 0;"
        f"font-size:12px;color:var(--color-text-secondary)'>"
        f"<b>Sources:</b> {src}&nbsp;·&nbsp;"
        f"<b>Confidence:</b> {confidence:.0%}"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_empty_state():
    username = auth.get_username()
    role     = auth.get_role()
    st.markdown(
        f"""
        <div style="text-align:center;padding:60px 20px 24px">
            <div style="font-size:52px">🤖</div>
            <h3 style="margin:14px 0 6px">Hello, {username.capitalize()}!</h3>
            <p style="color:var(--color-text-secondary);font-size:14px;
                      max-width:400px;margin:0 auto;line-height:1.6">
                Ask anything about your company documents.<br>
                Your <strong>{role}</strong> role determines which
                documents are searched.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    suggestions = {
        "admin":     ["What documents exist?",    "Show HR policies",      "Finance overview"],
        "hr":        ["Leave policy?",             "Onboarding steps",      "Employee benefits"],
        "finance":   ["Q4 budget targets?",        "Expense policy",        "Finance guidelines"],
        "manager":   ["Team KPI guidelines",       "Performance review docs"],
        "team_lead": ["Team policies",             "Project guidelines"],
        "employee":  ["What is the leave policy?", "How to apply for leave?"],
        "intern":    ["Internship policy?",        "Who to contact?"],
    }.get(role, ["What can I ask?"])

    cols = st.columns(len(suggestions))
    for col, s in zip(cols, suggestions):
        with col:
            if st.button(s, use_container_width=True, key=f"sug_{s}"):
                _handle_query(s)


def _handle_query(question: str):
    _append_and_save("user", question)
    set_session_title(
        _username(),
        st.session_state["active_session_id"],
        question,
    )
    _reload_sessions()

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner(""):
            try:
                result     = api_client.query_rag(auth.get_token(), question, top_k=4)
                answer     = result["answer"]
                sources    = result.get("sources", [])
                confidence = result.get("confidence", 0.0)
                st.markdown(answer)
                if sources:
                    _render_sources(sources, confidence)
                _append_and_save("assistant", answer, sources, confidence)
            except ValueError as e:
                err = str(e)
                st.error(err)
                _append_and_save("assistant", f"⚠️ {err}", [], 0)

    st.rerun()