"""
GrowthPilot AI — Document Processing Service
===============================================
Handles file uploads, text extraction from multiple document formats,
and integration with the RAG indexing pipeline.
"""

import csv
import io
import logging
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Tuple

from config.settings import settings

logger = logging.getLogger(__name__)

# Supported file extensions mapped to canonical type names
_EXTENSION_MAP = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".doc": "docx",
    ".txt": "txt",
    ".text": "txt",
    ".md": "txt",
    ".csv": "csv",
}


class DocumentService:
    """Extracts text from uploaded documents in various formats."""

    # ──────────────────────────────────────────────────────────────────
    # Text extraction — PDF
    # ──────────────────────────────────────────────────────────────────

    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract all text from a PDF file using PyPDF2.

        Args:
            file_path: Absolute or relative path to the PDF file.

        Returns:
            The concatenated text of all pages, separated by newlines.
        """
        try:
            import PyPDF2

            text_parts: list[str] = []
            with open(file_path, "rb") as fh:
                reader = PyPDF2.PdfReader(fh)
                for page_num, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text.strip())
                    else:
                        logger.debug(
                            "Page %d of %s yielded no text.", page_num, file_path
                        )

            full_text = "\n\n".join(text_parts)
            logger.info(
                "Extracted %d characters from PDF: %s",
                len(full_text),
                file_path,
            )
            return full_text

        except Exception as exc:
            logger.error("PDF extraction failed for %s: %s", file_path, exc)
            return ""

    # ──────────────────────────────────────────────────────────────────
    # Text extraction — DOCX
    # ──────────────────────────────────────────────────────────────────

    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from a Microsoft Word (.docx) file.

        Args:
            file_path: Path to the .docx file.

        Returns:
            All paragraph text concatenated with newlines.
        """
        try:
            from docx import Document as DocxDocument

            doc = DocxDocument(file_path)
            paragraphs: list[str] = []

            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)

            # Also pull text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        paragraphs.append(row_text)

            full_text = "\n\n".join(paragraphs)
            logger.info(
                "Extracted %d characters from DOCX: %s",
                len(full_text),
                file_path,
            )
            return full_text

        except Exception as exc:
            logger.error("DOCX extraction failed for %s: %s", file_path, exc)
            return ""

    # ──────────────────────────────────────────────────────────────────
    # Text extraction — Plain text
    # ──────────────────────────────────────────────────────────────────

    def extract_text_from_txt(self, file_path: str) -> str:
        """Read a plain text / Markdown file.

        Attempts UTF-8 first, then falls back to latin-1 for
        compatibility with legacy files.

        Args:
            file_path: Path to the text file.

        Returns:
            The raw file contents.
        """
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                with open(file_path, "r", encoding=encoding) as fh:
                    content = fh.read()
                logger.info(
                    "Read %d characters from TXT (%s encoding): %s",
                    len(content),
                    encoding,
                    file_path,
                )
                return content
            except UnicodeDecodeError:
                continue
            except Exception as exc:
                logger.error("TXT read failed for %s: %s", file_path, exc)
                return ""

        logger.error("Could not decode %s with any supported encoding.", file_path)
        return ""

    # ──────────────────────────────────────────────────────────────────
    # Text extraction — CSV
    # ──────────────────────────────────────────────────────────────────

    def extract_text_from_csv(self, file_path: str) -> str:
        """Convert a CSV file to human-readable text using pandas.

        The output includes column headers and each row formatted as a
        labelled record, making it suitable for downstream NLP and RAG
        indexing.

        Args:
            file_path: Path to the CSV file.

        Returns:
            A readable text representation of the CSV data.
        """
        try:
            import pandas as pd

            df = pd.read_csv(file_path)

            if df.empty:
                logger.warning("CSV file is empty: %s", file_path)
                return ""

            lines: list[str] = []

            # Header summary
            lines.append(f"CSV Data Summary — {len(df)} rows, {len(df.columns)} columns")
            lines.append(f"Columns: {', '.join(df.columns.tolist())}")
            lines.append("")

            # Statistical overview for numeric columns
            numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
            if numeric_cols:
                lines.append("Numeric Summary:")
                desc = df[numeric_cols].describe().round(2)
                lines.append(desc.to_string())
                lines.append("")

            # Row-level data (cap at 500 rows to avoid excessive output)
            max_rows = min(len(df), 500)
            lines.append(f"Row Data (showing {max_rows} of {len(df)}):")
            lines.append("")
            for idx, row in df.head(max_rows).iterrows():
                record_parts = [
                    f"  {col}: {val}" for col, val in row.items() if pd.notna(val)
                ]
                lines.append(f"Record {idx + 1}:")
                lines.extend(record_parts)
                lines.append("")

            full_text = "\n".join(lines)
            logger.info(
                "Extracted %d characters from CSV: %s",
                len(full_text),
                file_path,
            )
            return full_text

        except Exception as exc:
            logger.error("CSV extraction failed for %s: %s", file_path, exc)
            return ""

    # ──────────────────────────────────────────────────────────────────
    # Unified dispatcher
    # ──────────────────────────────────────────────────────────────────

    def process_upload(self, file_path: str, file_type: str) -> str:
        """Route to the correct text extractor based on file type.

        Args:
            file_path: Path to the file on disk.
            file_type: One of ``'pdf'``, ``'docx'``, ``'txt'``, ``'csv'``.

        Returns:
            Extracted text or an empty string on failure.

        Raises:
            ValueError: If *file_type* is not supported.
        """
        file_type = file_type.lower().strip()

        extractors = {
            "pdf": self.extract_text_from_pdf,
            "docx": self.extract_text_from_docx,
            "doc": self.extract_text_from_docx,
            "txt": self.extract_text_from_txt,
            "text": self.extract_text_from_txt,
            "md": self.extract_text_from_txt,
            "csv": self.extract_text_from_csv,
        }

        extractor = extractors.get(file_type)
        if extractor is None:
            raise ValueError(
                f"Unsupported file type: '{file_type}'. "
                f"Supported: {', '.join(sorted(extractors.keys()))}"
            )

        return extractor(file_path)

    # ──────────────────────────────────────────────────────────────────
    # File saving
    # ──────────────────────────────────────────────────────────────────

    async def save_uploaded_file(
        self,
        upload_file,
        user_id: int,
    ) -> Tuple[str, str]:
        """Save a FastAPI ``UploadFile`` to the server's upload directory.

        Files are stored under ``uploads/<user_id>/`` with a UUID prefix
        to avoid name collisions.

        Args:
            upload_file: A ``starlette.datastructures.UploadFile`` instance.
            user_id:     The ID of the uploading user.

        Returns:
            A tuple of ``(file_path, file_type)`` where *file_path* is the
            absolute path to the saved file and *file_type* is the
            canonical type string (``'pdf'``, ``'docx'``, etc.).

        Raises:
            ValueError: If the file extension is not supported.
        """
        original_name = upload_file.filename or "unnamed"
        ext = Path(original_name).suffix.lower()

        file_type = _EXTENSION_MAP.get(ext)
        if file_type is None:
            raise ValueError(
                f"Unsupported file extension: '{ext}'. "
                f"Supported: {', '.join(sorted(_EXTENSION_MAP.keys()))}"
            )

        # Build destination path
        user_dir = settings.upload_path / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)

        safe_name = f"{uuid.uuid4().hex[:12]}_{original_name}"
        dest_path = user_dir / safe_name

        # Stream the file to disk
        try:
            content = await upload_file.read()
            with open(dest_path, "wb") as fh:
                fh.write(content)

            file_size = os.path.getsize(dest_path)
            logger.info(
                "Saved upload %s (%d bytes) → %s",
                original_name,
                file_size,
                dest_path,
            )
        except Exception as exc:
            logger.error("Failed to save upload %s: %s", original_name, exc)
            raise

        return str(dest_path), file_type


# ── Module-level singleton ──────────────────────────────────────────
document_service = DocumentService()
