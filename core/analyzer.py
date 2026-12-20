"""Google Gemini (gemini-2.5-flash) contract risk analysis & Q&A engine (FR-3, FR-4, FR-6, FR-7)."""

from __future__ import annotations

import json
import time
from typing import Any, Literal, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from core.config import (
    LANGUAGE_ROMAN_URDU,
    LEGAL_DISCLAIMER,
    MODEL_NAME,
    get_gemini_api_key,
)
from core.document_processor import ProcessedDocument


class AnalysisError(RuntimeError):
    """Raised when the Gemini analysis or Q&A call fails gracefully."""


SeverityLevel = Literal["High", "Medium", "Low"]


class AdditionalTerm(BaseModel):
    label: str = Field(
        description="Short label, e.g., Annual Rent Increase, Maintenance & Repairs, Payment Terms, IP Ownership."
    )
    value: str = Field(
        description="Plain-language summary of what the contract states, or 'Not specified' if absent."
    )


class KeyTerms(BaseModel):
    rent_or_fee: str = Field(
        description="Monthly rent (with currency) or total contract fee/rate. State 'Not specified' if missing."
    )
    deposit: str = Field(
        description="Security deposit amount and whether it is explicitly refundable or non-refundable. State 'Not specified' if missing."
    )
    duration: str = Field(
        description="Lease/contract duration, start/end dates if stated, and renewal/lock-in terms."
    )
    notice_period: str = Field(
        description="Notice period required from either side to terminate or vacate. Flag if unequal or missing."
    )
    additional_terms: list[AdditionalTerm] = Field(
        default_factory=list,
        description="2 to 5 other important commercial terms found (e.g., annual rent increase cap, major repairs, utilities, IP rights, payment delays, late fees).",
    )


class RedFlag(BaseModel):
    title: str = Field(description="Concise headline of the risky or unfair clause.")
    severity: SeverityLevel = Field(
        description="Risk severity: 'High' for severe financial/legal/eviction/IP traps, 'Medium' for one-sided or vague terms, 'Low' for minor clarifications."
    )
    category: str = Field(
        description="Short category label, e.g., Deposit, Eviction, Maintenance, Rent Increase, Payment, IP Ownership, Scope Creep, Termination, Liability."
    )
    clause_excerpt: str = Field(
        description="Short verbatim quote (or faithful summary) of the risky clause from the document, plus clause number if visible."
    )
    explanation: str = Field(
        description="Concise 2-sentence plain-language explanation of why this hurts the tenant/freelancer and the real-world impact."
    )


class SuggestedNegotiation(BaseModel):
    priority: SeverityLevel = Field(
        description="Negotiation priority: 'High', 'Medium', or 'Low'."
    )
    topic: str = Field(description="Short topic, e.g., Refundable Security Deposit.")
    question_to_ask: str = Field(
        description="Polite, direct question the user can send to the landlord or client via WhatsApp/email."
    )
    proposed_edit: str = Field(
        description="Concrete, fairer replacement wording or specific protection to request before signing."
    )


class ContractAnalysis(BaseModel):
    document_type: str = Field(
        description="Detected agreement type, e.g., Residential Rent Agreement, Hostel Room Agreement, Freelance Service Agreement, NDA."
    )
    overall_risk_level: SeverityLevel = Field(
        description="Overall risk rating based on severity and number of red flags."
    )
    executive_summary: str = Field(
        description="Concise 2-4 sentence summary understandable by a non-lawyer in under 60 seconds."
    )
    key_terms: KeyTerms
    red_flags: list[RedFlag] = Field(
        default_factory=list,
        description="All unfair, one-sided, hidden, or risky clauses detected in the contract. Ordered High -> Medium -> Low.",
    )
    missing_protections: list[str] = Field(
        default_factory=list,
        description="Important standard protective clauses missing from this agreement.",
    )
    suggested_negotiations: list[SuggestedNegotiation] = Field(
        default_factory=list,
        description="Actionable negotiation checklist items ordered by priority (High -> Medium -> Low).",
    )
    disclaimer: str = Field(
        default=LEGAL_DISCLAIMER,
        description=f"Must strictly equal: {LEGAL_DISCLAIMER}",
    )


