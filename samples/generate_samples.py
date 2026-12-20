"""Pure-Python generator for crisp demo PDF contracts in samples/.

Run:
    python samples/generate_samples.py

Generates:
    samples/sample_rent_agreement.pdf
    samples/sample_freelance_contract.pdf
"""

from __future__ import annotations

import textwrap
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent


def _escape_pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_bytes(text: str, lines_per_page: int = 46, wrap_width: int = 86) -> bytes:
    """Create a valid multi-page Helvetica PDF using standard PDF 1.4 objects."""
    # Normalize unicode punctuation to ASCII for standard Type1 Helvetica
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)

    wrapped_lines: list[str] = []
    for raw_line in text.splitlines():
        if not raw_line.strip():
            wrapped_lines.append("")
        else:
            wrapped_lines.extend(textwrap.wrap(raw_line, width=wrap_width) or [""])

    pages_lines = [
        wrapped_lines[i : i + lines_per_page]
        for i in range(0, max(1, len(wrapped_lines)), lines_per_page)
    ]

    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_obj(b"")  # placeholder
    pages_id = add_obj(b"")  # placeholder
    font_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    page_ids: list[int] = []
    for page_lines in pages_lines:
        stream_cmds = [
            "BT",
            "/F1 10 Tf",
            "50 752 Td",
            "14 TL",
        ]
        for idx, line in enumerate(page_lines):
            escaped = _escape_pdf_text(line)
            if idx == 0:
                stream_cmds.append(f"({escaped}) Tj")
            else:
                stream_cmds.append(f"T* ({escaped}) Tj")
        stream_cmds.append("ET")
        stream_data = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        content_id = add_obj(
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
            + stream_data
            + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    objects[pages_id - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    )

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj_num, obj_body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{obj_num} 0 obj\n".encode("ascii"))
        out.extend(obj_body)
        out.extend(b"\nendobj\n")

    xref_start = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_start}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def main() -> None:
    pairs = [
        ("sample_rent_agreement.txt", "sample_rent_agreement.pdf"),
        ("sample_freelance_contract.txt", "sample_freelance_contract.pdf"),
    ]
    for txt_name, pdf_name in pairs:
        txt_path = SAMPLES_DIR / txt_name
        pdf_path = SAMPLES_DIR / pdf_name
        if txt_path.exists():
            content = txt_path.read_text(encoding="utf-8")
            pdf_path.write_bytes(_build_pdf_bytes(content))
            print(f"Generated {pdf_path.name} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
