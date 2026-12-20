"""In-memory document validation and preprocessing (FR-1, FR-2).

All uploaded documents are processed strictly in memory via BytesIO and are
never written to disk on the server, protecting user privacy.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from core.config import (
    ALLOWED_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    MAX_UPLOAD_MB,
    MIN_PDF_TEXT_CHARS,
)


class DocumentProcessingError(ValueError):
    """Raised when an uploaded file fails validation or cannot be parsed."""


@dataclass
class ProcessedDocument:
    """In-memory representation of an uploaded contract document."""

    filename: str
    file_extension: str
    mime_type: str
    size_bytes: int
    source_kind: str  # "pdf_text" | "pdf_scanned" | "image"
    page_count: int = 1
    extracted_text: str = ""
    raw_bytes: bytes = field(default=b"", repr=False)
    pil_image: Optional[Image.Image] = field(default=None, repr=False)
    processing_note: str = ""

    @property
    def size_label(self) -> str:
        """Human-readable file size."""
        if self.size_bytes < 1024:
            return f"{self.size_bytes} B"
        if self.size_bytes < 1024 * 1024:
            return f"{self.size_bytes / 1024:.1f} KB"
        return f"{self.size_bytes / (1024 * 1024):.2f} MB"


def _get_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower().strip()


def validate_upload(filename: str, size_bytes: int) -> str:
    """Validate file extension and 10 MB size cap (FR-1). Returns lowercase ext."""
    ext = _get_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(f".{e}" for e in ALLOWED_EXTENSIONS)
        raise DocumentProcessingError(
            f"Unsupported file format '.{ext or 'unknown'}'. "
            f"Please upload one of: {allowed_str}."
        )

    if size_bytes <= 0:
        raise DocumentProcessingError(
            "The uploaded file appears to be empty. Please upload a valid contract."
        )

    if size_bytes > MAX_UPLOAD_BYTES:
        actual_mb = size_bytes / (1024 * 1024)
        raise DocumentProcessingError(
            f"File size ({actual_mb:.1f} MB) exceeds the {MAX_UPLOAD_MB} MB limit. "
            "Please upload a smaller PDF or compressed image."
        )

    return ext


def _process_pdf_in_memory(filename: str, raw_bytes: bytes) -> ProcessedDocument:
    """Extract text from a text-based PDF using pypdf, strictly in memory."""
    try:
        reader = PdfReader(io.BytesIO(raw_bytes))
    except PdfReadError as exc:
        raise DocumentProcessingError(
            "Could not read this PDF file. It may be corrupted or not a valid PDF."
        ) from exc
    except Exception as exc:
        raise DocumentProcessingError(
            "Unexpected error while opening the PDF file. Please try re-uploading."
        ) from exc

    if reader.is_encrypted:
        # Attempt empty-password decrypt (common for restricted-copy PDFs)
        try:
            decrypt_result = reader.decrypt("")
            if decrypt_result == 0:
                raise DocumentProcessingError(
                    "This PDF is password-protected. Please remove the password "
                    "before uploading."
                )
        except DocumentProcessingError:
            raise
        except Exception as exc:
            raise DocumentProcessingError(
                "This PDF is encrypted and cannot be read. Please upload an unlocked copy."
            ) from exc

    page_count = len(reader.pages)
    if page_count == 0:
        raise DocumentProcessingError("This PDF has no pages.")

    page_texts: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        if text:
            page_texts.append(f"--- Page {idx} ---\n{text}")

    combined_text = "\n\n".join(page_texts).strip()
    meaningful_chars = len("".join(combined_text.split()))

    if meaningful_chars >= MIN_PDF_TEXT_CHARS:
        return ProcessedDocument(
            filename=filename,
            file_extension="pdf",
            mime_type="application/pdf",
            size_bytes=len(raw_bytes),
            source_kind="pdf_text",
            page_count=page_count,
            extracted_text=combined_text,
            raw_bytes=raw_bytes,
            processing_note=f"Text extracted from {page_count} page(s) via pypdf (in-memory).",
        )

    # Scanned / image-only PDF fallback: keep raw PDF bytes for Gemini multimodal reading
    return ProcessedDocument(
        filename=filename,
        file_extension="pdf",
        mime_type="application/pdf",
        size_bytes=len(raw_bytes),
        source_kind="pdf_scanned",
        page_count=page_count,
        extracted_text=combined_text,
        raw_bytes=raw_bytes,
        processing_note=(
            f"Scanned or image-based PDF detected ({page_count} page(s)). "
            "Using Gemini multimodal vision directly for reading."
        ),
    )


def _process_image_in_memory(
    filename: str, ext: str, raw_bytes: bytes
) -> ProcessedDocument:
    """Open and normalize an uploaded contract image via Pillow (in-memory)."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            # Honor mobile camera EXIF orientation so stamp-paper photos stay upright
            img = ImageOps.exif_transpose(img)
            # Convert palette/alpha images cleanly to RGB for vision reliability
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            else:
                img = img.copy()
    except UnidentifiedImageError as exc:
        raise DocumentProcessingError(
            "Could not read this image. Please upload a valid PNG, JPG, or JPEG photo."
        ) from exc
    except Exception as exc:
        raise DocumentProcessingError(
            "Unexpected error while processing the image. Please try another photo."
        ) from exc

    mime_map = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
    }
    width, height = img.size

    return ProcessedDocument(
        filename=filename,
        file_extension=ext,
        mime_type=mime_map.get(ext, "image/jpeg"),
        size_bytes=len(raw_bytes),
        source_kind="image",
        page_count=1,
        raw_bytes=raw_bytes,
        pil_image=img,
        processing_note=(
            f"Image ready ({width}×{height} px) for Gemini multimodal vision (in-memory)."
        ),
    )


def process_uploaded_file(filename: str, raw_bytes: bytes) -> ProcessedDocument:
    """Validate and prepare an uploaded contract file entirely in memory."""
    ext = validate_upload(filename, len(raw_bytes))
    if ext == "pdf":
        return _process_pdf_in_memory(filename, raw_bytes)
    return _process_image_in_memory(filename, ext, raw_bytes)
