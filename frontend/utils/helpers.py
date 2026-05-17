"""
Reusable UI helpers — formatting, cards, badges, etc.
"""
import streamlit as st
from datetime import datetime


def fmt_bytes(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def fmt_dt(dt_str: str) -> str:
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return dt_str


def role_chip(role: str):
    colors = {
        "admin":    ("#ffeaea", "#e74c3c"),
        "hr":       ("#f3eaff", "#9b59b6"),
        "finance":  ("#eaf4ff", "#2980b9"),
        "employee": ("#eafff3", "#27ae60"),
    }
    bg, fg = colors.get(role, ("#f0f0f0", "#555"))
    st.markdown(
        f'<span style="background:{bg};color:{fg};padding:3px 10px;'
        f'border-radius:12px;font-size:12px;font-weight:600;">{role.upper()}</span>',
        unsafe_allow_html=True,
    )


def status_chip(status: str):
    colors = {
        "success": ("#eafff3", "#27ae60"),
        "denied":  ("#ffeaea", "#e74c3c"),
        "error":   ("#fff5ea", "#e67e22"),
    }
    bg, fg = colors.get(status, ("#f0f0f0", "#555"))
    st.markdown(
        f'<span style="background:{bg};color:{fg};padding:2px 8px;'
        f'border-radius:10px;font-size:11px;font-weight:600;">{status.upper()}</span>',
        unsafe_allow_html=True,
    )


def card(title: str, value, icon: str = "", delta: str = ""):
    st.markdown(
        f"""
        <div style="background:#fff;border:1px solid #e8e8e8;border-radius:12px;
                    padding:20px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.04)">
            <div style="font-size:28px">{icon}</div>
            <div style="font-size:28px;font-weight:700;color:#1a1a2e">{value}</div>
            <div style="color:#666;font-size:13px;margin-top:4px">{title}</div>
            {f'<div style="color:#27ae60;font-size:11px;margin-top:2px">{delta}</div>' if delta else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def info_banner(message: str, kind: str = "info"):
    colors = {
        "info":    ("#eaf4ff", "#2980b9", "ℹ️"),
        "success": ("#eafff3", "#27ae60", "✅"),
        "warning": ("#fff9ea", "#f39c12", "⚠️"),
        "error":   ("#ffeaea", "#e74c3c", "❌"),
    }
    bg, fg, icon = colors.get(kind, colors["info"])
    st.markdown(
        f'<div style="background:{bg};border-left:4px solid {fg};'
        f'padding:12px 16px;border-radius:6px;color:{fg};margin:8px 0">'
        f'{icon} {message}</div>',
        unsafe_allow_html=True,
    )