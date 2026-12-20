"""LeaseGuard AI — Rent Agreement & Contract Risk Review (v1.0).

Tech Stack: Python, Streamlit, Google Gemini API, pypdf, Pillow, python-dotenv.
"""

from __future__ import annotations

import base64
import html
import re
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image

from core.analyzer import (
    AnalysisError,
    ContractAnalysis,
    analyze_contract,
    ask_followup_question,
)
from core.config import (
    ALLOWED_EXTENSIONS,
    APP_NAME,
    LANGUAGE_ENGLISH,
    LANGUAGE_OPTIONS,
    LANGUAGE_ROMAN_URDU,
    LEGAL_DISCLAIMER,
    MAX_UPLOAD_MB,
    MODEL_NAME,
    get_gemini_api_key,
)
from core.document_processor import (
    DocumentProcessingError,
    ProcessedDocument,
    process_uploaded_file,
)
from core.report_exporter import generate_markdown_report, generate_text_report

BASE_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = BASE_DIR / "samples"
ASSETS_DIR = BASE_DIR / "assets"
LOGO_ICON_PATH = ASSETS_DIR / "logo_icon.png"


def _load_logo_b64() -> str:
    if LOGO_ICON_PATH.exists():
        return base64.b64encode(LOGO_ICON_PATH.read_bytes()).decode("ascii")
    return ""


def _load_page_icon():
    if LOGO_ICON_PATH.exists():
        try:
            return Image.open(LOGO_ICON_PATH)
        except Exception:
            pass
    return "§"


st.set_page_config(
    page_title=f"{APP_NAME} — Rent Agreement & Contract Risk Review",
    page_icon=_load_page_icon(),
    layout="wide",
    initial_sidebar_state="collapsed",
)

LOGO_B64 = _load_logo_b64()


