"""
Login page — fixed height, no scrolling, perfectly centered.
"""
import streamlit as st
from utils import api_client, auth


def show():
    # Lock the page height so it never scrolls
    st.markdown("""
    <style>
    html, body, [data-testid="stAppViewContainer"], 
    [data-testid="stAppViewBlockContainer"],
    .main, .main > div, .block-container {
        height: 100vh !important;
        max-height: 100vh !important;
        overflow: hidden !important;
        padding: 0 !important;
        margin: 0 !important;
    }
    .block-container {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        max-width: 100% !important;
        padding: 0 !important;
    }
    /* Hide streamlit top padding */
    [data-testid="stAppViewContainer"] > section > div:first-child {
        padding-top: 0 !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # Centered card using columns
    _, col, _ = st.columns([1, 1.5, 1])

    with col:
        # Header
        st.markdown("""
        <div style="text-align:center;padding:20px 0 18px">
            <div style="font-size:48px">🔐</div>
            <h2 style="color:#1a1a2e;margin:10px 0 4px;font-size:24px;font-weight:700">
                Welcome Back
            </h2>
            <p style="color:#888;font-size:13px;margin:0">
                Sign in to your company account
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Login form card
        st.markdown("""
        <div style="background:#fff;border:1px solid #e8e8e8;border-radius:14px;
                    padding:28px 28px 20px;box-shadow:0 2px 16px rgba(0,0,0,.06)">
        """, unsafe_allow_html=True)

        username = st.text_input("Username", placeholder="Enter your username",
                                  label_visibility="visible")
        password = st.text_input("Password", type="password",
                                  placeholder="Enter your password",
                                  label_visibility="visible")

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

        if st.button("Sign In →", use_container_width=True, type="primary"):
            if not username or not password:
                st.error("Please enter both username and password.")
            else:
                with st.spinner("Authenticating…"):
                    try:
                        data = api_client.login(username, password)
                        auth.login_user(
                            data["access_token"],
                            data["role"],
                            data["username"],
                        )
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

        st.markdown("</div>", unsafe_allow_html=True)

        # Footer note
        st.markdown("""
        <div style="text-align:center;margin-top:14px;padding:12px 16px;
                    background:#f8f9fa;border-radius:10px;border:1px solid #eee">
            <p style="color:#999;font-size:12px;margin:0;line-height:1.6">
                🔒 Access is managed by your administrator.<br>
                Contact HR or IT to get an account.
            </p>
        </div>
        """, unsafe_allow_html=True)