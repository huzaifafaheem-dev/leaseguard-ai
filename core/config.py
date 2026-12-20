"""Configuration, constants, and secure API key resolution for LeaseGuard AI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load local .env if present (never committed to Git)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "LeaseGuard AI"
APP_SUBTITLE = "Smart Rent Agreement & Contract Risk Analyzer"
APP_VERSION = "1.0 (MVP)"

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

# FR-1: File upload limits & allowed types
MAX_UPLOAD_MB = 10
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
ALLOWED_EXTENSIONS = ("pdf", "png", "jpg", "jpeg")

# FR-3: Output language options
LANGUAGE_ENGLISH = "English"
LANGUAGE_ROMAN_URDU = "Roman Urdu"
LANGUAGE_OPTIONS = (LANGUAGE_ENGLISH, LANGUAGE_ROMAN_URDU)

# Mandatory non-dismissible disclaimer (PRD Section 6: Legal Ethics & Liability)
LEGAL_DISCLAIMER = (
    "LeaseGuard AI provides AI-assisted informational guidance only "
    "and does not constitute formal legal advice."
)

# Minimum extracted characters before treating a PDF as scanned/image-only
MIN_PDF_TEXT_CHARS = 50


def get_gemini_api_key() -> Optional[str]:
    """Resolve GEMINI_API_KEY strictly from .env / environment or Streamlit Secrets.

    Priority:
      1. Environment variable (loaded from local .env via python-dotenv)
      2. Streamlit Community Cloud / Hugging Face Secrets (st.secrets)
    """
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key and env_key != "your_gemini_api_key_here":
        return env_key

    try:
        import streamlit as st

        secret_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_key and secret_key != "your_gemini_api_key_here":
            return secret_key
    except Exception:
        # Running outside Streamlit or no secrets.toml configured
        pass

    return None
