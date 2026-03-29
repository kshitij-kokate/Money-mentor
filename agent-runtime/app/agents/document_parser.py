from __future__ import annotations

import asyncio
import csv
import io
import re
import tempfile
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import httpx
import pdfplumber
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..cache import CacheStore
from ..logging import logger
from ..models import ParsedForm16, ParsedPortfolio, ParsedTransaction, SchemeHolding
from ..services.llm import GeminiService
from ..services.utils import parse_money, today_iso


@dataclass
class ParseOutcome:
    result: ParsedPortfolio | ParsedForm16
    source: str
    warnings: list[str]


class DocumentParserAgent:
    def __init__(self, cache: CacheStore, llm: GeminiService, cache_ttl_seconds: int = 3600) -> None:
        self.cache = cache
        self.llm = llm
        self.cache_ttl_seconds = cache_ttl_seconds
        self._amfi_map_cache: dict[str, str] | None = None

    async def parse_portfolio_pdf(self, pdf_bytes: bytes, cache_key: str) -> ParseOutcome:
        cached = await self.cache.get_json(cache_key)
        if cached:
            return ParseOutcome(result=ParsedPortfolio.model_validate(cached), source="cache", warnings=[])

        text = await asyncio.to_thread(self._extract_text_pdfplumber, pdf_bytes)
        warnings: list[str] = []
        did_ocr = False

        if len(text.strip()) < 80:
            ocr_text = await asyncio.to_thread(self._extract_text_ocr, pdf_bytes)
            if ocr_text:
                text = f"{text}\n{ocr_text}"
                warnings.append("Applied OCR fallback for scanned pages")
                did_ocr = True

        tables = await asyncio.to_thread(self._extract_tables_camelot, pdf_bytes)
        if not tables:
            tables = await asyncio.to_thread(self._extract_tables_pdfplumber, pdf_bytes)
            if tables:
                warnings.append("Used pdfplumber table extraction fallback")
        parsed = await asyncio.to_thread(self._parse_portfolio_deterministic, text, tables)

        # For image-heavy CAS PDFs, pdfplumber may extract sparse/garbled text.
        # Re-run deterministic parsing with OCR text if first pass yields no schemes.
        if len(parsed.schemes) == 0 and not did_ocr:
            ocr_text = await asyncio.to_thread(self._extract_text_ocr, pdf_bytes)
            if ocr_text:
                merged_text = f"{text}\n{ocr_text}"
                reparsed = await asyncio.to_thread(self._parse_portfolio_deterministic, merged_text, tables)
                if len(reparsed.schemes) > 0:
                    parsed = reparsed
                    warnings.append("Recovered schemes using OCR-assisted deterministic parsing")
                else:
                    warnings.append("OCR attempted but no schemes could be extracted")

        if len(parsed.schemes) == 0 or parsed.totalInvested <= 0:
            llm_parsed = await self._parse_portfolio_with_llm(text)
            if llm_parsed is not None:
                parsed = llm_parsed
                warnings.append("Used LLM-assisted parsing fallback")

        if len(parsed.schemes) == 0:
            raise ValueError("Could not extract any portfolio schemes from PDF")

        await self.cache.set_json(cache_key, parsed.model_dump(mode="json"), self.cache_ttl_seconds)
        return ParseOutcome(result=parsed, source="deterministic", warnings=warnings)

    async def parse_form16_pdf(self, pdf_bytes: bytes, cache_key: str) -> ParseOutcome:
        cached = await self.cache.get_json(cache_key)
        if cached:
            return ParseOutcome(result=ParsedForm16.model_validate(cached), source="cache", warnings=[])

        text = await asyncio.to_thread(self._extract_text_pdfplumber, pdf_bytes)
        warnings: list[str] = []
        if len(text.strip()) < 80:
            ocr_text = await asyncio.to_thread(self._extract_text_ocr, pdf_bytes)
            if ocr_text:
                text = f"{text}\n{ocr_text}"
                warnings.append("Applied OCR fallback for scanned pages")

        parsed = await asyncio.to_thread(self._parse_form16_deterministic, text)

        if parsed.grossSalary <= 0:
            llm_parsed = await self._parse_form16_with_llm(text)
            if llm_parsed is not None:
                parsed = llm_parsed
                warnings.append("Used LLM-assisted parsing fallback")

        if parsed.grossSalary <= 0:
            raise ValueError("Could not extract Form 16 salary fields")

        await self.cache.set_json(cache_key, parsed.model_dump(mode="json"), self.cache_ttl_seconds)
        return ParseOutcome(result=parsed, source="deterministic", warnings=warnings)

    def _extract_text_pdfplumber(self, pdf_bytes: bytes) -> str:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            return "\n".join((page.extract_text() or "") for page in pdf.pages)

    def _extract_tables_camelot(self, pdf_bytes: bytes) -> list[list[str]]:
        rows: list[list[str]] = []
        try:
            import camelot  # type: ignore

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
                tmp.write(pdf_bytes)
                tmp.flush()
                tables = camelot.read_pdf(tmp.name, pages="all", flavor="stream")
                for table in tables:
                    df = table.df
                    for _, row in df.iterrows():
                        rows.append([str(col).strip() for col in row.to_list()])
        except Exception as exc:
            logger.warning("camelot table extraction failed: %s", exc)
        return rows

    def _extract_tables_pdfplumber(self, pdf_bytes: bytes) -> list[list[str]]:
        rows: list[list[str]] = []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables() or []
                    for table in tables:
                        for row in table:
                            if not row:
                                continue
                            cleaned = [str(col).strip() if col is not None else "" for col in row]
                            if any(cleaned):
                                rows.append(cleaned)
        except Exception as exc:
            logger.warning("pdfplumber table extraction failed: %s", exc)
        return rows

    def _extract_text_ocr(self, pdf_bytes: bytes) -> str:
        try:
            from pdf2image import convert_from_bytes
            import pytesseract

            images = convert_from_bytes(pdf_bytes, dpi=300)
            text = []
            for image in images:
                text.append(pytesseract.image_to_string(image))
            return "\n".join(text)
        except Exception as exc:
            logger.warning("OCR extraction failed: %s", exc)
            return ""

    def _parse_portfolio_deterministic(self, text: str, table_rows: list[list[str]]) -> ParsedPortfolio:
        amfi_map = self._fetch_amfi_scheme_map_sync()
        transactions_by_scheme: dict[str, list[ParsedTransaction]] = {}
        scheme_to_folio: dict[str, str] = {}

        date_pattern = re.compile(r"\b(\d{2}[-/]\d{2}[-/]\d{4})\b")

        if not table_rows:
            for line in text.splitlines():
                if not date_pattern.search(line):
                    continue
                split_row = [chunk.strip() for chunk in re.split(r"\t+|\s{2,}", line) if chunk.strip()]
                if split_row:
                    table_rows.append(split_row)

        for row in table_rows:
            line = " | ".join(row)
            if not date_pattern.search(line):
                continue

            # Try to infer common CAMS table order: Date | Scheme | NAV | Units | Amount | Balance
            date_match = date_pattern.search(line)
            if not date_match:
                continue
            tx_date = _parse_date(date_match.group(1))

            scheme_name = next((col for col in row if len(col) > 8 and not date_pattern.search(col)), None)
            if not scheme_name:
                continue

            numeric_values = [parse_money(col) for col in row if _looks_numeric(col)]
            if len(numeric_values) < 3:
                continue

            nav = numeric_values[0]
            units = numeric_values[1]
            amount = numeric_values[2]
            balance = numeric_values[-1]

            tx_type = "purchase"
            if any(token in line.lower() for token in ["redeem", "switch out", "stt"]):
                tx_type = "redemption"

            tx = ParsedTransaction(
                date=tx_date,
                type=tx_type,  # type: ignore[arg-type]
                amount=round(abs(amount), 2),
                units=round(abs(units), 4),
                nav=round(abs(nav), 4),
                unitBalance=round(abs(balance), 4),
            )

            transactions_by_scheme.setdefault(scheme_name, []).append(tx)
            if scheme_name not in scheme_to_folio:
                folio = _extract_folio(line) or "Unknown"
                scheme_to_folio[scheme_name] = folio

        schemes: list[SchemeHolding] = []
        total_invested = 0.0

        for scheme_name, txs in transactions_by_scheme.items():
            txs_sorted = sorted(txs, key=lambda x: x.date)
            current_units = txs_sorted[-1].unitBalance if txs_sorted else 0.0
            purchase_cost = 0.0
            for tx in txs_sorted:
                if tx.type in {"purchase", "sip", "switch_in"}:
                    purchase_cost += tx.amount
                elif tx.type in {"redemption", "switch_out"}:
                    purchase_cost -= tx.amount

            isin = _normalize_isin(scheme_name, amfi_map)
            category = _infer_category(scheme_name)
            amc = _infer_amc(scheme_name)

            schemes.append(
                SchemeHolding(
                    isin=isin,
                    schemeName=scheme_name,
                    amc=amc,
                    category=category,
                    folioNumber=scheme_to_folio.get(scheme_name, "Unknown"),
                    currentUnits=round(current_units, 4),
                    currentNav=None,
                    currentValue=None,
                    purchaseCost=round(max(purchase_cost, 0), 2),
                    xirr=None,
                    expenseRatio=None,
                    transactions=txs_sorted,
                )
            )
            total_invested += max(purchase_cost, 0)

        # Fallback for summary-style CAS PDFs that do not expose transaction rows
        # (e.g., compact one-page exports with columns AMC/Folio/Scheme/Units/NAV/Value).
        if not schemes:
            summary_schemes = self._parse_summary_schemes_from_text(text, amfi_map)
            if summary_schemes:
                schemes = summary_schemes
                total_invested = sum(max(s.purchaseCost, 0) for s in schemes)

        return ParsedPortfolio(
            schemes=schemes,
            totalInvested=round(total_invested, 2),
            asOfDate=today_iso(),
            investorName=_extract_investor_name(text),
        )

    def _parse_summary_schemes_from_text(self, text: str, amfi_map: dict[str, str]) -> list[SchemeHolding]:
        schemes: list[SchemeHolding] = []
        lines = [line.strip() for line in text.splitlines() if line.strip()]

        row_pattern = re.compile(
            r"^(?P<amc>[A-Za-z][A-Za-z .&-]{1,80})\s+"
            r"(?P<folio>[A-Za-z0-9/-]{6,})\s+"
            r"(?P<scheme>[A-Za-z0-9 .,&()/-]{3,120})\s+"
            r"(?P<units>\d+(?:\.\d+)?)\s+"
            r"(?P<nav>\d+(?:\.\d+)?)\s+"
            r"(?P<value>\d[\d,]*(?:\.\d+)?)$"
        )

        for line in lines:
            match = row_pattern.match(line)
            if not match:
                continue

            amc = match.group("amc").strip()
            folio = match.group("folio").strip()
            scheme_name = match.group("scheme").strip()
            units = parse_money(match.group("units"))
            nav = parse_money(match.group("nav"))
            value = parse_money(match.group("value"))

            if units <= 0 or value <= 0:
                continue

            tx = ParsedTransaction(
                date=today_iso(),
                type="purchase",
                amount=round(value, 2),
                units=round(units, 4),
                nav=round(nav if nav > 0 else (value / units), 4),
                unitBalance=round(units, 4),
            )

            schemes.append(
                SchemeHolding(
                    isin=_normalize_isin(scheme_name, amfi_map),
                    schemeName=scheme_name,
                    amc=amc,
                    category=_infer_category(scheme_name),
                    folioNumber=folio,
                    currentUnits=round(units, 4),
                    currentNav=round(nav, 4) if nav > 0 else None,
                    currentValue=round(value, 2),
                    purchaseCost=round(value, 2),
                    xirr=None,
                    expenseRatio=None,
                    transactions=[tx],
                )
            )

        return schemes

    def _parse_form16_deterministic(self, text: str) -> ParsedForm16:
        gross_salary = _extract_amount_by_label(text, ["gross salary", "salary as per provisions", "income chargeable"])
        basic_salary = _extract_amount_by_label(text, ["basic salary", "basic"])
        hra_received = _extract_amount_by_label(text, ["house rent allowance", "hra"])
        special_allowance = _extract_amount_by_label(text, ["special allowance"])
        tds_deducted = _extract_amount_by_label(text, ["total tax deducted", "tds deducted", "tax deducted"])
        employer_pf = _extract_amount_by_label(text, ["employer pf", "employer contribution"])
        employee_pf = _extract_amount_by_label(text, ["employee pf", "employee contribution"])
        declared_80c = _extract_amount_by_label(text, ["80c", "section 80c"])
        declared_80d = _extract_amount_by_label(text, ["80d", "section 80d"])
        declared_hra = _extract_amount_by_label(text, ["hra exemption", "u/s 10(13a)"])

        fy_match = re.search(r"(20\d{2}\s*[-/]\s*\d{2})", text)
        fy = fy_match.group(1).replace("/", "-").replace(" ", "") if fy_match else "2025-26"

        if basic_salary == 0 and gross_salary > 0:
            basic_salary = gross_salary * 0.4
        if hra_received == 0 and basic_salary > 0:
            hra_received = basic_salary * 0.4

        employer_name = _extract_employer_name(text)

        return ParsedForm16(
            grossSalary=round(gross_salary, 2),
            basicSalary=round(basic_salary, 2),
            hraReceived=round(hra_received, 2),
            specialAllowance=round(special_allowance, 2),
            tdsDeducted=round(tds_deducted, 2),
            employerPf=round(employer_pf, 2),
            employeePf=round(employee_pf, 2),
            declared80c=round(declared_80c, 2),
            declared80d=round(declared_80d, 2),
            declaredHraExemption=round(declared_hra, 2),
            financialYear=fy,
            employerName=employer_name,
        )

    async def _parse_portfolio_with_llm(self, text: str) -> ParsedPortfolio | None:
        prompt = f"""
You are a financial document parser for Indian CAMS/KFintech statements.
Extract and return strict JSON with this schema only:
{ParsedPortfolio.model_json_schema()}

Rules:
- Return only JSON
- Ensure transaction.date is YYYY-MM-DD
- If unknown numeric field, use 0
- If unknown string field, use null where allowed

Document text:
{text[:15000]}
"""
        return await self.llm.safe_generate_json(prompt, ParsedPortfolio)

    async def _parse_form16_with_llm(self, text: str) -> ParsedForm16 | None:
        prompt = f"""
You are a parser for Indian Form 16 tax statements.
Return strict JSON using this schema only:
{ParsedForm16.model_json_schema()}

Rules:
- Use numeric INR values only (no commas)
- Return only JSON

Document text:
{text[:12000]}
"""
        return await self.llm.safe_generate_json(prompt, ParsedForm16)

    def _fetch_amfi_scheme_map_sync(self) -> dict[str, str]:
        if self._amfi_map_cache is not None:
            return self._amfi_map_cache

        try:
            self._amfi_map_cache = asyncio.run(self._fetch_amfi_scheme_map())
        except RuntimeError:
            # already running event loop
            self._amfi_map_cache = {}
        except Exception as exc:
            logger.warning("AMFI scheme master fetch failed: %s", exc)
            self._amfi_map_cache = {}
        return self._amfi_map_cache or {}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=1, max=4), reraise=True)
    async def _fetch_amfi_scheme_map(self) -> dict[str, str]:
        lines: list[str] = []
        last_error: Exception | None = None
        urls = [
            "https://portal.amfiindia.com/spages/NAVAll.txt",
            "https://www.amfiindia.com/spages/NAVAll.txt",
        ]
        headers = {"user-agent": "AI-Money-Mentor/1.0"}

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
            for url in urls:
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    candidate_lines = response.text.splitlines()
                    if candidate_lines:
                        lines = candidate_lines
                        break
                except Exception as exc:
                    last_error = exc

        if not lines:
            if last_error is not None:
                raise last_error
            raise RuntimeError("AMFI scheme master returned empty response")

        mapping: dict[str, str] = {}
        reader = csv.reader(lines, delimiter=";")
        for row in reader:
            if len(row) < 5:
                continue
            # Format usually: Scheme Code;ISIN Div Payout/ISIN Growth;ISIN Div Reinvestment;Scheme Name;NAV;Date
            isin = row[1] or row[2]
            scheme_name = row[3] if len(row) > 3 else ""
            if isin and scheme_name:
                mapping[_normalize_name(scheme_name)] = isin.strip()
        return mapping


