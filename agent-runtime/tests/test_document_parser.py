import asyncio

import pytest

pytest.importorskip("redis")

from app.agents.document_parser import DocumentParserAgent
from app.models import ParsedPortfolio
from app.services.llm import GeminiService


class FakeCache:
    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    async def get_json(self, key: str):
        return self.store.get(key)

    async def set_json(self, key: str, payload: dict, ttl_seconds: int):
        self.store[key] = payload


class FakeLLM(GeminiService):
    def __init__(self) -> None:
        pass

    async def safe_generate_json(self, prompt, schema):
        return schema.model_validate(
            {
                "schemes": [
                    {
                        "isin": None,
                        "schemeName": "Demo Fund",
                        "amc": "Demo AMC",
                        "category": "Flexi Cap",
                        "folioNumber": "1234",
                        "currentUnits": 10,
                        "currentNav": 100,
                        "currentValue": 1000,
                        "purchaseCost": 800,
                        "xirr": 12,
                        "expenseRatio": 1.2,
                        "transactions": [],
                    }
                ],
                "totalInvested": 800,
                "asOfDate": "2026-03-28",
                "investorName": "Test",
            }
        )

def test_parser_ocr_fallback_warning() -> None:
    parser = DocumentParserAgent(cache=FakeCache(), llm=FakeLLM(), cache_ttl_seconds=60)

    parser._extract_text_pdfplumber = lambda _bytes: ""  # type: ignore[method-assign]
    parser._extract_text_ocr = lambda _bytes: "scanned text"  # type: ignore[method-assign]
    parser._extract_tables_camelot = lambda _bytes: []  # type: ignore[method-assign]

    outcome = asyncio.run(parser.parse_portfolio_pdf(b"%PDF-1.4 fake", "k1"))
    assert isinstance(outcome.result, ParsedPortfolio)
    assert any("OCR fallback" in warning for warning in outcome.warnings)
