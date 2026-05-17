"""
Persistent chat history stored in a local JSON file.
Survives page refreshes and server restarts.
"""
import json
import os
import uuid
from datetime import datetime
from typing import List, Optional

CHAT_STORE_PATH = "./chat_history.json"


def _load_all() -> dict:
    """Load all chat data from disk."""
    if not os.path.exists(CHAT_STORE_PATH):
        return {}
    try:
        with open(CHAT_STORE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save_all(data: dict):
    """Save all chat data to disk."""
    try:
        with open(CHAT_STORE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except IOError as e:
        print(f"[chat_store] Failed to save: {e}")


# ── Public API ────────────────────────────────────────────────────────────────

def get_user_sessions(username: str) -> List[dict]:
    """Return all chat sessions for a user, newest first."""
    data = _load_all()
    sessions = data.get(username, [])
    # Newest first
    return sorted(sessions, key=lambda s: s.get("updated_at", ""), reverse=True)


def get_session(username: str, session_id: str) -> Optional[dict]:
    """Return a single session by ID."""
    for s in get_user_sessions(username):
        if s["id"] == session_id:
            return s
    return None


def create_session(username: str) -> dict:
    """Create a new empty session for a user and persist it."""
    session = {
        "id":         str(uuid.uuid4()),
        "title":      "New chat",
        "messages":   [],
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    data = _load_all()
    data.setdefault(username, []).append(session)
    _save_all(data)
    return session


def update_session(username: str, session_id: str,
                   messages: list, title: str = None):
    """Update messages (and optionally title) of an existing session."""
    data = _load_all()
    sessions = data.get(username, [])
    for s in sessions:
        if s["id"] == session_id:
            s["messages"]   = messages
            s["updated_at"] = datetime.utcnow().isoformat()
            if title:
                s["title"] = title
            break
    data[username] = sessions
    _save_all(data)


def delete_session(username: str, session_id: str):
    """Delete a session permanently."""
    data = _load_all()
    data[username] = [
        s for s in data.get(username, [])
        if s["id"] != session_id
    ]
    _save_all(data)


def delete_all_sessions(username: str):
    """Delete all sessions for a user."""
    data = _load_all()
    data[username] = []
    _save_all(data)


def set_session_title(username: str, session_id: str, first_message: str):
    """Set title from first user message if still 'New chat'."""
    data  = _load_all()
    for s in data.get(username, []):
        if s["id"] == session_id and s["title"] == "New chat":
            s["title"]      = first_message[:40] + ("…" if len(first_message) > 40 else "")
            s["updated_at"] = datetime.utcnow().isoformat()
            break
    _save_all(data)