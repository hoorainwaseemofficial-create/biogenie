"""
Loads API keys from a local .env file.
This keeps your keys out of the code, so you never accidentally
commit them to GitHub.
"""

import os
from dotenv import load_dotenv

load_dotenv()  # reads the .env file in this folder, if present

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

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
