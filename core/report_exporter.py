"""Export structured contract analysis as downloadable .md and .txt reports (FR-5)."""

from __future__ import annotations

from datetime import datetime

from core.analyzer import ContractAnalysis
from core.config import APP_NAME, LEGAL_DISCLAIMER


def _severity_marker(severity: str) -> str:
    return {"High": "[HIGH]", "Medium": "[MEDIUM]", "Low": "[LOW]"}.get(
        severity, f"[{severity.upper()}]"
    )


def generate_markdown_report(
    analysis: ContractAnalysis,
    filename: str,
    output_language: str,
    elapsed_seconds: float,
) -> str:
    """Format analysis as a shareable Markdown (.md) report including mandatory disclaimer."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    kt = analysis.key_terms

    high_count = sum(1 for r in analysis.red_flags if r.severity == "High")
    med_count = sum(1 for r in analysis.red_flags if r.severity == "Medium")
    low_count = sum(1 for r in analysis.red_flags if r.severity == "Low")

    lines: list[str] = [
        f"# {APP_NAME} — Contract Risk Analysis Report",
        "",
        f"> **Disclaimer:** {LEGAL_DISCLAIMER}",
        "",
        "## Document Info",
        f"- **File:** `{filename}`",
        f"- **Detected Type:** {analysis.document_type}",
        f"- **Overall Risk:** **{analysis.overall_risk_level}** ({high_count} High · {med_count} Medium · {low_count} Low)",
        f"- **Report Language:** {output_language}",
        f"- **Generated:** {timestamp} (analyzed in {elapsed_seconds:.1f}s)",
        "",
        "## Executive Summary",
        analysis.executive_summary,
        "",
        "## Key Terms",
        "| Term | Details |",
        "| --- | --- |",
        f"| **Rent / Fee** | {kt.rent_or_fee} |",
        f"| **Security Deposit** | {kt.deposit} |",
        f"| **Duration / Term** | {kt.duration} |",
        f"| **Notice Period** | {kt.notice_period} |",
    ]

    for extra in kt.additional_terms:
        lines.append(f"| **{extra.label}** | {extra.value} |")

    lines.extend(["", f"## Red Flags ({len(analysis.red_flags)})"])
    if not analysis.red_flags:
        lines.append("No major red flags were detected in this document.")
    else:
        for idx, flag in enumerate(analysis.red_flags, start=1):
            lines.extend(
                [
                    "",
                    f"### {idx}. {_severity_marker(flag.severity)} {flag.title}",
                    f"- **Category:** {flag.category}",
                    f"- **Clause Excerpt:** \"{flag.clause_excerpt}\"",
                    f"- **Why It Matters:** {flag.explanation}",
                ]
            )

    if analysis.missing_protections:
        lines.extend(["", "## Missing Protections"])
        for item in analysis.missing_protections:
            lines.append(f"- [ ] {item}")

    lines.extend(["", f"## Suggested Negotiations Checklist ({len(analysis.suggested_negotiations)})"])
    if not analysis.suggested_negotiations:
        lines.append("No urgent negotiation items identified.")
    else:
        for idx, neg in enumerate(analysis.suggested_negotiations, start=1):
            lines.extend(
                [
                    "",
                    f"- [ ] **{idx}. {_severity_marker(neg.priority)} {neg.topic}**",
                    f"  - **Ask:** {neg.question_to_ask}",
                    f"  - **Proposed Edit:** {neg.proposed_edit}",
                ]
            )

    lines.extend(
        [
            "",
            "---",
            f"**Legal Notice:** {LEGAL_DISCLAIMER}",
            "",
        ]
    )
    return "\n".join(lines)


def generate_text_report(
    analysis: ContractAnalysis,
    filename: str,
    output_language: str,
    elapsed_seconds: float,
) -> str:
    """Format analysis as a clean plain-text (.txt) report suitable for WhatsApp/email."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    kt = analysis.key_terms
    sep = "=" * 64
    sub = "-" * 64

    high_count = sum(1 for r in analysis.red_flags if r.severity == "High")
    med_count = sum(1 for r in analysis.red_flags if r.severity == "Medium")
    low_count = sum(1 for r in analysis.red_flags if r.severity == "Low")

    lines: list[str] = [
        sep,
        f"{APP_NAME.upper()} — CONTRACT RISK ANALYSIS REPORT",
        sep,
        f"DISCLAIMER: {LEGAL_DISCLAIMER}",
        sep,
        "",
        f"File:           {filename}",
        f"Detected Type:  {analysis.document_type}",
        f"Overall Risk:   {analysis.overall_risk_level} ({high_count} High | {med_count} Medium | {low_count} Low)",
        f"Language:       {output_language}",
        f"Generated:      {timestamp} (analyzed in {elapsed_seconds:.1f}s)",
        "",
        "EXECUTIVE SUMMARY",
        sub,
        analysis.executive_summary,
        "",
        "KEY TERMS",
        sub,
        f"- Rent / Fee:        {kt.rent_or_fee}",
        f"- Security Deposit:  {kt.deposit}",
        f"- Duration / Term:   {kt.duration}",
        f"- Notice Period:     {kt.notice_period}",
    ]

    for extra in kt.additional_terms:
        lines.append(f"- {extra.label}: {extra.value}")

    lines.extend(["", f"RED FLAGS ({len(analysis.red_flags)})", sub])
    if not analysis.red_flags:
        lines.append("No major red flags were detected in this document.")
    else:
        for idx, flag in enumerate(analysis.red_flags, start=1):
            lines.extend(
                [
                    f"{idx}. {_severity_marker(flag.severity)} {flag.title} ({flag.category})",
                    f"   Clause: \"{flag.clause_excerpt}\"",
                    f"   Why it matters: {flag.explanation}",
                    "",
                ]
            )

    if analysis.missing_protections:
        lines.extend(["MISSING PROTECTIONS", sub])
        for item in analysis.missing_protections:
            lines.append(f"[ ] {item}")
        lines.append("")

    lines.extend([f"SUGGESTED NEGOTIATIONS CHECKLIST ({len(analysis.suggested_negotiations)})", sub])
    if not analysis.suggested_negotiations:
        lines.append("No urgent negotiation items identified.")
    else:
        for idx, neg in enumerate(analysis.suggested_negotiations, start=1):
            lines.extend(
                [
                    f"[ ] {idx}. {_severity_marker(neg.priority)} {neg.topic}",
                    f"    Ask: {neg.question_to_ask}",
                    f"    Proposed Edit: {neg.proposed_edit}",
                    "",
                ]
            )

    lines.extend(
        [
            sep,
            f"LEGAL NOTICE: {LEGAL_DISCLAIMER}",
            sep,
            "",
        ]
    )
    return "\n".join(lines)
