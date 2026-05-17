"""
All HTTP calls to the FastAPI backend, centralised here.
"""
import requests
from typing import Optional
import streamlit as st

BASE_URL = "http://localhost:8000"


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _handle(response: requests.Response) -> dict:
    """Raise a friendly Streamlit error on HTTP failures, else return JSON."""
    if response.status_code in (200, 201, 204):
        return response.json() if response.content else {}
    try:
        detail = response.json().get("detail", response.text)
    except Exception:
        detail = response.text
    raise ValueError(f"[{response.status_code}] {detail}")


# ─── Auth ─────────────────────────────────────────────────────────────────────

def login(username: str, password: str) -> dict:
    resp = requests.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": username, "password": password},
    )
    return _handle(resp)


def register(email: str, username: str, password: str, role: str) -> dict:
    resp = requests.post(
        f"{BASE_URL}/api/auth/register",
        json={"email": email, "username": username,
              "password": password, "role": role},
    )
    return _handle(resp)


def get_me(token: str) -> dict:
    return _handle(requests.get(f"{BASE_URL}/api/auth/me", headers=_headers(token)))


# ─── Documents ────────────────────────────────────────────────────────────────

def upload_document(token: str, file, description: str = "") -> dict:
    resp = requests.post(
        f"{BASE_URL}/api/documents/upload",
        headers=_headers(token),
        files={"file": (file.name, file.getvalue(), file.type)},
        data={"description": description},
    )
    return _handle(resp)


def list_documents(token: str) -> list:
    return _handle(requests.get(f"{BASE_URL}/api/documents/", headers=_headers(token)))


def delete_document(token: str, doc_id: str) -> dict:
    return _handle(
        requests.delete(f"{BASE_URL}/api/documents/{doc_id}", headers=_headers(token))
    )


def grant_access(token: str, document_id: str, role: str,
                 can_read: bool = True, can_delete: bool = False) -> dict:
    return _handle(
        requests.post(
            f"{BASE_URL}/api/documents/access",
            headers=_headers(token),
            json={"document_id": document_id, "role": role,
                  "can_read": can_read, "can_delete": can_delete},
        )
    )


# ─── RAG Query ────────────────────────────────────────────────────────────────

def query_rag(token: str, question: str, top_k: int = 4) -> dict:
    return _handle(
        requests.post(
            f"{BASE_URL}/api/query/",
            headers=_headers(token),
            json={"question": question, "top_k": top_k},
        )
    )


def query_history(token: str) -> list:
    return _handle(
        requests.get(f"{BASE_URL}/api/query/history", headers=_headers(token))
    )


# ─── Admin ────────────────────────────────────────────────────────────────────

def list_users(token: str) -> list:
    return _handle(requests.get(f"{BASE_URL}/api/admin/users", headers=_headers(token)))


def update_user(token: str, user_id: str, payload: dict) -> dict:
    return _handle(
        requests.patch(
            f"{BASE_URL}/api/admin/users/{user_id}",
            headers=_headers(token),
            json=payload,
        )
    )


def get_stats(token: str) -> dict:
    return _handle(requests.get(f"{BASE_URL}/api/admin/stats", headers=_headers(token)))

# ─── Add these new functions ──────────────────────────────────────────────────

def create_user(token: str, email: str, username: str, password: str,
                role: str, full_name: str = "", department: str = "") -> dict:
    return _handle(
        requests.post(
            f"{BASE_URL}/api/admin/create-user",
            headers=_headers(token),
            json={
                "email": email, "username": username,
                "password": password, "role": role,
                "full_name": full_name, "department": department,
            },
        )
    )


def toggle_user_active(token: str, user_id: str) -> dict:
    return _handle(
        requests.patch(
            f"{BASE_URL}/api/admin/users/{user_id}/toggle-active",
            headers=_headers(token),
        )
    )


def grant_multi_role_access(token: str, document_id: str, roles: list,
                             can_read: bool = True, can_delete: bool = False) -> list:
    return _handle(
        requests.post(
            f"{BASE_URL}/api/documents/access",
            headers=_headers(token),
            json={
                "document_id": document_id,
                "roles": roles,
                "can_read": can_read,
                "can_delete": can_delete,
            },
        )
    )


def get_audit_logs(token: str) -> list:
    return _handle(
        requests.get(f"{BASE_URL}/api/admin/audit-logs", headers=_headers(token))
    )