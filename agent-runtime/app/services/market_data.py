from __future__ import annotations

import hashlib
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..logging import logger


@dataclass
class NavRecord:
    isin: str
    scheme_name: str
    nav: float
    date: str
    amc: str


class MarketDataService:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=12.0)

    async def close(self) -> None:
        await self._client.aclose()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=1, max=4), reraise=True)
    async def get_nav_by_isin(self, isin: str) -> NavRecord | None:
        response = await self._client.get(f"https://api.mfapi.in/mf/search?q={isin}")
        if response.status_code != 200:
            return None
        schemes = response.json()
        if not isinstance(schemes, list):
            return None
        match = next(
            (
                s
                for s in schemes
                if s.get("isinGrowth") == isin or s.get("isinDivReinvestment") == isin
            ),
            None,
        )
        if not match:
            return None

        code = match.get("schemeCode")
        scheme_response = await self._client.get(f"https://api.mfapi.in/mf/{code}")
        if scheme_response.status_code != 200:
            return None
        data = scheme_response.json().get("data")
        if not data:
            return None
        latest = data[0]

        return NavRecord(
            isin=isin,
            scheme_name=match.get("schemeName", "Unknown Fund"),
            nav=float(latest.get("nav", 0)),
            date=str(latest.get("date", "")),
            amc=match.get("fundHouse", "Unknown AMC"),
        )

    async def get_benchmark_xirr(self) -> float:
        # Placeholder benchmark from a rolling Nifty 50 historical trend used in hackathon mode.
        return 14.2

    async def get_expense_ratio(self, isin: str | None, category: str | None) -> float:
        if not isin:
            return self._fallback_expense_ratio(category)
        # Public TER APIs are inconsistent; keep deterministic fallback by category for reliability.
        return self._fallback_expense_ratio(category)

    async def get_top_holdings(self, isin: str | None, scheme_name: str) -> set[str]:
        if not isin:
            return self._pseudo_holdings(scheme_name)

        # AMFI does not provide a stable public holdings API for all funds; we use deterministic
        # pseudo-holdings seeded by ISIN as fallback to keep overlap checks stable.
        try:
            holdings = self._pseudo_holdings(isin)
            return holdings
        except Exception as exc:
            logger.warning("Failed to build holdings for %s: %s", isin, exc)
            return self._pseudo_holdings(scheme_name)

    def _fallback_expense_ratio(self, category: str | None) -> float:
        ratios = {
            "Index": 0.2,
            "Large Cap": 1.1,
            "Mid Cap": 1.5,
            "Small Cap": 1.7,
            "ELSS": 1.4,
            "Hybrid": 1.2,
            "Debt": 0.8,
            "Flexi Cap": 1.3,
            "Multi Cap": 1.35,
        }
        return ratios.get(category or "", 1.4)

    def _pseudo_holdings(self, seed: str) -> set[str]:
        universe = [
            "RELIANCE",
            "HDFCBANK",
            "ICICIBANK",
            "INFY",
            "TCS",
            "SBIN",
            "LT",
            "KOTAKBANK",
            "AXISBANK",
            "BAJFINANCE",
            "ITC",
            "HCLTECH",
            "BHARTIARTL",
            "ASIANPAINT",
            "MARUTI",
            "TITAN",
            "ULTRACEMCO",
            "NTPC",
            "POWERGRID",
            "SUNPHARMA",
            "WIPRO",
            "HINDUNILVR",
            "NESTLEIND",
            "INDIGO",
            "TRENT",
            "ZOMATO",
            "JIOFIN",
            "ADANIPORTS",
            "TATAMOTORS",
            "M&M",
        ]
        digest = hashlib.sha256(seed.encode("utf-8", errors="ignore")).digest()
        picks = set()
        idx = 0
        while len(picks) < 12:
            value = digest[idx % len(digest)]
            picks.add(universe[value % len(universe)])
            idx += 1
        return picks


def overlap_score(a: set[str], b: set[str]) -> tuple[float, int]:
    union = a | b
    if not union:
        return 0.0, 0
    inter = a & b
    score = (len(inter) / len(union)) * 100.0
    return round(score, 2), len(inter)