# ---------------------------------------------------------------------------
# Design System — Editorial LegalTech Harmonized with Navy & Gold Brand Mark
# Canvas: #F8F9FA | Surface: #FFFFFF | Hairline Border: #E5E7EB
# Ink: #111827 | Muted: #6B7280 | Navy Accent: #0B1E3B | Gold Accent: #B8923A
# Semantic Risk:
#   High:   #FEF2F2 bg, #991B1B text, #FECACA border
#   Medium: #FFFBEB bg, #92400E text, #FDE68A border
#   Low:    #ECFDF5 bg, #065F46 text, #A7F3D0 border
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600;700&display=swap');

  /* Strip unnecessary Streamlit chrome while keeping sidebar toggle arrow accessible */
  #MainMenu { visibility: hidden; }
  footer { visibility: hidden; }
  [data-testid="stToolbar"] { visibility: hidden; height: 0; }
  [data-testid="stDecoration"] { display: none; }
  header[data-testid="stHeader"] {
    background: transparent !important;
    height: 2.25rem;
  }

  :root {
    --bg: #F8F9FA;
    --surface: #FFFFFF;
    --surface-hover: #FCFDFE;
    --border: #E5E7EB;
    --border-strong: #D1D5DB;
    --ink: #111827;
    --ink-body: #374151;
    --muted: #6B7280;
    --navy: #0B1E3B;
    --navy-hover: #132C54;
    --gold: #B8923A;
    --gold-soft: #FBF7EC;
    --gold-border: #E6D3A3;
    --high-bg: #FEF2F2;
    --high-ink: #991B1B;
    --high-bar: #DC2626;
    --high-border: #FECACA;
    --med-bg: #FFFBEB;
    --med-ink: #92400E;
    --med-bar: #D97706;
    --med-border: #FDE68A;
    --low-bg: #ECFDF5;
    --low-ink: #065F46;
    --low-bar: #059669;
    --low-border: #A7F3D0;
  }

  html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--ink);
  }

  .stApp {
    background-color: var(--bg);
  }

  .block-container {
    padding-top: 1.75rem;
    padding-bottom: 2.5rem;
    max-width: 1240px;
  }

  /* Consistent hairline container cards created via st.container(border=True) */
  [data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 1.05rem 1.15rem !important;
    box-shadow: 0 1px 2px rgba(11, 30, 59, 0.03) !important;
    transition: border-color 0.16s ease, box-shadow 0.16s ease;
  }
  [data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: #D5DAE1 !important;
    box-shadow: 0 4px 12px rgba(11, 30, 59, 0.05) !important;
  }

  /* Consistent 6px-8px radius for controls */
  div.stButton > button,
  div.stDownloadButton > button,
  [data-testid="stFileUploader"] section,
  [data-testid="stExpander"],
  .stCodeBlock pre,
  [data-testid="stTextInput"] input {
    border-radius: 6px !important;
  }

  /* Buttons */
  div.stButton > button {
    font-family: 'Inter', sans-serif;
    font-size: 0.855rem;
    font-weight: 500;
    background-color: var(--surface);
    color: var(--ink);
    border: 1px solid var(--border-strong);
    box-shadow: none;
    min-height: 2.35rem;
    padding: 0.42rem 0.85rem;
    transition: background-color 0.14s ease, border-color 0.14s ease, transform 0.12s ease;
  }
  div.stButton > button:hover {
    background-color: #F3F4F6;
    border-color: var(--navy);
    color: var(--navy);
    transform: translateY(-1px);
  }
  div.stButton > button:active {
    transform: translateY(0);
  }
  div.stButton > button[kind="primary"] {
    background-color: var(--navy);
    border: 1px solid var(--navy);
    color: #FFFFFF;
    font-weight: 600;
  }
  div.stButton > button[kind="primary"]:hover {
    background-color: var(--navy-hover);
    border-color: var(--gold);
    color: #FFFFFF;
  }

  div.stDownloadButton > button {
    font-family: 'Inter', sans-serif;
    font-size: 0.84rem;
    font-weight: 500;
    background-color: var(--surface);
    color: var(--ink);
    border: 1px solid var(--border-strong);
    box-shadow: none;
    min-height: 2.35rem;
    padding: 0.42rem 0.9rem;
    transition: all 0.14s ease;
  }
  div.stDownloadButton > button:hover {
    background-color: var(--gold-soft);
    border-color: var(--gold);
    color: var(--navy);
  }

  /* Segmented Language Toggle — right-aligned neatly in header */
  [data-testid="stSegmentedControl"] {
    display: flex;
    justify-content: flex-end;
    width: 100%;
  }
  [data-testid="stSegmentedControl"] > div {
    background-color: #EFEFF1;
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 2px;
  }
  [data-testid="stSegmentedControl"] button {
    font-size: 0.81rem !important;
    font-weight: 500 !important;
    border-radius: 5px !important;
    padding: 0.3rem 0.8rem !important;
    border: none !important;
  }
  [data-testid="stSegmentedControl"] button[aria-checked="true"],
  [data-testid="stSegmentedControl"] button[data-selected="true"] {
    background-color: var(--navy) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
  }

  /* Inline SVG Helper */
  .lg-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    line-height: 0;
  }
  .lg-mono {
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
  }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background-color: var(--surface);
    border-right: 1px solid var(--border);
  }
  section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
    padding-left: 1.15rem;
    padding-right: 1.15rem;
  }
  .lg-side-brand {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    padding-bottom: 0.9rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1.15rem;
  }
  .lg-side-logo {
    width: 30px;
    height: 30px;
    border-radius: 6px;
    border: 1px solid var(--gold-border);
    display: block;
    flex-shrink: 0;
  }
  .lg-side-brand-name {
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--navy);
    letter-spacing: -0.02em;
    line-height: 1.1;
  }
  .lg-side-brand-sub {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.67rem;
    color: var(--muted);
    margin-top: 0.12rem;
  }
  .lg-side-group {
    margin-bottom: 1.1rem;
  }
  .lg-side-label {
    display: flex;
    align-items: center;
    gap: 0.36rem;
    font-size: 0.68rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--muted);
    margin-bottom: 0.4rem;
  }
  .lg-side-box {
    background-color: var(--bg);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.72rem 0.85rem;
    font-size: 0.8rem;
    color: var(--ink-body);
    line-height: 1.5;
  }
  .lg-side-box ul {
    margin: 0;
    padding-left: 1rem;
  }
  .lg-side-box li {
    margin-bottom: 0.28rem;
  }
  .lg-side-box li:last-child {
    margin-bottom: 0;
  }
  .lg-status-row {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--ink);
  }
  .lg-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
  }
  .lg-dot-ok {
    background: #059669;
    box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.14);
  }
  .lg-dot-err {
    background: #DC2626;
    box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.14);
  }

  /* Compact Header Lockup with Logo + Gold Rule */
  .lg-brand-lockup {
    display: flex;
    align-items: center;
    gap: 0.85rem;
  }
  .lg-logo-img {
    width: 46px;
    height: 46px;
    border-radius: 8px;
    border: 1px solid var(--gold-border);
    display: block;
    flex-shrink: 0;
  }
  .lg-brand-text {
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 0.16rem;
  }
  .lg-header-title {
    font-size: 1.48rem;
    font-weight: 700;
    color: var(--navy);
    letter-spacing: -0.025em;
    line-height: 1.1;
    margin: 0 !important;
    padding: 0 !important;
  }
  .lg-header-desc {
    font-size: 0.84rem;
    color: var(--muted);
    line-height: 1.25;
    margin: 0 !important;
    padding: 0 !important;
  }
  .lg-header-rule {
    height: 1px;
    background: linear-gradient(90deg, var(--gold) 0%, var(--gold) 56px, var(--border) 56px, var(--border) 100%);
    margin: 0.85rem 0 1.25rem 0;
  }

  /* Interactive Step Progress Bar */
  .lg-stepper {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.65rem;
    margin-bottom: 1.25rem;
  }
  .lg-step {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.5rem 0.8rem;
    font-size: 0.79rem;
    color: var(--muted);
    font-weight: 500;
    transition: all 0.16s ease;
  }
  .lg-step-num {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
    width: 20px;
    height: 20px;
    border-radius: 5px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #F3F4F6;
    color: var(--muted);
    flex-shrink: 0;
  }
  .lg-step-active {
    border-color: var(--navy);
    color: var(--navy);
    font-weight: 600;
    background: var(--surface);
  }
  .lg-step-active .lg-step-num {
    background: var(--navy);
    color: #FFFFFF;
  }
  .lg-step-done {
    border-color: var(--gold-border);
    color: var(--ink);
    background: var(--gold-soft);
  }
  .lg-step-done .lg-step-num {
    background: var(--gold);
    color: #FFFFFF;
  }

  /* Panel & Section Headings */
  .lg-panel-label {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.71rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.065em;
    color: var(--muted);
    margin-bottom: 0.55rem;
  }
  .lg-section-head-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    margin: 1.35rem 0 0.55rem 0;
  }
  .lg-section-title {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--navy);
    letter-spacing: -0.01em;
    margin: 0;
  }
  .lg-section-count {
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.72rem;
    color: var(--muted);
    background: #F3F4F6;
    border: 1px solid var(--border);
    padding: 0.1rem 0.45rem;
    border-radius: 4px;
  }
  .lg-section-sub {
    font-size: 0.82rem;
    color: var(--muted);
    margin: -0.2rem 0 0.7rem 0;
  }

  /* Uploader */
  [data-testid="stFileUploader"] section {
    background-color: var(--bg);
    border: 1px dashed var(--border-strong);
    padding: 1rem 0.85rem;
    transition: border-color 0.15s ease, background-color 0.15s ease;
  }
  [data-testid="stFileUploader"] section:hover {
    border-color: var(--navy);
    background-color: #F3F6FA;
  }
  .lg-quiet-note {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.36rem;
    font-size: 0.75rem;
    color: var(--muted);
    margin-top: 0.55rem;
    line-height: 1.4;
    text-align: center;
  }

  /* Active File Strip */
  .lg-file-card {
    background: var(--bg);
    border: 1px solid var(--border);
    border-left: 3px solid var(--gold);
    border-radius: 6px;
    padding: 0.65rem 0.8rem;
    margin-top: 0.8rem;
  }
  .lg-file-head {
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }
  .lg-file-name {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.76rem;
    font-weight: 500;
    color: var(--ink);
    word-break: break-all;
  }
  .lg-file-meta {
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.7rem;
    color: var(--muted);
    margin-top: 0.2rem;
    padding-left: 1.2rem;
  }

  /* Empty State Cards */
  .lg-card-title {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--navy);
    margin: 0 0 0.4rem 0;
  }
  .lg-card-text {
    font-size: 0.855rem;
    color: var(--muted);
    line-height: 1.56;
    margin: 0;
  }
  .lg-feature-list {
    margin: 0.7rem 0 0 0;
    padding: 0;
    list-style: none;
  }
  .lg-feature-list li {
    display: flex;
    align-items: flex-start;
    gap: 0.5rem;
    font-size: 0.835rem;
    color: var(--ink-body);
    padding: 0.34rem 0;
    border-bottom: 1px solid #F3F4F6;
    line-height: 1.45;
  }
  .lg-feature-list li:last-child {
    border-bottom: none;
    padding-bottom: 0;
  }

  /* Key Terms Strip (4-column equal-height KPI row) */
  .lg-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 0.85rem;
    align-items: stretch;
  }
  .lg-kpi-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 2px solid var(--navy);
    border-radius: 8px;
    padding: 0.9rem 1rem;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .lg-kpi-card:hover {
    transform: translateY(-2px);
    border-top-color: var(--gold);
    box-shadow: 0 6px 16px rgba(11, 30, 59, 0.06);
  }
  .lg-kpi-label {
    display: flex;
    align-items: center;
    gap: 0.36rem;
    font-size: 0.69rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 0.38rem;
  }
  .lg-kpi-value {
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--ink);
    line-height: 1.42;
    font-variant-numeric: tabular-nums;
  }
  .lg-kpi-value .lg-num {
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 500;
    font-size: 0.84rem;
    color: var(--navy);
  }

  /* Overall Risk Banner + Segmented Distribution Bar */
  .lg-risk-banner {
    border-radius: 8px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.9rem;
    border: 1px solid var(--border);
  }
  .lg-risk-banner-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    font-size: 0.87rem;
    font-weight: 600;
  }
  .lg-risk-banner-high {
    background: var(--high-bg);
    color: var(--high-ink);
    border-color: var(--high-border);
  }
  .lg-risk-banner-medium {
    background: var(--med-bg);
    color: var(--med-ink);
    border-color: var(--med-border);
  }
  .lg-risk-banner-low {
    background: var(--low-bg);
    color: var(--low-ink);
    border-color: var(--low-border);
  }
  .lg-risk-banner-meta {
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.74rem;
    font-weight: 500;
  }
  .lg-dist-bar {
    display: flex;
    height: 6px;
    width: 100%;
    border-radius: 3px;
    overflow: hidden;
    background: rgba(17, 24, 39, 0.08);
    margin-top: 0.65rem;
    gap: 2px;
  }
  .lg-dist-high { background: var(--high-bar); height: 100%; }
  .lg-dist-med { background: var(--med-bar); height: 100%; }
  .lg-dist-low { background: var(--low-bar); height: 100%; }

  /* Executive Summary */
  .lg-summary-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 3px solid var(--gold);
    border-radius: 8px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.35rem;
  }
  .lg-summary-text {
    font-size: 0.9rem;
    color: #1F2937;
    line-height: 1.62;
    margin: 0.25rem 0 0 0;
  }

  /* Pills */
  .lg-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
    padding: 0.16rem 0.48rem;
    border-radius: 4px;
    font-size: 0.67rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    border: 1px solid transparent;
    line-height: 1.2;
  }
  .lg-pill-high {
    background: var(--high-bg);
    color: var(--high-ink);
    border-color: var(--high-border);
  }
  .lg-pill-medium {
    background: var(--med-bg);
    color: var(--med-ink);
    border-color: var(--med-border);
  }
  .lg-pill-low {
    background: var(--low-bg);
    color: var(--low-ink);
    border-color: var(--low-border);
  }
  .lg-pill-cat {
    background: #F3F4F6;
    color: #4B5563;
    border-color: var(--border);
    text-transform: none;
    letter-spacing: 0;
    font-weight: 500;
  }
  .lg-pill-navy {
    background: #EEF2F7;
    color: var(--navy);
    border-color: #CBD5E1;
    font-family: 'IBM Plex Mono', monospace;
    text-transform: none;
    letter-spacing: 0;
    font-weight: 500;
  }

  /* Red Flag Cards */
  .lg-flag-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.98rem 1.15rem;
    margin-bottom: 0.65rem;
    transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .lg-flag-card:hover {
    transform: translateY(-1px);
    box-shadow: 0 5px 14px rgba(11, 30, 59, 0.055);
  }
  .lg-flag-high { border-left: 3px solid var(--high-bar); }
  .lg-flag-medium { border-left: 3px solid var(--med-bar); }
  .lg-flag-low { border-left: 3px solid var(--low-bar); }
  .lg-flag-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.42rem;
    margin-bottom: 0.45rem;
  }
  .lg-flag-title {
    font-size: 0.94rem;
    font-weight: 600;
    color: var(--ink);
    margin: 0 0 0.48rem 0;
    letter-spacing: -0.01em;
  }
  .lg-quote {
    background: var(--bg);
    border-left: 2px solid #9CA3AF;
    color: var(--ink-body);
    padding: 0.48rem 0.8rem;
    font-size: 0.835rem;
    line-height: 1.5;
    margin: 0 0 0.55rem 0;
    border-radius: 0 4px 4px 0;
    font-style: italic;
  }
  .lg-flag-exp {
    font-size: 0.87rem;
    color: var(--ink-body);
    line-height: 1.56;
    margin: 0;
  }

  /* Negotiation Card Details (inside st.container(border=True)) */
  .lg-neg-body {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.9rem;
    margin-top: 0.15rem;
    padding: 0.58rem 0.78rem;
    background: var(--bg);
    border-radius: 6px;
    border: 1px solid #EEF0F3;
  }
  .lg-neg-col-label {
    font-size: 0.67rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 0.2rem;
  }
  .lg-neg-col-text {
    font-size: 0.825rem;
    color: var(--ink-body);
    line-height: 1.48;
  }

  /* Table for additional terms */
  .lg-table-wrap {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 0.75rem;
  }
  .lg-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.855rem;
  }
  .lg-table td {
    padding: 0.6rem 0.9rem;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
    line-height: 1.48;
  }
  .lg-table tr:last-child td { border-bottom: none; }
  .lg-table td:first-child { font-weight: 600; color: var(--navy); width: 30%; }
  .lg-table td:last-child { color: var(--ink-body); }

  .lg-missing-card {
    background: var(--bg);
    border: 1px solid var(--border);
    border-left: 2px solid var(--med-bar);
    border-radius: 6px;
    padding: 0.6rem 0.9rem;
    margin-bottom: 0.42rem;
    font-size: 0.845rem;
    color: var(--ink-body);
    line-height: 1.48;
  }

  /* Footer Action Row */
  .lg-footer-rule {
    height: 1px;
    background: var(--border);
    margin: 1.85rem 0 1rem 0;
  }
  .lg-disclaimer-muted {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.78rem;
    color: var(--muted);
    line-height: 1.48;
  }

  /* Responsive */
  @media (max-width: 960px) {
    .lg-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .lg-stepper { grid-template-columns: 1fr; }
    .lg-neg-body { grid-template-columns: 1fr; }
  }
  @media (max-width: 600px) {
    .lg-kpi-grid { grid-template-columns: 1fr; }
  }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Crisp Monochrome Stroke SVG Icons (Lucide-style)
