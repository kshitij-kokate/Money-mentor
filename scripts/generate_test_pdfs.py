#!/usr/bin/env python3
"""Generate realistic test PDFs for AI Money Mentor scenarios.

Outputs are written to: test-assets/pdfs/
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont


class SimplePDFWriter:
    """Minimal text-based PDF writer using built-in Helvetica font."""

    def __init__(self, page_width: int = 595, page_height: int = 842) -> None:
        self.page_width = page_width
        self.page_height = page_height
        self._pages: list[str] = []

    def add_page(self, lines: Iterable[str], font_size: int = 11, line_gap: int = 14) -> None:
        y = self.page_height - 40
        content_lines = ["BT", f"/F1 {font_size} Tf"]
        for line in lines:
            safe = (
                line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            content_lines.append(f"50 {y} Td ({safe}) Tj")
            content_lines.append("1 0 0 1 0 0 Tm")
            y -= line_gap
            if y < 40:
                break
        content_lines.append("ET")
        self._pages.append("\n".join(content_lines))

    def save(self, output_path: Path) -> None:
        if not self._pages:
            self.add_page(["Empty PDF"])

        catalog_id = 1
        pages_root_id = 2
        font_id = 3

        object_map: dict[int, bytes] = {
            catalog_id: f"<< /Type /Catalog /Pages {pages_root_id} 0 R >>".encode("latin-1"),
            font_id: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        }

        page_ids: list[int] = []
        next_id = 4
        for content in self._pages:
            content_id = next_id
            page_id = next_id + 1
            next_id += 2

            content_stream = f"<< /Length {len(content.encode('latin-1'))} >>\nstream\n{content}\nendstream"
            object_map[content_id] = content_stream.encode("latin-1")

            page_obj = (
                "<< /Type /Page "
                f"/Parent {pages_root_id} 0 R "
                f"/MediaBox [0 0 {self.page_width} {self.page_height}] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            )
            object_map[page_id] = page_obj.encode("latin-1")
            page_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        pages_obj = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"
        object_map[pages_root_id] = pages_obj.encode("latin-1")

        max_obj_id = max(object_map.keys())

        output = [b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"]
        offsets = [0] * (max_obj_id + 1)

        for obj_id in range(1, max_obj_id + 1):
            payload = object_map[obj_id]
            offsets[obj_id] = sum(len(chunk) for chunk in output)
            output.append(f"{obj_id} 0 obj\n".encode("latin-1"))
            output.append(payload)
            output.append(b"\nendobj\n")

        xref_pos = sum(len(chunk) for chunk in output)
        output.append(f"xref\n0 {max_obj_id + 1}\n".encode("latin-1"))
        output.append(b"0000000000 65535 f \n")
        for obj_id in range(1, max_obj_id + 1):
            off = offsets[obj_id]
            output.append(f"{off:010d} 00000 n \n".encode("latin-1"))

        output.append(
            (
                "trailer\n"
                f"<< /Size {max_obj_id + 1} /Root {catalog_id} 0 R >>\n"
                "startxref\n"
                f"{xref_pos}\n"
                "%%EOF\n"
            ).encode("latin-1")
        )

        output_path.write_bytes(b"".join(output))


def create_text_portfolio_transactions(path: Path) -> None:
    writer = SimplePDFWriter()
    writer.add_page(
        [
            "CONSOLIDATED ACCOUNT STATEMENT (CAMS) - TRANSACTION VIEW",
            "Investor Name: Kshitij Sanjay Kokate",
            "PAN: ABCPK1234X",
            "Statement Period: 01-Jan-2025 to 31-Dec-2025",
            "",
            "Date  Scheme  NAV  Units  Amount  Balance  Type  Folio",
            "01-01-2025  HDFC Flexi Cap Fund Direct Growth  1200.50  10.000  12005.00  10.000  Purchase  Folio:HDFCFOLIOA",
            "01-02-2025  HDFC Flexi Cap Fund Direct Growth  1215.10  10.000  12151.00  20.000  SIP  Folio:HDFCFOLIOA",
            "01-03-2025  HDFC Flexi Cap Fund Direct Growth  1228.40  5.000  6142.00  25.000  SIP  Folio:HDFCFOLIOA",
            "15-04-2025  HDFC Flexi Cap Fund Direct Growth  1235.00  2.000  2470.00  23.000  Redeem  Folio:HDFCFOLIOA",
            "",
            "Date  Scheme  NAV  Units  Amount  Balance  Type  Folio",
            "05-01-2025  SBI Bluechip Fund Direct Growth  750.20  20.000  15004.00  20.000  Purchase  Folio:SBIFOLIOB",
            "05-02-2025  SBI Bluechip Fund Direct Growth  754.90  20.000  15098.00  40.000  SIP  Folio:SBIFOLIOB",
            "05-03-2025  SBI Bluechip Fund Direct Growth  760.00  20.000  15200.00  60.000  SIP  Folio:SBIFOLIOB",
        ]
    )
    writer.add_page(
        [
            "CAMS CONTINUED - PAGE 2",
            "Date  Scheme  NAV  Units  Amount  Balance  Type  Folio",
            "10-01-2025  ICICI Technology Fund Direct Growth  980.75  15.000  14711.25  15.000  Purchase  Folio:ICICIFOLIOC",
            "10-02-2025  ICICI Technology Fund Direct Growth  995.60  15.000  14934.00  30.000  SIP  Folio:ICICIFOLIOC",
            "10-03-2025  ICICI Technology Fund Direct Growth  1008.10  10.000  10081.00  40.000  SIP  Folio:ICICIFOLIOC",
            "10-04-2025  ICICI Technology Fund Direct Growth  1012.00  5.000  5060.00  35.000  Redeem  Folio:ICICIFOLIOC",
            "",
            "Important: This is sample test data for parser validation.",
        ]
    )
    writer.save(path)


def create_text_portfolio_summary(path: Path) -> None:
    writer = SimplePDFWriter()
    writer.add_page(
        [
            "CONSOLIDATED ACCOUNT STATEMENT (KFINTECH) - SUMMARY VIEW",
            "Investor Details",
            "Name: Kshitij Sanjay Kokate",
            "PAN: ABCPK1234X",
            "Statement Period: 01-Jan-2025 to 31-Dec-2025",
            "",
            "Folio Summary",
            "AMC  Folio  Scheme  Units  NAV  Value",
            "HDFC MF  HDFCFOLIOA  Flexi Cap Fund Direct Growth  150.234  1200.50  180345.00",
            "SBI MF  SBIFOLIOB  Bluechip Fund Direct Growth  98.456  750.20  73842.00",
            "ICICI MF  ICICIFOLIOC  Technology Fund Direct Growth  210.876  980.75  206845.00",
            "",
            "Important Notes",
            "This statement is generated via KFintech/CAMS.",
            "NAV values are indicative.",
            "This is not a tax statement.",
        ]
    )
    writer.save(path)


def create_text_form16(path: Path) -> None:
    writer = SimplePDFWriter()
    writer.add_page(
        [
            "FORM 16 - PART B (SAMPLE)",
            "Employee Name: Kshitij Sanjay Kokate",
            "Employer Name: Samuel Financial Technologies Private Limited",
            "Financial Year: 2025-26",
            "",
            "Salary Breakdown",
            "Gross Salary: 1850000",
            "Basic Salary: 960000",
            "House Rent Allowance (HRA): 384000",
            "Special Allowance: 220000",
            "",
            "Deductions and Tax",
            "Total Tax Deducted (TDS Deducted): 145000",
            "Employer PF: 72000",
            "Employee PF: 72000",
            "Section 80C: 110000",
            "Section 80D: 25000",
            "HRA Exemption u/s 10(13A): 85000",
            "",
            "This is a sample Form 16 document for backend testing.",
        ]
    )
    writer.save(path)


def _create_scanned_pdf(path: Path, lines: Iterable[str], title: str) -> None:
    width, height = 1654, 2339  # A4-ish at 150 DPI
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 28)
        heading_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    except Exception:
        font = ImageFont.load_default()
        heading_font = ImageFont.load_default()

    y = 80
    draw.text((80, y), title, fill="black", font=heading_font)
    y += 70

    for line in lines:
        draw.text((80, y), line, fill="black", font=font)
        y += 42
        if y > height - 80:
            break

    image.save(path, "PDF", resolution=150.0)


def create_scanned_portfolio(path: Path) -> None:
    lines = [
        "CONSOLIDATED ACCOUNT STATEMENT (SCANNED SAMPLE)",
        "Investor Name: Kshitij Sanjay Kokate",
        "PAN: ABCPK1234X",
        "Statement Period: 01-Jan-2025 to 31-Dec-2025",
        "",
        "Date  Scheme  NAV  Units  Amount  Balance  Type  Folio",
        "01-01-2025  HDFC Flexi Cap Fund Direct Growth  1200.50  10.000  12005.00  10.000  Purchase  Folio:HDFCFOLIOA",
        "01-02-2025  HDFC Flexi Cap Fund Direct Growth  1215.10  10.000  12151.00  20.000  SIP  Folio:HDFCFOLIOA",
        "05-01-2025  SBI Bluechip Fund Direct Growth  750.20  20.000  15004.00  20.000  Purchase  Folio:SBIFOLIOB",
        "10-01-2025  ICICI Technology Fund Direct Growth  980.75  15.000  14711.25  15.000  Purchase  Folio:ICICIFOLIOC",
        "",
        "This is an image-only PDF to test OCR fallback.",
    ]
    _create_scanned_pdf(path, lines, "SCANNED CAS PDF")


def create_scanned_form16(path: Path) -> None:
    lines = [
        "FORM 16 (SCANNED SAMPLE)",
        "Employee Name: Kshitij Sanjay Kokate",
        "Employer Name: Samuel Financial Technologies Private Limited",
        "Financial Year: 2025-26",
        "",
        "Gross Salary: 1850000",
        "Basic Salary: 960000",
        "House Rent Allowance (HRA): 384000",
        "Special Allowance: 220000",
        "Total Tax Deducted (TDS Deducted): 145000",
        "Employer PF: 72000",
        "Employee PF: 72000",
        "Section 80C: 110000",
        "Section 80D: 25000",
        "HRA Exemption u/s 10(13A): 85000",
    ]
    _create_scanned_pdf(path, lines, "SCANNED FORM16 PDF")


def create_invalid_noise_pdf(path: Path) -> None:
    writer = SimplePDFWriter()
    writer.add_page(
        [
            "RANDOM DOCUMENT",
            "This file intentionally does not contain portfolio or tax fields.",
            "Use this to validate error handling and warnings.",
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
            "No scheme rows, no salary fields, no tax labels.",
        ]
    )
    writer.save(path)


def write_readme(path: Path) -> None:
    content = """# Test PDFs

