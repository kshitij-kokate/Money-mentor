from __future__ import annotations

import asyncio
import datetime as dt
from typing import Any

from ..config import settings
from ..models import (
    FundOverlap,
    NarrativeActions,
    PortfolioAnalysisResult,
    RebalancingAction,
    SchemeHolding,
)
from ..logging import logger
from ..services.llm import GeminiService
from ..services.market_data import MarketDataService, overlap_score
from ..services.xirr import CashFlow, calculate_xirr


class MFXRayAgent:
    def __init__(self, market_data: MarketDataService, llm: GeminiService):
        self.market_data = market_data
        self.llm = llm

    async def analyze(
        self,
        schemes: list[SchemeHolding],
        risk_profile: str,
        investment_horizon_years: int,
    ) -> PortfolioAnalysisResult:
        enriched_with_holdings = await asyncio.gather(*(self._enrich_scheme(s) for s in schemes))
        enriched = [item[0] for item in enriched_with_holdings]
        holdings_map = {scheme.schemeName: holdings for scheme, holdings in enriched_with_holdings}

        total_invested = round(sum(max(s.purchaseCost, 0) for s in enriched), 2)
        total_current_value = round(sum((s.currentValue or s.purchaseCost) for s in enriched), 2)

        overall_xirr = self._calculate_overall_xirr(enriched, total_current_value)
        benchmark = await self.market_data.get_benchmark_xirr()

        overlap_matrix = await self._build_overlap_matrix(enriched, holdings_map)

        avg_expense_ratio = (
            sum((scheme.expenseRatio or 0.0) for scheme in enriched) / len(enriched)
            if enriched
            else 0.0
        )
        expense_drag = round(total_current_value * avg_expense_ratio / 100.0, 2)

        rebalancing = await self._rebalance_plan(
            schemes=enriched,
            overlap_matrix=overlap_matrix,
            risk_profile=risk_profile,
            investment_horizon_years=investment_horizon_years,
        )

        ai_insights = self._build_summary_text(enriched, overall_xirr, benchmark, expense_drag, overlap_matrix)

        return PortfolioAnalysisResult(
            schemes=enriched,
            totalInvested=total_invested,
            totalCurrentValue=total_current_value,
            overallXirr=overall_xirr,
            benchmarkXirr=benchmark,
            expenseRatioDrag=expense_drag,
            overlapMatrix=overlap_matrix,
            rebalancingPlan=rebalancing,
            aiInsights=ai_insights,
            asOfDate=dt.date.today().isoformat(),
            investorName=None,
        )

    async def _enrich_scheme(self, scheme: SchemeHolding) -> tuple[SchemeHolding, set[str]]:
        nav_task = self._safe_get_nav(scheme.isin)
        ter_task = self._safe_get_expense_ratio(scheme.isin, scheme.category)
        holdings_task = self._safe_get_top_holdings(scheme.isin, scheme.schemeName)

        nav_data, ter, holdings = await asyncio.gather(nav_task, ter_task, holdings_task)

        current_nav = scheme.currentNav
        current_value = scheme.currentValue

        if nav_data and (current_nav is None or current_nav <= 0):
            current_nav = nav_data.nav
        if (current_value is None or current_value <= 0) and current_nav is not None:
            current_value = round(scheme.currentUnits * current_nav, 2)

        if current_nav is None and scheme.currentUnits > 0 and scheme.purchaseCost > 0:
            current_nav = round(scheme.purchaseCost / scheme.currentUnits, 4)
            current_value = round(scheme.purchaseCost, 2)

        xirr = scheme.xirr
        if xirr is None:
            xirr = self._calculate_scheme_xirr(scheme, current_value or 0)

        enriched = scheme.model_copy(update={
            "currentNav": current_nav,
            "currentValue": current_value,
            "expenseRatio": round(float(ter), 4),
            "xirr": xirr,
        })
        return enriched, holdings

    async def _safe_get_nav(self, isin: str | None):
        if not isin:
            return None
        try:
            return await self.market_data.get_nav_by_isin(isin)
        except Exception as exc:
            # Continue with inferred NAV so one failing source doesn't fail the whole portfolio.
            logger.warning("NAV lookup failed for %s: %s", isin, exc)
            return None

    async def _safe_get_expense_ratio(self, isin: str | None, category: str | None) -> float:
        try:
            return await self.market_data.get_expense_ratio(isin, category)
        except Exception as exc:
            logger.warning("Expense ratio lookup failed for %s: %s", isin or "unknown", exc)
            return 1.4

    async def _safe_get_top_holdings(self, isin: str | None, scheme_name: str) -> set[str]:
        try:
            return await self.market_data.get_top_holdings(isin, scheme_name)
        except Exception as exc:
            logger.warning("Holdings lookup failed for %s: %s", isin or scheme_name, exc)
            return set()

    def _calculate_scheme_xirr(self, scheme: SchemeHolding, terminal_value: float) -> float | None:
        cashflows: list[CashFlow] = []
        for tx in scheme.transactions:
            try:
                date_obj = dt.date.fromisoformat(tx.date)
            except ValueError:
                continue

            if tx.type in {"purchase", "sip", "switch_in"}:
                amount = -abs(tx.amount)
            else:
                amount = abs(tx.amount)
            cashflows.append(CashFlow(date=date_obj, amount=amount))

        if terminal_value > 0:
            cashflows.append(CashFlow(date=dt.date.today(), amount=terminal_value))

        return calculate_xirr(cashflows)

    def _calculate_overall_xirr(self, schemes: list[SchemeHolding], terminal_value: float) -> float:
        cashflows: list[CashFlow] = []
        for scheme in schemes:
            for tx in scheme.transactions:
                try:
                    date_obj = dt.date.fromisoformat(tx.date)
                except ValueError:
                    continue
                amount = -abs(tx.amount) if tx.type in {"purchase", "sip", "switch_in"} else abs(tx.amount)
                cashflows.append(CashFlow(date=date_obj, amount=amount))

        cashflows.append(CashFlow(date=dt.date.today(), amount=terminal_value))
        xirr = calculate_xirr(cashflows)
        if xirr is None:
            if terminal_value <= 0:
                return 0.0
            invested = sum(max(s.purchaseCost, 0) for s in schemes)
            if invested <= 0:
                return 0.0
            return round(((terminal_value - invested) / invested) * 100.0, 2)
        return xirr

    async def _build_overlap_matrix(
        self,
        schemes: list[SchemeHolding],
        holdings_map: dict[str, set[str]],
    ) -> list[FundOverlap]:
        overlaps: list[FundOverlap] = []
        for i in range(len(schemes)):
            for j in range(i + 1, len(schemes)):
                a = schemes[i]
                b = schemes[j]
                a_holdings = holdings_map.get(a.schemeName, set())
                b_holdings = holdings_map.get(b.schemeName, set())
                score, common = overlap_score(a_holdings, b_holdings)
                overlaps.append(
                    FundOverlap(
                        fund1=a.schemeName,
                        fund2=b.schemeName,
                        overlapPercent=score,
                        commonStocks=common,
                    )
                )
        return overlaps

    async def _rebalance_plan(
        self,
        schemes: list[SchemeHolding],
        overlap_matrix: list[FundOverlap],
        risk_profile: str,
        investment_horizon_years: int,
    ) -> list[RebalancingAction]:
        prompt_payload = {
            "risk_profile": risk_profile,
            "investment_horizon_years": investment_horizon_years,
            "schemes": [s.model_dump() for s in schemes],
            "overlap_matrix": [o.model_dump() for o in overlap_matrix],
            "instruction": "Return structured rebalancing actions only.",
        }

        llm_result = None
        try:
            llm_result = await asyncio.wait_for(
                self.llm.safe_generate_json(
                    "Generate a concise portfolio rebalancing plan JSON from: " + str(prompt_payload),
                    NarrativeActions,
                ),
                timeout=settings.rebalancing_llm_timeout_seconds,
            )
        except asyncio.TimeoutError:
            logger.warning(
                "Rebalancing LLM timed out after %ss; using deterministic fallback",
                settings.rebalancing_llm_timeout_seconds,
            )
        except Exception as exc:
            logger.warning("Rebalancing LLM call failed; using deterministic fallback: %s", exc)

        if llm_result and llm_result.actions:
            return llm_result.actions

        return self._fallback_rebalance(schemes, overlap_matrix)

    def _fallback_rebalance(
        self,
        schemes: list[SchemeHolding],
        overlap_matrix: list[FundOverlap],
    ) -> list[RebalancingAction]:
        actions: list[RebalancingAction] = []

        high_overlap = [o for o in overlap_matrix if o.overlapPercent > 60]
        for item in high_overlap[:2]:
            actions.append(
                RebalancingAction(
                    action="sell",
                    schemeName=item.fund2,
                    reason=f"Overlap with {item.fund1} is {item.overlapPercent:.1f}% (>60%).",
                    priority="high",
                )
            )

        has_index = any("index" in s.schemeName.lower() or "nifty" in s.schemeName.lower() for s in schemes)
        if not has_index:
            actions.append(
                RebalancingAction(
                    action="buy",
                    schemeName="Nifty 50 Index Fund",
                    reason="Add low-cost index core exposure.",
                    priority="medium",
                )
            )

        has_debt = any((s.category or "").lower() == "debt" for s in schemes)
        if not has_debt:
            actions.append(
                RebalancingAction(
                    action="buy",
                    schemeName="Short Duration Debt Fund",
                    reason="Introduce debt allocation for stability.",
                    priority="medium",
                )
            )

        if not actions:
            actions.append(
                RebalancingAction(
                    action="hold",
                    schemeName="Portfolio",
                    reason="No major overlap or structural issues detected.",
                    priority="low",
                )
            )
        return actions

    def _build_summary_text(
        self,
        schemes: list[SchemeHolding],
        overall_xirr: float,
        benchmark: float,
        expense_drag: float,
        overlap_matrix: list[FundOverlap],
    ) -> str:
        high_overlap_count = sum(1 for o in overlap_matrix if o.overlapPercent > 60)
        comparison = "outperforming" if overall_xirr >= benchmark else "underperforming"
        return (
            f"Portfolio XIRR is {overall_xirr:.2f}% vs benchmark {benchmark:.2f}% ({comparison}). "
            f"Estimated annual expense drag is Rs {expense_drag:,.0f}. "
            f"Detected {high_overlap_count} high-duplication fund pairs above 60% overlap."
        )