def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9 ]", " ", name.lower())).strip()


def _normalize_isin(scheme_name: str, amfi_map: dict[str, str]) -> str | None:
    key = _normalize_name(scheme_name)
    if key in amfi_map:
        return amfi_map[key]

    # fuzzy-ish containment fallback
    for name_key, isin in amfi_map.items():
        if key in name_key or name_key in key:
            return isin
    return None


def _infer_amc(name: str) -> str:
    lowered = name.lower()
    amcs = [
        "hdfc",
        "icici",
        "sbi",
        "nippon",
        "parag parikh",
        "axis",
        "kotak",
        "uti",
        "aditya birla",
        "tata",
        "quant",
        "mirae",
    ]
    for amc in amcs:
        if amc in lowered:
            return amc.title()
    return "Unknown AMC"


def _infer_category(name: str) -> str:
    lowered = name.lower()
    if "index" in lowered or "nifty" in lowered or "sensex" in lowered:
        return "Index"
    if "small cap" in lowered:
        return "Small Cap"
    if "mid cap" in lowered:
        return "Mid Cap"
    if "large cap" in lowered or "bluechip" in lowered:
        return "Large Cap"
    if "elss" in lowered or "tax" in lowered:
        return "ELSS"
    if "debt" in lowered or "bond" in lowered:
        return "Debt"
    if "hybrid" in lowered or "balanced" in lowered:
        return "Hybrid"
    if "flexi" in lowered:
        return "Flexi Cap"
    if "multi" in lowered:
        return "Multi Cap"
    return "Flexi Cap"


