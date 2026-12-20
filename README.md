# LeaseGuard AI

**Smart Rent Agreement & Contract Risk Review (v1.0)**

LeaseGuard AI helps tenants (university students, young professionals, families) and freelancers understand dense rent agreements, hostel contracts, NDAs, and service agreements before signing. Upload a PDF or a phone photo of a stamp-paper agreement to get plain-language key terms, risk-rated red flags, and a ready-to-send negotiation checklist in **English** or **Roman Urdu**.

> **Legal Disclaimer:** LeaseGuard AI provides AI-assisted informational guidance only and does not constitute formal legal advice.

---

## Key Features

- **In-Memory Document Upload (`FR-1`, `FR-2`):** Supports `.pdf`, `.png`, `.jpg`, and `.jpeg` up to **10 MB**. Text-based PDFs are parsed via `pypdf`; scanned PDFs and phone photos are processed directly with Gemini multimodal vision (`Pillow` with EXIF auto-rotation). Files stay strictly in memory and are never saved to disk.
- **English & Roman Urdu Output (`FR-3`):** Toggle between plain **English** and natural **Roman Urdu** (Latin alphabet with bold English legal terms like **Security Deposit**, **Notice Period**, and **Rent**).
- **Structured Risk Analysis (`FR-4`, `FR-7`):** Powered by Google Gemini (`gemini-3.5-flash-lite` by default; configurable via `GEMINI_MODEL`) with Pydantic structured JSON output:
  - **Key Terms Strip:** Monthly Rent/Fee, Security Deposit, Duration, and Notice Period.
  - **Overall Risk Banner:** Flat risk summary with a segmented `High / Medium / Low` distribution bar.
  - **Red Flags:** Filterable by severity (`All`, `High`, `Medium`, `Low`) and searchable by keyword, with exact quoted clauses and plain-language explanations.
  - **Additional Terms & Missing Protections:** Expandable table of extra commercial terms and missing standard safeguards.
- **Interactive Negotiation Checklist (`FR-4`):** Check/uncheck suggested edits (`Select All` / `Clear All`) to dynamically build a **Copy Message for Landlord / Client** ready for WhatsApp or email.
- **Follow-up Q&A (`FR-6`):** Session-scoped chat grounded strictly in the uploaded contract, with quick starter questions.
- **One-Click Report Export (`FR-5`):** Download the complete analysis as **Markdown (`.md`)** or **Plain Text (`.txt`)**, including the mandatory legal disclaimer.
- **Built-in Demo Samples:** Load a sample Pakistani residential rent agreement or freelance contract in one click.

---

## Tech Stack

- **UI:** Streamlit (`streamlit`)
- **AI Engine:** Google Gemini API (`google-genai`, `pydantic`)
- **Document & Image Processing:** `pypdf`, `Pillow`
- **Configuration:** `python-dotenv`

---

## Project Structure

```text
LeaseGuardAI/
├── app.py                              # Streamlit UI & session orchestration
├── core/
│   ├── __init__.py
│   ├── config.py                       # Constants, disclaimer, API key & model config
│   ├── document_processor.py           # In-memory PDF/image validation & preprocessing
│   ├── analyzer.py                     # Gemini risk analyzer & follow-up Q&A engine
│   └── report_exporter.py              # Markdown (.md) & Plain Text (.txt) exporters
├── assets/
│   ├── logo.png                        # Brand logo (256x256)
│   └── logo_icon.png                   # Rounded app & favicon icon (128x128)
├── samples/
│   ├── sample_rent_agreement.pdf       # Demo rent agreement with planted risky clauses
│   ├── sample_rent_agreement.txt
│   ├── sample_freelance_contract.pdf   # Demo freelance contract with planted risky clauses
│   ├── sample_freelance_contract.txt
│   └── generate_samples.py             # Pure-Python PDF sample generator
├── .streamlit/
│   └── config.toml                     # Theme & 10 MB upload cap
├── .env.example                        # Environment variable template
├── .gitignore                          # Excludes .env, .venv, and secrets
├── requirements.txt
└── README.md
```

---

## Local Setup

1. **Navigate to the project directory:**
   ```bash
   cd LeaseGuardAI
   ```

2. **Create a virtual environment and install dependencies:**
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
   - Add your key from [Google AI Studio](https://aistudio.google.com/apikey):
     ```env
     GEMINI_API_KEY=your_actual_gemini_api_key
     ```

4. **Run the application:**
   ```bash
   streamlit run app.py
   ```
   Open **http://localhost:8501** in your browser.

---

## Deploy to Streamlit Community Cloud

1. Push this repository to **GitHub** (`.gitignore` ensures `.env`, `.venv/`, and `.streamlit/secrets.toml` are never committed).
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your repository, branch (`main`), and main file path: `app.py`.
4. Under **Advanced settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key"
   ```
5. Click **Deploy**.

---

## Privacy & Security

- Uploaded contracts are processed **strictly in memory** (`BytesIO`) and are never written to disk or persisted on any server.
- API keys are loaded solely from `.env` (local) or Streamlit Secrets (cloud).