def _language_instruction(output_language: str) -> str:
    if output_language == LANGUAGE_ROMAN_URDU:
        return (
            "LANGUAGE REQUIREMENT — ROMAN URDU:\n"
            "- Write ALL human-readable fields (executive_summary, key_terms values, additional_terms labels/values, "
            "red_flags title/explanation, missing_protections, suggested_negotiations topic/question_to_ask/proposed_edit) "
            "in clear, natural, everyday Pakistani Roman Urdu written strictly in the **Latin (English) alphabet**.\n"
            "- Keep key legal & contract terms in **bold English** inside Roman Urdu sentences so it reads naturally "
            "(for example: 'Is contract mein **Security Deposit** ki wapsi ka zikr nahi hai, aur **Notice Period** bohat sakht hai.' "
            "or '**Monthly Rent** har mahine ki 5 tareekh tak dena hoga.'). "
            "Examples of terms to keep in **bold English**: **Security Deposit**, **Notice Period**, **Rent**, **Monthly Rent**, "
            "**Duration**, **Lock-in Period**, **Maintenance**, **Late Fee**, **Eviction**, **Termination**, **IP Ownership**, "
            "**Scope Creep**, **Non-Compete**, **Liability**, **Refundable**, **Non-Refundable**.\n"
            "- DO NOT use Urdu Nastaliq/Arabic script anywhere.\n"
            "- Keep JSON enum values (`severity`, `overall_risk_level`, `priority`) EXACTLY as English: 'High', 'Medium', or 'Low'.\n"
            "- Keep exact numbers, currencies (e.g., PKR 45,000), dates, clause numbers, and short verbatim `clause_excerpt` quotes "
            "accurate to the original document.\n"
            f"- Keep `disclaimer` EXACTLY in English as: \"{LEGAL_DISCLAIMER}\""
        )

    return (
        "LANGUAGE REQUIREMENT — ENGLISH:\n"
        "- Write ALL human-readable fields in simple, accessible, non-legal plain English "
        "that a university student, family tenant, or freelancer can read in under 60 seconds.\n"
        "- Avoid heavy legalese; explain any legal term briefly if you reference it.\n"
        "- Keep exact numbers, currencies, dates, clause numbers, and verbatim `clause_excerpt` quotes accurate.\n"
        f"- Keep `disclaimer` EXACTLY as: \"{LEGAL_DISCLAIMER}\""
    )