Generated test files for AI Money Mentor upload flows.

## Portfolio Scenarios
- `portfolio_cams_transactions_text.pdf`  
  Expected: deterministic portfolio parser should extract schemes + transactions.
- `portfolio_kfintech_summary_text.pdf`  
  Expected: summary fallback parser should extract schemes from AMC/Folio/Scheme/Units/NAV/Value rows.
- `portfolio_scanned_image.pdf`  
  Expected: OCR fallback path.

## Tax Scenarios
- `form16_text_sample.pdf`  
  Expected: deterministic Form16 parser extracts salary and deduction fields.
- `form16_scanned_image.pdf`  
  Expected: OCR + fallback path.

## Negative Scenario
- `invalid_noise_document.pdf`  
  Expected: parser warnings/errors; no meaningful analysis.
"""
    path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate test PDFs")
    parser.add_argument(
        "--output-dir",
        default="test-assets/pdfs",
        help="Output directory for generated PDFs",
    )
    args = parser.parse_args()

    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    create_text_portfolio_transactions(out_dir / "portfolio_cams_transactions_text.pdf")
    create_text_portfolio_summary(out_dir / "portfolio_kfintech_summary_text.pdf")
    create_scanned_portfolio(out_dir / "portfolio_scanned_image.pdf")
    create_text_form16(out_dir / "form16_text_sample.pdf")
    create_scanned_form16(out_dir / "form16_scanned_image.pdf")
    create_invalid_noise_pdf(out_dir / "invalid_noise_document.pdf")
    write_readme(out_dir / "README.md")

    print(f"Generated test PDFs in: {out_dir}")
    for file_path in sorted(out_dir.glob("*.pdf")):
        print(f"- {file_path.name} ({file_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
