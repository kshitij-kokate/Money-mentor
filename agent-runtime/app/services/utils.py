from __future__ import annotations

import base64
import datetime as dt
import hashlib
import re
from decimal import Decimal


def decode_base64_pdf(pdf_base64: str) -> bytes:
    return base64.b64decode(pdf_base64)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def today_iso() -> str:
    return dt.date.today().isoformat()


def parse_money(text: str) -> float:
    cleaned = re.sub(r"[^0-9.\-]", "", text or "")
    if cleaned in {"", ".", "-", "-."}:
        return 0.0
    try:
        return float(Decimal(cleaned))
    except Exception:
        return 0.0


def safe_float(value: object, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default