def _build_analysis_prompt(doc: ProcessedDocument, output_language: str) -> str:
    base_instructions = f"""You are LeaseGuard AI, an expert contract & rent-agreement risk reviewer tailored for Pakistani tenants (students, families, young professionals) and freelancers.

Carefully analyze the provided contract document ({doc.filename}) from the perspective of the **weaker/signing party** (the tenant in a rent/hostel agreement, or the freelancer/contractor in a service agreement/NDA).

What to check thoroughly:
1. **Key Terms**: Rent/fee, Security deposit & exact refund conditions, Duration/lock-in/renewal, Notice period for BOTH parties, plus key extras (annual rent-increase cap, utility bills, major vs. minor repairs/plumbing, payment timelines, late fees, IP ownership, scope creep, confidentiality/non-compete).
2. **Red Flags (be thorough — aim for high recall!)**:
   - Non-refundable or vaguely refundable security deposits, arbitrary deductions, or no refund timeline.
   - Arbitrary, immediate, or unequal eviction/termination notice periods or landlord entry without notice.
   - Unfair maintenance/structural repair/major plumbing/electrical penalties pushed onto the tenant.
   - Uncapped or excessive annual rent increases, hidden fees, steep late-payment fines, or forfeiture penalties.
   - Subletting/guest/curfew/penalty traps in hostel/shared agreements.
   - Freelance traps: unlimited revisions / scope creep, IP ownership transfer before full payment, excessive non-compete, one-sided indemnification, delayed payment windows (e.g., Net-60/90 or "pay when paid"), kill-fee absence.
   - Any contradiction, blank/ambiguous field, or missing signature/witness/verification note.
3. **Missing Protections**: Standard protections NOT present in the contract (e.g., deposit return deadline in writing, repair responsibility split, utility bill handover meter reading, maximum annual rent hike cap, receipt requirement, written notice requirement, dispute resolution, kill fee / milestone payment protection).
4. **Suggested Negotiations**: Concrete, polite, ready-to-send questions and fairer clause rewrites ordered High -> Medium -> Low priority.
5. **Severity Classification**:
   - `High`: Serious financial loss, unfair eviction, non-refundable deposit, IP theft before payment, unlimited liability.
   - `Medium`: One-sided obligation, vague/missing deadline, unfair repair rule, steep hike/penalty.
   - `Low`: Minor ambiguity, administrative clarity, polite best-practice safeguard.

Note on document quality: If the document is a scanned photo or slightly blurry, carefully read every visible clause and explicitly flag any illegible/cut-off section as a Medium or Low risk so the user verifies the original paper. Do NOT fabricate clauses that are not in the document.

{_language_instruction(output_language)}
"""
    if doc.source_kind == "pdf_text":
        return f"{base_instructions}\n\n=== CONTRACT TEXT ===\n{doc.extracted_text}\n=== END CONTRACT TEXT ==="
    return base_instructions


def _build_document_contents(doc: ProcessedDocument, prompt: str) -> list[Any]:
    """Assemble multimodal Gemini contents without touching disk."""
    if doc.source_kind == "image" and doc.pil_image is not None:
        return [prompt, doc.pil_image]
    if doc.source_kind == "pdf_scanned" and doc.raw_bytes:
        return [
            prompt,
            types.Part.from_bytes(data=doc.raw_bytes, mime_type="application/pdf"),
        ]
    return [prompt]


def _severity_sort_key(level: str) -> int:
    return {"High": 0, "Medium": 1, "Low": 2}.get(level, 3)


def _create_client() -> genai.Client:
    api_key = get_gemini_api_key()
    if not api_key:
        raise AnalysisError(
            "GEMINI_API_KEY is not configured. Add it to your local `.env` file "
            "(or Streamlit Secrets when deployed) and restart the app."
        )
    return genai.Client(api_key=api_key)


def _friendly_api_error(exc: Exception) -> str:
    msg = str(exc)
    lower = msg.lower()
    if "api_key" in lower or "permission denied" in lower or "unauthenticated" in lower:
        return (
            "Invalid or unauthorized Gemini API key. Please double-check `GEMINI_API_KEY` "
            "in your `.env` file or Streamlit Secrets."
        )
    if "quota" in lower or "resource_exhausted" in lower or "429" in lower:
        return (
            "Gemini API rate limit or quota reached. Please wait a few seconds and try again."
        )
    if "not_found" in lower or "no longer available" in lower:
        return (
            f"The configured Gemini model (`{MODEL_NAME}`) is unavailable for this API key. "
            "Set `GEMINI_MODEL` in `.env` (for example `gemini-3.5-flash-lite`) and restart."
        )
    if "deadline" in lower or "timeout" in lower:
        return (
            "The analysis request timed out. Please retry, or try a clearer/smaller document."
        )
    return f"Unable to complete AI analysis right now: {msg}"