def _extract_folio(line: str) -> str | None:
    match = re.search(r"folio\s*[:#-]?\s*([A-Za-z0-9/-]+)", line, re.IGNORECASE)
    return match.group(1) if match else None


def _extract_investor_name(text: str) -> str | None:
    patterns = [
        r"investor\s*name\s*[:\-]\s*(.+)",
        r"name\s*[:\-]\s*([A-Za-z .]{4,})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:120]
    return None


def _parse_date(raw: str) -> str:
    for fmt in ["%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%d/%b/%Y"]:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return date.today().isoformat()


def _looks_numeric(text: str) -> bool:
    return bool(re.search(r"\d", text)) and bool(re.search(r"[\d,.]", text))


def _extract_amount_by_label(text: str, labels: list[str]) -> float:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    lowered = text.lower()
    for label in labels:
        label_lower = label.lower()

        # Prefer extracting from the same line as the label.
        for line in lines:
            line_lower = line.lower()
            if label_lower not in line_lower:
                continue

            # Most structured docs use "Label: value"
            colon_match = re.search(r":\s*([-+]?\d[\d,]*\.?\d*)", line)
            if colon_match:
                return parse_money(colon_match.group(1))

            # Otherwise use the first numeric token after the label text.
            start_idx = line_lower.find(label_lower) + len(label_lower)
            tail = line[start_idx:]
            tail_match = re.search(r"([-+]?\d[\d,]*\.?\d*)", tail)
            if tail_match:
                return parse_money(tail_match.group(1))

            # Last line-level fallback: choose the largest amount present on that line,
            # avoiding accidental picks like section numbers (80, 10, 13, etc.).
            amount_tokens = re.findall(r"\d[\d,]*\.?\d*", line)
            if amount_tokens:
                return max((parse_money(token) for token in amount_tokens), default=0.0)

        idx = lowered.find(label_lower)
        if idx == -1:
            continue
        snippet = text[idx : idx + 160]
        snippet_lower = snippet.lower()
        local_idx = snippet_lower.find(label_lower)
        if local_idx == -1:
            continue
        tail = snippet[local_idx + len(label_lower) :]
        amount_match = re.search(r"([-+]?\d[\d,]*\.?\d*)", tail)
        if amount_match:
            return parse_money(amount_match.group(1))
    return 0.0


def _extract_employer_name(text: str) -> str | None:
    patterns = [
        r"employer\s*name\s*[:\-]\s*([^\n]+)",
        r"deductor\s*name\s*[:\-]\s*([^\n]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:200]
    return None
