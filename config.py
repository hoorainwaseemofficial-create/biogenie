"""
Loads API keys from either:
  - a local .env file (when running on your own machine), or
  - Streamlit Cloud's "Secrets" system (when deployed online)

This means the same code works in both places without changes.
"""

import os
from dotenv import load_dotenv

load_dotenv()  # reads a local .env file, if present (no-op if missing)


def _get_key(name: str) -> str:
    """
    Looks for a key first in Streamlit's Secrets (cloud deployment),
    then falls back to environment variables / .env (local machine).
    """
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        # st.secrets raises if no secrets.toml/Secrets are configured at
        # all (e.g. running locally with only a .env file) -- that's fine,
        # just fall through to the environment variable lookup below.
        pass

    return os.getenv(name, "")


PINECONE_API_KEY = _get_key("PINECONE_API_KEY")
GROQ_API_KEY = _get_key("GROQ_API_KEY")

PINECONE_INDEX_NAME = "biogenie"
GROQ_MODEL = "llama-3.3-70b-versatile"


def check_keys() -> list[str]:
    """Returns a list of missing key names, so the app can warn the user."""
    missing = []
    if not PINECONE_API_KEY:
        missing.append("PINECONE_API_KEY")
    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")
    return missing