# ---------------------------------------------------------------------------
_ICON_PATHS: dict[str, str] = {
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "lock": (
        '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>'
        '<path d="M7 11V7a5 5 0 0 1 10 0v4"/>'
    ),
    "camera": (
        '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/>'
        '<circle cx="12" cy="13" r="3"/>'
    ),
    "upload": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="17 8 12 3 7 8"/>'
        '<line x1="12" y1="3" x2="12" y2="15"/>'
    ),
    "file_text": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<line x1="16" y1="13" x2="8" y2="13"/>'
        '<line x1="16" y1="17" x2="8" y2="17"/>'
        '<line x1="10" y1="9" x2="8" y2="9"/>'
    ),
    "file_check": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<path d="m9 15 2 2 4-4"/>'
    ),
    "search_check": (
        '<path d="m8 11 2 2 4-4"/>'
        '<circle cx="11" cy="11" r="8"/>'
        '<path d="m21 21-4.3-4.3"/>'
    ),
    "banknote": (
        '<rect x="2" y="6" width="20" height="12" rx="2"/>'
        '<circle cx="12" cy="12" r="2"/>'
        '<path d="M6 12h.01M18 12h.01"/>'
    ),
    "shield_check": (
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "calendar": (
        '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>'
        '<line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/>'
        '<line x1="3" y1="10" x2="21" y2="10"/>'
    ),
    "clock": (
        '<circle cx="12" cy="12" r="10"/>'
        '<polyline points="12 6 12 12 16 14"/>'
    ),
    "flag": (
        '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/>'
        '<line x1="4" y1="22" x2="4" y2="15"/>'
    ),
    "alert_circle": (
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/>'
        '<line x1="12" y1="16" x2="12.01" y2="16"/>'
    ),
    "alert_triangle": (
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/>'
        '<line x1="12" y1="17" x2="12.01" y2="17"/>'
    ),
    "check_circle": (
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
        '<polyline points="22 4 12 14.01 9 11.01"/>'
    ),
    "check_square": (
        '<polyline points="9 11 12 14 22 4"/>'
        '<path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>'
    ),
    "message_square": (
        '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'
    ),
    "scale": (
        '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
        '<path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
        '<path d="M7 21h10"/>'
        '<path d="M12 3v18"/>'
        '<path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>'
    ),
    "check": '<polyline points="20 6 9 17 4 12"/>',
}