def analyze_contract(
    doc: ProcessedDocument, output_language: str
) -> tuple[ContractAnalysis, float]:
    """Call gemini-2.5-flash with structured JSON output (FR-4).

    Returns (ContractAnalysis, elapsed_seconds).
    """
    client = _create_client()
    prompt = _build_analysis_prompt(doc, output_language)
    contents = _build_document_contents(doc, prompt)

    start = time.perf_counter()
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ContractAnalysis,
                temperature=0.1,
            ),
        )
    except Exception as exc:
        raise AnalysisError(_friendly_api_error(exc)) from exc

    elapsed = time.perf_counter() - start

    parsed: Optional[ContractAnalysis] = getattr(response, "parsed", None)
    if parsed is None:
        raw_text = (getattr(response, "text", "") or "").strip()
        if not raw_text:
            raise AnalysisError(
                "Gemini returned an empty response. Please try again with a clearer file."
            )
        try:
            parsed = ContractAnalysis.model_validate_json(raw_text)
        except Exception as exc:
            raise AnalysisError(
                "Could not parse the structured AI response. Please retry the analysis."
            ) from exc

    # Guarantee exact required disclaimer and clean High -> Medium -> Low ordering
    parsed.disclaimer = LEGAL_DISCLAIMER
    parsed.red_flags.sort(key=lambda item: _severity_sort_key(item.severity))
    parsed.suggested_negotiations.sort(key=lambda item: _severity_sort_key(item.priority))

    return parsed, elapsed


def ask_followup_question(
    doc: ProcessedDocument,
    analysis: ContractAnalysis,
    question: str,
    chat_history: list[dict[str, str]],
    output_language: str,
) -> str:
    """Answer a session-scoped follow-up question grounded in the uploaded contract (FR-6)."""
    clean_question = question.strip()
    if not clean_question:
        raise AnalysisError("Please enter a question about your contract.")

    client = _create_client()

    lang_rule = (
        "Respond strictly in natural Pakistani Roman Urdu (Latin/English alphabet ONLY — no Urdu Nastaliq script). "
        "Keep legal terms like **Security Deposit**, **Notice Period**, **Rent**, **Maintenance**, **Termination**, "
        "and **IP Ownership** in **bold English** inside sentences."
        if output_language == LANGUAGE_ROMAN_URDU
        else "Respond in clear, simple, plain English."
    )

    recent_history = chat_history[-8:]  # Keep prompt fast and focused
    history_block = ""
    if recent_history:
        lines = []
        for turn in recent_history:
            role = "User" if turn.get("role") == "user" else "LeaseGuard AI"
            lines.append(f"{role}: {turn.get('content', '')}")
        history_block = "\n".join(lines)

    analysis_summary = json.dumps(
        analysis.model_dump(exclude={"disclaimer"}),
        ensure_ascii=False,
        indent=2,
    )

    prompt_parts = [
        "You are LeaseGuard AI, answering a follow-up question about the user's uploaded contract.",
        "RULES:",
        "- Ground EVERY answer strictly in the uploaded contract and the structured analysis below.",
        "- If a detail is NOT stated in the contract, clearly say it is not specified and suggest confirming it in writing.",
        "- Keep answers concise, practical, and easy to understand (short paragraphs or bullet points).",
        "- Do NOT give binding or formal legal advice.",
        f"- {lang_rule}",
        "",
        f"=== STRUCTURED ANALYSIS SUMMARY ===\n{analysis_summary}",
    ]

    if doc.source_kind == "pdf_text":
        prompt_parts.append(f"\n=== ORIGINAL CONTRACT TEXT ===\n{doc.extracted_text}")

    if history_block:
        prompt_parts.append(f"\n=== RECENT CONVERSATION ===\n{history_block}")

    prompt_parts.append(f"\n=== USER QUESTION ===\n{clean_question}")
    prompt = "\n".join(prompt_parts)

    contents = _build_document_contents(doc, prompt)

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(temperature=0.2),
        )
    except Exception as exc:
        raise AnalysisError(_friendly_api_error(exc)) from exc

    answer = (getattr(response, "text", "") or "").strip()
    if not answer:
        raise AnalysisError("No response received from Gemini. Please try asking again.")

    return answer
