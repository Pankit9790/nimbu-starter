"""Sends requests to the Nimbu API and shows errors on the screen."""

import os

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")


def call_api(method, path, body=None):
    """Return the JSON answer, or None if something went wrong."""
    headers = {}
    if "token" in st.session_state:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    answer = requests.request(method, API_URL + path, json=body, headers=headers)
    if answer.ok:
        return answer.json()

    st.error(answer.json().get("error", "Something went wrong"))
    return None


def show_login():
    """Show a login form until the user has a token."""
    if "token" in st.session_state:
        return

    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            answer = call_api("POST", "/auth/login", {"email": email, "password": password})
            if answer:
                st.session_state.token = answer["token"]
                st.session_state.role = answer["role"]
                st.rerun()
    st.stop()      # do not show the rest of the page before login


def show_logout():
    if st.sidebar.button("Log out"):
        st.session_state.clear()
        st.rerun()