def _icon(name: str, size: int = 14, color: str = "currentColor", stroke: float = 1.85) -> str:
    body = _ICON_PATHS.get(name, "")
    return (
        f'<span class="lg-icon">'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
        f"</span>"
    )


def _logo_img(css_cls: str, alt: str = "LeaseGuard AI logo") -> str:
    if LOGO_B64:
        return f'<img class="{css_cls}" src="data:image/png;base64,{LOGO_B64}" alt="{_esc(alt)}"/>'
    return ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _esc(text: object) -> str:
    return html.escape(str(text or ""))


def _format_rich_text(text: object) -> str:
    """Safely escape HTML, then render **bold** markers as <strong> for Roman Urdu legal terms."""
    escaped = _esc(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def _format_kpi_value(text: object) -> str:
    """Wrap currency/date numbers in IBM Plex Mono tabular-nums span safely."""
    rich = _format_rich_text(text)
    return re.sub(
        r"((?:PKR|Rs\.?|USD|\$)\s?[\d,]+(?:\.\d+)?|\b\d+(?:\s*(?:months?|days?|years?|%))?\b)",
        r'<span class="lg-num">\1</span>',
        rich,
    )


def _risk_pill_html(level: str) -> str:
    meta = {
        "High": ("lg-pill-high", "alert_circle", "#991B1B"),
        "Medium": ("lg-pill-medium", "alert_triangle", "#92400E"),
        "Low": ("lg-pill-low", "check_circle", "#065F46"),
    }
    cls, icon_name, icon_color = meta.get(level, ("lg-pill-cat", "alert_circle", "#4B5563"))
    return f'<span class="lg-pill {cls}">{_icon(icon_name, 11, icon_color, 2.1)}{_esc(level.upper())}</span>'


def _safe_filename_stem(filename: str) -> str:
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")
    return cleaned or "contract"


def _init_session_state() -> None:
    defaults = {
        "processed_doc": None,
        "doc_signature": None,
        "analysis": None,
        "analysis_language": LANGUAGE_ENGLISH,
        "elapsed_seconds": 0.0,
        "chat_history": [],
        "demo_sample_name": None,
        "demo_sample_bytes": None,
        "pending_question": None,
        "uploader_key": 0,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _reset_analysis_state(clear_demo: bool = False) -> None:
    st.session_state["processed_doc"] = None
    st.session_state["doc_signature"] = None
    st.session_state["analysis"] = None
    st.session_state["elapsed_seconds"] = 0.0
    st.session_state["chat_history"] = []
    st.session_state["pending_question"] = None
    if clear_demo:
        st.session_state["demo_sample_name"] = None
        st.session_state["demo_sample_bytes"] = None
        st.session_state["uploader_key"] = st.session_state.get("uploader_key", 0) + 1


def _load_sample_into_state(pdf_filename: str, txt_filename: str, demo_key: str) -> None:
    _reset_analysis_state(clear_demo=True)
    sample_path = SAMPLES_DIR / pdf_filename
    if sample_path.exists():
        st.session_state["demo_sample_name"] = pdf_filename
        st.session_state["demo_sample_bytes"] = sample_path.read_bytes()
        st.toast(f"Loaded {pdf_filename}")
        return

    txt_path = SAMPLES_DIR / txt_filename
    if txt_path.exists():
        raw_text = txt_path.read_text(encoding="utf-8")
        raw_bytes = raw_text.encode("utf-8")
        st.session_state["processed_doc"] = ProcessedDocument(
            filename=pdf_filename,
            file_extension="pdf",
            mime_type="application/pdf",
            size_bytes=len(raw_bytes),
            source_kind="pdf_text",
            page_count=2,
            extracted_text=raw_text,
            raw_bytes=raw_bytes,
            processing_note="Loaded sample contract in memory.",
        )
        st.session_state["doc_signature"] = demo_key
        st.toast(f"Loaded {pdf_filename}")


def _build_landlord_message(
    analysis: ContractAnalysis,
    selected_items: list,
    output_language: str,
) -> str:
    """Build a polite, WhatsApp-ready negotiation message from checked checklist items."""
    if not selected_items:
        return (
            "Select one or more items above to generate a message you can send."
            if output_language == LANGUAGE_ENGLISH
            else "Upar se kam az kam ek point select karein taake WhatsApp message tayyar ho sake."
        )

    def _strip_md(value: str) -> str:
        return re.sub(r"\*\*(.+?)\*\*", r"\1", value or "").strip()

    is_freelance = any(
        kw in analysis.document_type.lower()
        for kw in ("freelance", "service", "contractor", "nda", "developer", "client")
    )
    recipient = "Sir/Madam" if is_freelance else "Assalam-o-Alaikum"

    if output_language == LANGUAGE_ROMAN_URDU:
        greeting = (
            "Assalam-o-Alaikum, maine agreement ghor se parh liya hai. "
            "Sign karne se pehle main chand points par clarification aur chhoti tabdeelian chahta/chahti hoon:"
        )
        closing = "Agar hum in points par agree kar lein to main sign karne ke liye tayyar hoon. Shukriya."
    else:
        greeting = (
            f"{recipient}, thank you for sharing the agreement. "
            "Before signing, could we please review and clarify the following points?"
        )
        closing = "Once these points are updated in writing, I will be happy to proceed with signing. Thank you."

    lines = [greeting, ""]
    for idx, neg in enumerate(selected_items, start=1):
        lines.append(f"{idx}. {_strip_md(neg.topic)}")
        lines.append(f"   - {_strip_md(neg.question_to_ask)}")
        lines.append(f"   - Suggested wording: {_strip_md(neg.proposed_edit)}")
    lines.extend(["", closing])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# UI Sections
# ---------------------------------------------------------------------------
def _render_sidebar(api_key_ready: bool) -> None:
    """Collapsible sidebar holding System Status, Privacy & Security, and Photo & Scan Tips."""
    with st.sidebar:
        st.markdown(
            f'<div class="lg-side-brand">'
            f'{_logo_img("lg-side-logo")}'
            f'<div>'
            f'<div class="lg-side-brand-name">{_esc(APP_NAME)}</div>'
            f'<div class="lg-side-brand-sub">v1.0 · Risk Review</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        dot_cls = "lg-dot-ok" if api_key_ready else "lg-dot-err"
        status_label = "API connected" if api_key_ready else "API key missing"
        status_meta = (
            f'<div class="lg-mono" style="font-size:0.71rem;color:#6B7280;margin-top:0.25rem;padding-left:0.95rem;">{_esc(MODEL_NAME)}</div>'
            if api_key_ready
            else '<div style="font-size:0.75rem;color:#991B1B;margin-top:0.25rem;">Add <code>GEMINI_API_KEY</code> to <code>.env</code> or Streamlit Secrets.</div>'
        )
        st.markdown(
            f'<div class="lg-side-group">'
            f'<div class="lg-side-label">{_icon("activity", 12, "#6B7280")}System Status</div>'
            f'<div class="lg-side-box">'
            f'<div class="lg-status-row"><span class="lg-dot {dot_cls}"></span><span>{_esc(status_label)}</span></div>'
            f'{status_meta}'
            f'</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="lg-side-group">'
            f'<div class="lg-side-label">{_icon("lock", 12, "#6B7280")}Privacy &amp; Security</div>'
            f'<div class="lg-side-box">'
            f'Uploaded PDFs and photos are processed strictly in memory and are never written to disk or stored on a server. '
            f'Clearing the session removes all contract data immediately.'
            f'</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="lg-side-group">'
            f'<div class="lg-side-label">{_icon("camera", 12, "#6B7280")}Photo &amp; Scan Tips</div>'
            f'<div class="lg-side-box"><ul>'
            f'<li>Take photos in bright, even light with no glare.</li>'
            f'<li>Keep the page flat with all four corners visible.</li>'
            f'<li>Best on printed English text; handwritten Urdu Nastaliq has limited accuracy in v1.0.</li>'
            f'</ul></div></div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="lg-side-label">{_icon("file_text", 12, "#6B7280")}Sample Files</div>',
            unsafe_allow_html=True,
        )
        if st.button(
            "Load Sample Agreement",
            key="sb_rent",
            icon=":material/description:",
            use_container_width=True,
        ):
            _load_sample_into_state(
                "sample_rent_agreement.pdf", "sample_rent_agreement.txt", "demo:rent"
            )
            st.rerun()
        if st.button(
            "Load Freelance Contract",
            key="sb_freelance",
            icon=":material/work:",
            use_container_width=True,
        ):
            _load_sample_into_state(
                "sample_freelance_contract.pdf",
                "sample_freelance_contract.txt",
                "demo:freelance",
            )
            st.rerun()


def _render_header() -> str:
    """Compact top header bar: Brand logo + descriptor on left, segmented toggle on right."""
    head_left, head_right = st.columns([0.7, 0.3], vertical_alignment="center")
    with head_left:
        st.markdown(
            f'<div class="lg-brand-lockup">'
            f'{_logo_img("lg-logo-img")}'
            f'<div class="lg-brand-text">'
            f'<div class="lg-header-title">{_esc(APP_NAME)}</div>'
            f'<div class="lg-header-desc">Rent Agreement &amp; Contract Risk Review</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with head_right:
        current = st.session_state["analysis_language"]
        if hasattr(st, "segmented_control"):
            chosen = st.segmented_control(
                "Language",
                options=list(LANGUAGE_OPTIONS),
                default=current,
                selection_mode="single",
                label_visibility="collapsed",
                key="lang_toggle",
            )
            selected_language = chosen or current
        else:
            selected_language = st.radio(
                "Language",
                options=list(LANGUAGE_OPTIONS),
                index=0 if current == LANGUAGE_ENGLISH else 1,
                horizontal=True,
                label_visibility="collapsed",
                key="lang_toggle_radio",
            )

    st.markdown('<div class="lg-header-rule"></div>', unsafe_allow_html=True)
    return selected_language


def _render_stepper(has_doc: bool, has_analysis: bool) -> None:
    """Interactive 3-step workflow bar showing current state at a glance."""
    def _cls(step_idx: int) -> str:
        if has_analysis:
            return "lg-step lg-step-done" if step_idx < 3 else "lg-step lg-step-active"
        if has_doc:
            if step_idx == 1:
                return "lg-step lg-step-done"
            return "lg-step lg-step-active" if step_idx == 2 else "lg-step"
        return "lg-step lg-step-active" if step_idx == 1 else "lg-step"

    def _badge(step_idx: int) -> str:
        if (has_doc and step_idx == 1) or (has_analysis and step_idx < 3):
            return f'<span class="lg-step-num">{_icon("check", 11, "#FFFFFF", 2.5)}</span>'
        return f'<span class="lg-step-num">0{step_idx}</span>'

    st.markdown(
        f'<div class="lg-stepper">'
        f'<div class="{_cls(1)}">{_badge(1)}<span>Upload Agreement</span></div>'
        f'<div class="{_cls(2)}">{_badge(2)}<span>Run AI Risk Analysis</span></div>'
        f'<div class="{_cls(3)}">{_badge(3)}<span>Review &amp; Negotiate</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_empty_state() -> None:
    """Equal-height 2-column empty state with integrated, aligned action buttons."""
    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        with st.container(border=True, height=258):
            st.markdown(
                f'<div class="lg-card-title">{_icon("search_check", 16, "#0B1E3B")}What gets reviewed</div>'
                f'<p class="lg-card-text">Upload a stamp-paper photo, rent agreement PDF, or freelance contract to extract plain-language terms within seconds.</p>'
                f'<ul class="lg-feature-list">'
                f'<li>{_icon("check", 13, "#B8923A", 2.3)}<span><strong>Key Terms:</strong> Rent, Deposit, Duration, Notice Period</span></li>'
                f'<li>{_icon("check", 13, "#B8923A", 2.3)}<span><strong>Red Flags:</strong> Rated High, Medium, or Low severity</span></li>'
                f'<li>{_icon("check", 13, "#B8923A", 2.3)}<span><strong>Negotiations:</strong> Checklist with WhatsApp-ready message</span></li>'
                f'</ul>',
                unsafe_allow_html=True,
            )
    with col_b:
        with st.container(border=True, height=258):
            st.markdown(
                f'<div class="lg-card-title">{_icon("file_text", 16, "#0B1E3B")}Try a sample agreement</div>'
                f'<p class="lg-card-text">No contract handy? Load a realistic Pakistani agreement with planted risky clauses to preview the full review instantly.</p>',
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.95rem;'></div>", unsafe_allow_html=True)
            if st.button(
                "Load Sample Agreement",
                key="empty_sample_rent",
                type="primary",
                icon=":material/description:",
                use_container_width=True,
            ):
                _load_sample_into_state(
                    "sample_rent_agreement.pdf", "sample_rent_agreement.txt", "demo:rent"
                )
                st.rerun()
            if st.button(
                "Load Freelance Contract",
                key="empty_sample_freelance",
                icon=":material/work:",
                use_container_width=True,
            ):
                _load_sample_into_state(
                    "sample_freelance_contract.pdf",
                    "sample_freelance_contract.txt",
                    "demo:freelance",
                )
                st.rerun()


def _render_ready_state(doc: ProcessedDocument) -> None:
    """Clean workspace state when a document is loaded and waiting for analysis."""
    with st.container(border=True):
        st.markdown(
            f'<div class="lg-card-title">{_icon("file_check", 17, "#0B1E3B")}Document ready for review</div>'
            f'<p class="lg-card-text">'
            f'<span class="lg-mono" style="color:#111827;font-weight:500;">{_esc(doc.filename)}</span> '
            f'({_esc(doc.size_label)}, {doc.page_count} page(s)) is loaded in memory. '
            f'Confirm your output language in the top-right bar, then click <strong>Analyze Contract</strong> in the left panel.'
            f'</p>',
            unsafe_allow_html=True,
        )


def _render_results(
    doc: ProcessedDocument,
    analysis: ContractAnalysis,
    output_language: str,
    elapsed_seconds: float,
) -> None:
    kt = analysis.key_terms
    high_count = sum(1 for r in analysis.red_flags if r.severity == "High")
    med_count = sum(1 for r in analysis.red_flags if r.severity == "Medium")
    low_count = sum(1 for r in analysis.red_flags if r.severity == "Low")
    total_flags = max(1, len(analysis.red_flags))

    # 1. Key Terms Strip (4-column equal-height KPI row)
    st.markdown(
        f'<div class="lg-kpi-grid">'
        f'<div class="lg-kpi-card"><div class="lg-kpi-label">{_icon("banknote", 13, "#6B7280")}Monthly Rent / Fee</div><div class="lg-kpi-value">{_format_kpi_value(kt.rent_or_fee)}</div></div>'
        f'<div class="lg-kpi-card"><div class="lg-kpi-label">{_icon("shield_check", 13, "#6B7280")}Security Deposit</div><div class="lg-kpi-value">{_format_kpi_value(kt.deposit)}</div></div>'
        f'<div class="lg-kpi-card"><div class="lg-kpi-label">{_icon("calendar", 13, "#6B7280")}Duration</div><div class="lg-kpi-value">{_format_kpi_value(kt.duration)}</div></div>'
        f'<div class="lg-kpi-card"><div class="lg-kpi-label">{_icon("clock", 13, "#6B7280")}Notice Period</div><div class="lg-kpi-value">{_format_kpi_value(kt.notice_period)}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 2. Overall Risk Banner + Proportion Bar
    overall = analysis.overall_risk_level
    banner_meta = {
        "High": ("lg-risk-banner-high", "alert_circle", "#991B1B"),
        "Medium": ("lg-risk-banner-medium", "alert_triangle", "#92400E"),
        "Low": ("lg-risk-banner-low", "check_circle", "#065F46"),
    }
    banner_cls, banner_icon, banner_color = banner_meta.get(
        overall, ("lg-risk-banner-medium", "alert_triangle", "#92400E")
    )
    if high_count > 0:
        clause_summary = f"{high_count} Critical Clause{'s' if high_count != 1 else ''} Found"
    elif med_count > 0:
        clause_summary = f"{med_count} Moderate Clause{'s' if med_count != 1 else ''} Found"
    else:
        clause_summary = f"{len(analysis.red_flags)} Item{'s' if len(analysis.red_flags) != 1 else ''} Noted"

    dist_segments = ""
    if high_count:
        dist_segments += f'<div class="lg-dist-high" style="width:{high_count / total_flags * 100:.1f}%;"></div>'
    if med_count:
        dist_segments += f'<div class="lg-dist-med" style="width:{med_count / total_flags * 100:.1f}%;"></div>'
    if low_count:
        dist_segments += f'<div class="lg-dist-low" style="width:{low_count / total_flags * 100:.1f}%;"></div>'

    st.markdown(
        f'<div class="lg-risk-banner {banner_cls}">'
        f'<div class="lg-risk-banner-top">'
        f'<span style="display:inline-flex;align-items:center;gap:0.42rem;">{_icon(banner_icon, 16, banner_color, 2.0)}{_esc(overall.upper())} RISK — {_esc(clause_summary)}</span>'
        f'<span class="lg-risk-banner-meta">{high_count} HIGH · {med_count} MED · {low_count} LOW · {elapsed_seconds:.1f}s</span>'
        f'</div>'
        f'<div class="lg-dist-bar">{dist_segments}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Executive Summary
    st.markdown(
        f'<div class="lg-summary-card">'
        f'<div class="lg-kpi-label">{_icon("file_text", 13, "#B8923A")}{_esc(analysis.document_type)} · Executive Summary</div>'
        f'<p class="lg-summary-text">{_format_rich_text(analysis.executive_summary)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 3. Red Flags List with Interactive Severity Filter + Keyword Search
    st.markdown(
        f'<div class="lg-section-head-row">'
        f'<div class="lg-section-title">{_icon("flag", 15, "#0B1E3B")}Red Flags</div>'
        f'<span class="lg-section-count">{len(analysis.red_flags)} detected</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not analysis.red_flags:
        st.info("No major red flags were detected in this agreement.")
    else:
        flt_col, srch_col = st.columns([0.52, 0.48], vertical_alignment="center")
        with flt_col:
            sev_filter = st.radio(
                "Severity filter",
                options=["All", "High", "Medium", "Low"],
                horizontal=True,
                key="severity_filter",
                label_visibility="collapsed",
            )
        with srch_col:
            keyword = st.text_input(
                "Filter clauses",
                placeholder="Search clauses (e.g. deposit, notice, repair)...",
                label_visibility="collapsed",
                key="flag_search",
            ).strip().lower()

        visible_flags = [
            f
            for f in analysis.red_flags
            if (sev_filter == "All" or f.severity == sev_filter)
            and (
                not keyword
                or keyword in f.title.lower()
                or keyword in f.category.lower()
                or keyword in f.clause_excerpt.lower()
                or keyword in f.explanation.lower()
            )
        ]

        if not visible_flags:
            st.caption("No clauses match the current filter.")
        for flag in visible_flags:
            sev_cls = f"lg-flag-{flag.severity.lower()}"
            st.markdown(
                f'<div class="lg-flag-card {sev_cls}">'
                f'<div class="lg-flag-top">{_risk_pill_html(flag.severity)}<span class="lg-pill lg-pill-cat">{_esc(flag.category)}</span></div>'
                f'<div class="lg-flag-title">{_format_rich_text(flag.title)}</div>'
                f'<div class="lg-quote">“{_esc(flag.clause_excerpt)}”</div>'
                f'<p class="lg-flag-exp">{_format_rich_text(flag.explanation)}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # Additional Terms & Missing Protections
    if kt.additional_terms or analysis.missing_protections:
        with st.expander(
            "Additional Terms & Missing Protections",
            expanded=False,
            icon=":material/list_alt:",
        ):
            if kt.additional_terms:
                rows = "".join(
                    f"<tr><td>{_format_rich_text(t.label)}</td><td>{_format_rich_text(t.value)}</td></tr>"
                    for t in kt.additional_terms
                )
                st.markdown(
                    f'<div class="lg-table-wrap"><table class="lg-table"><tbody>{rows}</tbody></table></div>',
                    unsafe_allow_html=True,
                )
            if analysis.missing_protections:
                st.markdown(
                    f'<div class="lg-panel-label" style="margin-top:0.5rem;">{_icon("alert_triangle", 12, "#92400E")}Missing Standard Protections</div>',
                    unsafe_allow_html=True,
                )
                for item in analysis.missing_protections:
                    st.markdown(
                        f'<div class="lg-missing-card">{_format_rich_text(item)}</div>',
                        unsafe_allow_html=True,
                    )

    # 4. Negotiation Checklist with Select All / Clear All + Live Copyable Message
    doc_sig = st.session_state["doc_signature"] or "active"
    neg_count = len(analysis.suggested_negotiations)

    # Handle bulk select/clear before checkboxes render
    if st.session_state.pop("_neg_bulk_select_all", False):
        for idx in range(neg_count):
            st.session_state[f"neg_chk_{doc_sig}_{idx}"] = True
    if st.session_state.pop("_neg_bulk_clear_all", False):
        for idx in range(neg_count):
            st.session_state[f"neg_chk_{doc_sig}_{idx}"] = False

    st.markdown(
        f'<div class="lg-section-head-row">'
        f'<div class="lg-section-title">{_icon("check_square", 15, "#0B1E3B")}Negotiation Checklist</div>'
        f'<span class="lg-section-count">{neg_count} items</span>'
        f'</div>'
        f'<div class="lg-section-sub">Select the edits you want to request, then copy the formatted message below for WhatsApp or email.</div>',
        unsafe_allow_html=True,
    )

    if not analysis.suggested_negotiations:
        st.caption("No urgent negotiation items identified.")
    else:
        act_all, act_none, act_spacer = st.columns([0.19, 0.19, 0.62], vertical_alignment="center")
        with act_all:
            if st.button("Select All", key="btn_sel_all", use_container_width=True):
                st.session_state["_neg_bulk_select_all"] = True
                st.rerun()
        with act_none:
            if st.button("Clear All", key="btn_clr_all", use_container_width=True):
                st.session_state["_neg_bulk_clear_all"] = True
                st.rerun()

        checked_items = []
        for idx, neg in enumerate(analysis.suggested_negotiations):
            chk_key = f"neg_chk_{doc_sig}_{idx}"
            if chk_key not in st.session_state:
                st.session_state[chk_key] = True
            with st.container(border=True):
                checked = st.checkbox(
                    f"{neg.topic}  —  {neg.priority} priority",
                    key=chk_key,
                )
                st.markdown(
                    f'<div class="lg-neg-body">'
                    f'<div><div class="lg-neg-col-label">Question to Ask</div><div class="lg-neg-col-text">{_format_rich_text(neg.question_to_ask)}</div></div>'
                    f'<div><div class="lg-neg-col-label">Suggested Edit</div><div class="lg-neg-col-text">{_format_rich_text(neg.proposed_edit)}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            if checked:
                checked_items.append(neg)

        message_text = _build_landlord_message(analysis, checked_items, output_language)
        st.markdown(
            f'<div class="lg-section-head-row" style="margin-top:0.95rem;">'
            f'<div class="lg-panel-label" style="margin:0;">{_icon("message_square", 12, "#0B1E3B")}Copy Message for Landlord / Client</div>'
            f'<span class="lg-pill lg-pill-navy">{len(checked_items)} of {neg_count} selected</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.code(message_text, language="text")

    # 5. Follow-up Q&A (FR-6)
    with st.expander(
        "Ask a Follow-up Question",
        expanded=bool(st.session_state["chat_history"]),
        icon=":material/chat:",
    ):
        st.caption(
            f"Answers are grounded strictly in {doc.filename} for this session ({output_language})."
        )
        if output_language == LANGUAGE_ROMAN_URDU:
            starters = [
                "Kya Security Deposit refundable hai?",
                "Jaldi chhorne par kya penalty hai?",
                "Major repair kaun dega?",
            ]
        else:
            starters = [
                "Is the deposit fully refundable?",
                "What if I exit early?",
                "Who pays for major repairs?",
            ]

        scols = st.columns(len(starters))
        for idx, (col, q_text) in enumerate(zip(scols, starters)):
            with col:
                if st.button(q_text, key=f"starter_{idx}", use_container_width=True):
                    st.session_state["pending_question"] = q_text
                    st.rerun()

        for msg in st.session_state["chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        typed_q = st.chat_input("Ask about a specific clause...")
        active_question = typed_q or st.session_state.pop("pending_question", None)

        if active_question:
            st.session_state["chat_history"].append({"role": "user", "content": active_question})
            with st.chat_message("user"):
                st.markdown(active_question)
            with st.chat_message("assistant"):
                with st.spinner("Checking contract..."):
                    try:
                        answer = ask_followup_question(
                            doc=doc,
                            analysis=analysis,
                            question=active_question,
                            chat_history=st.session_state["chat_history"][:-1],
                            output_language=output_language,
                        )
                        st.markdown(answer)
                        st.session_state["chat_history"].append(
                            {"role": "assistant", "content": answer}
                        )
                    except AnalysisError as exc:
                        err_msg = str(exc)
                        st.error(err_msg)
                        st.session_state["chat_history"].append(
                            {"role": "assistant", "content": err_msg}
                        )


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
def main() -> None:
    _init_session_state()
    api_key_ready = get_gemini_api_key() is not None

    _render_sidebar(api_key_ready)
    selected_language = _render_header()

    # 30% Setup / 70% Results Workspace
    setup_col, main_col = st.columns([0.3, 0.7], gap="large")

    with setup_col:
        with st.container(border=True):
            st.markdown(
                f'<div class="lg-panel-label">{_icon("upload", 12, "#0B1E3B")}Upload Agreement</div>',
                unsafe_allow_html=True,
            )
            uploaded_file = st.file_uploader(
                "PDF, PNG, JPG — max 10 MB",
                type=list(ALLOWED_EXTENSIONS),
                key=f"contract_uploader_{st.session_state['uploader_key']}",
                help=f"Accepted formats: PDF, PNG, JPG, JPEG (up to {MAX_UPLOAD_MB} MB).",
            )

            active_doc: Optional[ProcessedDocument] = None
            if uploaded_file is not None:
                raw_bytes = uploaded_file.getvalue()
                sig = f"upload:{uploaded_file.name}:{len(raw_bytes)}"
                if st.session_state["doc_signature"] != sig:
                    _reset_analysis_state(clear_demo=False)
                    st.session_state["demo_sample_name"] = None
                    st.session_state["demo_sample_bytes"] = None
                    try:
                        st.session_state["processed_doc"] = process_uploaded_file(
                            uploaded_file.name, raw_bytes
                        )
                        st.session_state["doc_signature"] = sig
                    except DocumentProcessingError as exc:
                        st.error(str(exc))
                active_doc = st.session_state["processed_doc"]
            elif st.session_state["demo_sample_name"] and st.session_state["demo_sample_bytes"]:
                demo_name = st.session_state["demo_sample_name"]
                demo_bytes = st.session_state["demo_sample_bytes"]
                sig = f"demo:{demo_name}:{len(demo_bytes)}"
                if st.session_state["doc_signature"] != sig:
                    try:
                        st.session_state["processed_doc"] = process_uploaded_file(
                            demo_name, demo_bytes
                        )
                        st.session_state["doc_signature"] = sig
                    except DocumentProcessingError as exc:
                        st.error(str(exc))
                active_doc = st.session_state["processed_doc"]
            else:
                active_doc = st.session_state["processed_doc"]

            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
            analyze_clicked = st.button(
                "Analyze Contract",
                type="primary",
                icon=":material/search:",
                use_container_width=True,
            )
            st.markdown(
                f'<div class="lg-quiet-note">{_icon("lock", 12, "#6B7280")}<span>Files stay in memory and are never saved.</span></div>',
                unsafe_allow_html=True,
            )

            if active_doc is not None:
                st.markdown(
                    f'<div class="lg-file-card">'
                    f'<div class="lg-file-head">{_icon("file_text", 13, "#0B1E3B")}<div class="lg-file-name">{_esc(active_doc.filename)}</div></div>'
                    f'<div class="lg-file-meta">{_esc(active_doc.size_label)} · {active_doc.page_count} page(s)</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if active_doc.pil_image is not None:
                    st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
                    st.image(active_doc.pil_image, use_container_width=True)
                if active_doc.source_kind == "pdf_scanned":
                    st.caption("Scanned PDF detected — will read via Gemini vision.")
                st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
                if st.button("Clear File", icon=":material/close:", use_container_width=True):
                    _reset_analysis_state(clear_demo=True)
                    st.rerun()

    # Main Workspace (70%)
    with main_col:
        if analyze_clicked:
            if active_doc is None:
                st.warning("Upload a contract file first, or load a sample agreement.")
            elif not api_key_ready:
                st.error(
                    "GEMINI_API_KEY is missing. Add it to .env or Streamlit Secrets and restart."
                )
            else:
                with st.spinner(f"Analyzing {active_doc.filename} in {selected_language}..."):
                    try:
                        analysis, elapsed = analyze_contract(active_doc, selected_language)
                        st.session_state["analysis"] = analysis
                        st.session_state["analysis_language"] = selected_language
                        st.session_state["elapsed_seconds"] = elapsed
                        st.session_state["chat_history"] = []
                        st.toast(f"Review complete in {elapsed:.1f}s")
                    except AnalysisError as exc:
                        st.error(str(exc))

        has_analysis = st.session_state["analysis"] is not None and active_doc is not None
        _render_stepper(has_doc=active_doc is not None, has_analysis=has_analysis)

        if has_analysis:
            _render_results(
                doc=active_doc,
                analysis=st.session_state["analysis"],
                output_language=st.session_state["analysis_language"],
                elapsed_seconds=st.session_state["elapsed_seconds"],
            )
        elif active_doc is not None:
            _render_ready_state(active_doc)
        else:
            _render_empty_state()

    # Footer Action Row
    st.markdown('<div class="lg-footer-rule"></div>', unsafe_allow_html=True)
    if st.session_state["analysis"] is not None and active_doc is not None:
        analysis_obj = st.session_state["analysis"]
        out_lang = st.session_state["analysis_language"]
        elapsed_s = st.session_state["elapsed_seconds"]
        stem = _safe_filename_stem(active_doc.filename)

        md_report = generate_markdown_report(analysis_obj, active_doc.filename, out_lang, elapsed_s)
        txt_report = generate_text_report(analysis_obj, active_doc.filename, out_lang, elapsed_s)

        f_dl_md, f_dl_txt, f_disc = st.columns([0.23, 0.14, 0.63], vertical_alignment="center")
        with f_dl_md:
            st.download_button(
                label="Download Report (.md)",
                data=md_report,
                file_name=f"LeaseGuard_Report_{stem}.md",
                mime="text/markdown",
                icon=":material/download:",
                use_container_width=True,
            )
        with f_dl_txt:
            st.download_button(
                label="Export (.txt)",
                data=txt_report,
                file_name=f"LeaseGuard_Report_{stem}.txt",
                mime="text/plain",
                icon=":material/description:",
                use_container_width=True,
            )
        with f_disc:
            st.markdown(
                f'<div class="lg-disclaimer-muted">{_icon("scale", 13, "#6B7280")}<span>{_esc(LEGAL_DISCLAIMER)}</span></div>',
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            f'<div class="lg-disclaimer-muted">{_icon("scale", 13, "#6B7280")}<span>{_esc(LEGAL_DISCLAIMER)}</span></div>',
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
