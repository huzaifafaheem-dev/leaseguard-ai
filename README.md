# 🛡️ LeaseGuard AI

**Smart Rent Agreement & Contract Risk Analyzer (v1.0 MVP)**
Built for the **Pak Angels Generative & Agentic AI Mid-Hackathon**.

> **Legal Disclaimer:** LeaseGuard AI provides AI-assisted informational guidance only and does not constitute formal legal advice.

---

## Overview

In Pakistan, tenants (university students, young professionals, families) and freelancers regularly sign standard stamp-paper rent agreements or service contracts without fully understanding dense legal jargon. **LeaseGuard AI** transforms uploaded PDFs or phone photos of agreements into clear, plain-language insights in **English** or **Roman Urdu** — highlighting risky or missing clauses and generating a concrete negotiation checklist within seconds.

---

## Features (PRD v1.0 Traceability)

| ID | Feature | Implementation | Priority |
| --- | --- | --- | --- |
| **FR-1** | File Upload | `st.file_uploader` supporting `.pdf`, `.png`, `.jpg`, `.jpeg` up to **10 MB** (enforced in `.streamlit/config.toml` and `core/document_processor.py`). | Must Have |
| **FR-2** | Document Processing | Text-based PDFs parsed in-memory via `pypdf`; image uploads processed via `Pillow` + Gemini multimodal vision (EXIF auto-rotation included). Scanned PDFs automatically fall back to Gemini multimodal PDF reading. | Must Have |
| **FR-3** | Language Control | User toggle between **English** and **Roman Urdu** (Latin alphabet, no Nastaliq script) prior to running analysis. | Must Have |
| **FR-4** | Risk Analysis Engine | Calls `gemini-3.5-flash-lite` (PRD originally listed `gemini-2.5-flash`, which Google retired for new API keys; configurable via `GEMINI_MODEL`) with Pydantic structured JSON output to return: **(1) Key Terms**, **(2) Red Flags**, **(3) Missing Protections & Suggested Negotiations**, and **(4) Disclaimer**. | Must Have |
| **FR-5** | Report Export | One-click `st.download_button` for both **Markdown (`.md`)** and **Plain Text (`.txt`)** reports including the mandatory disclaimer. | Must Have |
| **FR-6** | Follow-up Q&A Chat | Session-scoped `st.chat_message` / `st.chat_input` grounded strictly in the uploaded contract in the selected language, with starter prompts. | Should Have |
| **FR-7** | Risk Severity Badge | Color-coded **High**, **Medium**, and **Low** risk badges with severity filtering and summary counts. | Nice to Have |

**Privacy & Security:**
- API keys are loaded strictly from `.env` (local) or Streamlit Secrets (cloud) — never committed to GitHub.
- Uploaded contracts are processed **strictly in memory** via `BytesIO` and never written to disk.

---

## Tech Stack

- **Python**
- **Streamlit** (`streamlit`)
- **Google Gemini API** (`gemini-3.5-flash-lite` via `google-genai`; configurable with `GEMINI_MODEL`)
- **pypdf** (text extraction from PDFs)
- **Pillow** (in-memory image handling & EXIF orientation)
- **python-dotenv** (local `.env` loading)
- **Pydantic** (strict structured output schema)

---

## Project Structure

```text
LeaseGuardAI/
├── app.py                        # Streamlit UI & session orchestration
├── core/
│   ├── __init__.py
│   ├── config.py                 # Constants, disclaimer, secure API key loader
│   ├── document_processor.py     # In-memory PDF/image validation & preprocessing
│   ├── analyzer.py               # Gemini 2.5 Flash risk analyzer & follow-up Q&A
│   └── report_exporter.py        # Markdown (.md) & Plain Text (.txt) report builder
├── samples/
│   ├── sample_rent_agreement.txt # Demo Pakistani rent agreement with risky clauses
│   ├── sample_freelance_contract.txt # Demo freelance contract with risky clauses
│   └── generate_samples.py       # Pure-Python script to create demo .pdf files
├── .streamlit/
│   └── config.toml               # Theme & 10 MB upload cap
├── .env.example                  # Template for local GEMINI_API_KEY
├── .gitignore                    # Protects .env & .streamlit/secrets.toml
├── requirements.txt
└── README.md
```

---

## Local Setup

1. **Clone or open the project folder:**
   ```bash
   cd LeaseGuardAI
   ```

2. **Create a virtual environment & install dependencies:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key:**
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Open `.env` and set your key:
     ```env
     GEMINI_API_KEY=your_actual_gemini_api_key
     ```

4. **(Optional) Generate sample PDFs for upload testing:**
   ```bash
   python samples/generate_samples.py
   ```
   *(The sidebar's **Quick Demo Samples** buttons also work out of the box even before running this script.)*

5. **Run the app:**
   ```bash
   streamlit run app.py
   ```

---

## Deploy to Streamlit Community Cloud

1. Push this repository to **GitHub** (verify `.env` and `.streamlit/secrets.toml` are NOT committed — `.gitignore` protects both).
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your GitHub repo, branch (`main`), and main file path: `app.py`.
4. Open **Advanced settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key"
   ```
5. Click **Deploy!**

### Alternative: Hugging Face Spaces
Create a new Space with SDK **Streamlit**, push the repository files, and add `GEMINI_API_KEY` under **Settings → Variables and secrets**.

---

## Future Roadmap (v2.0)
- Interactive RAG-based Follow-up Q&A for very large multi-document contracts.
- Side-by-side comparison of two contract versions (before vs. after negotiation).
- Native Urdu (Nastaliq) script output and voice summary playback.
