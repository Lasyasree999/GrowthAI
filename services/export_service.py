"""
GrowthPilot AI — Export & Report Generation Service
=====================================================
Creates professional PDF reports, styled Excel workbooks, and CSV
exports for marketing data and analytics.
"""

import csv
import io
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.settings import settings

logger = logging.getLogger(__name__)


class ExportService:
    """Generates downloadable reports in PDF, Excel, and CSV formats."""

    # ──────────────────────────────────────────────────────────────────
    # PDF generation
    # ──────────────────────────────────────────────────────────────────

    def generate_pdf(
        self,
        title: str,
        content: Dict[str, Any],
        report_type: str = "marketing",
    ) -> str:
        """Create a professionally formatted PDF report.

        The PDF includes:
        * A branded title page with report type and generation date
        * A table of contents derived from section keys
        * Each section rendered with headers, paragraphs, bullet lists,
          and key-value tables as appropriate
        * Page numbers in the footer

        Args:
            title:       Report title (appears on the cover page).
            content:     Dict whose keys are section headings and values
                         are the section body (str, list, or dict).
            report_type: Label displayed on the cover, e.g.
                         ``'marketing'``, ``'analytics'``, ``'seo'``.

        Returns:
            Absolute path to the generated PDF file.
        """
        from fpdf import FPDF

        class GrowthPilotPDF(FPDF):
            """Custom PDF subclass with branded header/footer."""

            def header(self):
                self.set_font("Helvetica", "B", 10)
                self.set_text_color(100, 100, 100)
                self.cell(0, 8, f"GrowthPilot AI  |  {report_type.title()} Report", align="L")
                self.ln(4)
                # Thin rule
                self.set_draw_color(41, 128, 185)
                self.set_line_width(0.5)
                self.line(10, self.get_y(), self.w - 10, self.get_y())
                self.ln(6)

            def footer(self):
                self.set_y(-15)
                self.set_font("Helvetica", "I", 8)
                self.set_text_color(150, 150, 150)
                self.cell(
                    0,
                    10,
                    f"Page {self.page_no()}/{{nb}}  |  Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                    align="C",
                )

        pdf = GrowthPilotPDF(orientation="P", unit="mm", format="A4")
        pdf.alias_nb_pages()
        pdf.set_auto_page_break(auto=True, margin=20)

        # ── Cover page ──────────────────────────────────────────────
        pdf.add_page()
        pdf.ln(50)
        pdf.set_font("Helvetica", "B", 28)
        pdf.set_text_color(41, 128, 185)
        pdf.multi_cell(0, 14, title, align="C")
        pdf.ln(10)
        pdf.set_font("Helvetica", "", 14)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 10, f"{report_type.title()} Report", align="C")
        pdf.ln(8)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(
            0,
            10,
            f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            align="C",
        )
        pdf.ln(8)
        pdf.cell(0, 10, f"Powered by {settings.APP_NAME} v{settings.APP_VERSION}", align="C")

        # ── Content pages ───────────────────────────────────────────
        for section_title, section_body in content.items():
            pdf.add_page()
            # Section heading
            pdf.set_font("Helvetica", "B", 18)
            pdf.set_text_color(41, 128, 185)
            clean_title = self._clean_text(str(section_title).replace("_", " ").title())
            pdf.cell(0, 12, clean_title, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
            # Separator
            pdf.set_draw_color(41, 128, 185)
            pdf.set_line_width(0.3)
            pdf.line(10, pdf.get_y(), 80, pdf.get_y())
            pdf.ln(6)

            self._render_section(pdf, section_body)

        # ── Save ────────────────────────────────────────────────────
        output_dir = settings.reports_path
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{report_type}_{uuid.uuid4().hex[:8]}.pdf"
        file_path = str(output_dir / filename)

        pdf.output(file_path)
        logger.info("PDF report generated: %s", file_path)
        return file_path

    # ── PDF helper: recursive section renderer ──────────────────────

    def _render_section(self, pdf, body: Any, depth: int = 0) -> None:
        """Recursively render a section body into the PDF."""
        indent = depth * 4

        if isinstance(body, str):
            pdf.set_font("Helvetica", "", 11)
            pdf.set_text_color(50, 50, 50)
            clean = self._clean_text(body)
            pdf.set_x(10 + indent)
            pdf.multi_cell(0 - indent, 6, clean)
            pdf.ln(3)

        elif isinstance(body, list):
            for item in body:
                if isinstance(item, dict):
                    self._render_dict_as_block(pdf, item, depth)
                elif isinstance(item, str):
                    pdf.set_font("Helvetica", "", 11)
                    pdf.set_text_color(50, 50, 50)
                    bullet = self._clean_text(f"  •  {item}")
                    pdf.set_x(10 + indent)
                    pdf.multi_cell(0 - indent, 6, bullet)
                    pdf.ln(1)
                else:
                    pdf.set_font("Helvetica", "", 11)
                    pdf.set_text_color(50, 50, 50)
                    pdf.set_x(10 + indent)
                    pdf.multi_cell(0 - indent, 6, self._clean_text(str(item)))
                    pdf.ln(1)
            pdf.ln(2)

        elif isinstance(body, dict):
            self._render_dict_as_block(pdf, body, depth)

        else:
            pdf.set_font("Helvetica", "", 11)
            pdf.set_text_color(50, 50, 50)
            pdf.multi_cell(0, 6, self._clean_text(str(body)))
            pdf.ln(3)

    def _render_dict_as_block(self, pdf, data: dict, depth: int = 0) -> None:
        """Render a flat dict as a key–value block in the PDF."""
        indent = depth * 4
        for key, value in data.items():
            clean_key = str(key).replace("_", " ").title()

            if isinstance(value, (dict, list)):
                pdf.set_font("Helvetica", "B", 12)
                pdf.set_text_color(41, 128, 185)
                pdf.set_x(10 + indent)
                pdf.cell(0, 8, self._clean_text(clean_key), new_x="LMARGIN", new_y="NEXT")
                self._render_section(pdf, value, depth + 1)
            else:
                pdf.set_font("Helvetica", "B", 11)
                pdf.set_text_color(60, 60, 60)
                pdf.set_x(10 + indent)
                pdf.cell(55, 7, self._clean_text(clean_key + ":"))
                pdf.set_font("Helvetica", "", 11)
                pdf.set_text_color(50, 50, 50)
                pdf.multi_cell(0, 7, self._clean_text(str(value)))
                pdf.ln(1)
        pdf.ln(2)

    @staticmethod
    def _clean_text(text: str) -> str:
        """Strip characters that the FPDF latin-1 core fonts cannot render.

        Replaces common Unicode punctuation with ASCII equivalents and
        drops anything else outside the latin-1 range.
        """
        replacements = {
            "\u2018": "'", "\u2019": "'",   # Smart single quotes
            "\u201c": '"', "\u201d": '"',   # Smart double quotes
            "\u2013": "-", "\u2014": "--",  # En/em dashes
            "\u2026": "...",                # Ellipsis
            "\u2022": "*",                  # Bullet
            "\u00a0": " ",                  # Non-breaking space
            "\u2015": "--",                 # Horizontal bar
            "\u2032": "'", "\u2033": '"',   # Prime / double prime
        }
        for src, dst in replacements.items():
            text = text.replace(src, dst)

        # Encode to latin-1, replacing remaining unencodable chars
        return text.encode("latin-1", errors="replace").decode("latin-1")

    # ──────────────────────────────────────────────────────────────────
    # Excel generation
    # ──────────────────────────────────────────────────────────────────

    def generate_excel(
        self,
        data: List[Dict[str, Any]],
        filename: str,
        sheet_name: str = "Report",
    ) -> str:
        """Create a styled Excel workbook from a list of dicts.

        Each dict represents a row; keys are used as column headers.

        Args:
            data:       Row data (list of dicts).
            filename:   Desired filename (without path).
            sheet_name: Name of the worksheet.

        Returns:
            Absolute path to the generated ``.xlsx`` file.
        """
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        if not data:
            logger.warning("generate_excel called with empty data.")
            data = [{"info": "No data available"}]

        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name

        # ── Styles ──────────────────────────────────────────────────
        header_font = Font(name="Calibri", bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(
            start_color="2980B9", end_color="2980B9", fill_type="solid"
        )
        header_alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )

        data_font = Font(name="Calibri", size=11)
        data_alignment = Alignment(vertical="top", wrap_text=True)

        alt_fill = PatternFill(
            start_color="EBF5FB", end_color="EBF5FB", fill_type="solid"
        )

        # ── Title row ───────────────────────────────────────────────
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(len(data[0]), 1))
        title_cell = ws.cell(row=1, column=1)
        title_cell.value = f"GrowthPilot AI — {sheet_name}"
        title_cell.font = Font(name="Calibri", bold=True, size=14, color="2980B9")
        title_cell.alignment = Alignment(horizontal="center")

        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(len(data[0]), 1))
        date_cell = ws.cell(row=2, column=1)
        date_cell.value = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        date_cell.font = Font(name="Calibri", size=10, italic=True, color="888888")
        date_cell.alignment = Alignment(horizontal="center")

        # ── Headers (row 4) ─────────────────────────────────────────
        headers = list(data[0].keys())
        header_row = 4
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_idx)
            cell.value = str(header).replace("_", " ").title()
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # ── Data rows ───────────────────────────────────────────────
        for row_idx, row_data in enumerate(data, start=header_row + 1):
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                value = row_data.get(header, "")
                # Convert complex types to strings
                if isinstance(value, (dict, list)):
                    value = str(value)
                cell.value = value
                cell.font = data_font
                cell.alignment = data_alignment

                # Alternate row shading
                if (row_idx - header_row) % 2 == 0:
                    cell.fill = alt_fill

        # ── Auto-fit column widths ──────────────────────────────────
        for col_idx, header in enumerate(headers, 1):
            max_width = len(str(header)) + 4
            for row in ws.iter_rows(
                min_row=header_row,
                max_row=ws.max_row,
                min_col=col_idx,
                max_col=col_idx,
            ):
                for cell in row:
                    if cell.value:
                        max_width = max(max_width, min(len(str(cell.value)), 50))
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = max_width + 2

        # ── Freeze header row ───────────────────────────────────────
        ws.freeze_panes = f"A{header_row + 1}"

        # ── Save ────────────────────────────────────────────────────
        output_dir = settings.reports_path
        output_dir.mkdir(parents=True, exist_ok=True)

        if not filename.endswith(".xlsx"):
            filename = f"{filename}.xlsx"
        file_path = str(output_dir / filename)

        wb.save(file_path)
        logger.info("Excel report generated: %s", file_path)
        return file_path

    # ──────────────────────────────────────────────────────────────────
    # CSV generation
    # ──────────────────────────────────────────────────────────────────

    def generate_csv_export(
        self,
        data: List[Dict[str, Any]],
        filename: str,
    ) -> str:
        """Create a CSV file from a list of dicts.

        Args:
            data:     Row data (list of dicts).
            filename: Desired filename (without path).

        Returns:
            Absolute path to the generated ``.csv`` file.
        """
        if not data:
            logger.warning("generate_csv_export called with empty data.")
            data = [{"info": "No data available"}]

        output_dir = settings.reports_path
        output_dir.mkdir(parents=True, exist_ok=True)

        if not filename.endswith(".csv"):
            filename = f"{filename}.csv"
        file_path = str(output_dir / filename)

        headers = list(data[0].keys())

        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.DictWriter(fh, fieldnames=headers, extrasaction="ignore")
                writer.writeheader()
                for row in data:
                    # Flatten complex values
                    clean_row = {}
                    for key in headers:
                        value = row.get(key, "")
                        if isinstance(value, (dict, list)):
                            value = str(value)
                        clean_row[key] = value
                    writer.writerow(clean_row)

            logger.info("CSV export generated: %s", file_path)
            return file_path

        except Exception as exc:
            logger.error("CSV generation failed: %s", exc)
            raise


# ── Module-level singleton ──────────────────────────────────────────
export_service = ExportService()
