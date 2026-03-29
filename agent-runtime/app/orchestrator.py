from __future__ import annotations

import asyncio
import base64
import datetime as dt
from typing import Any, TypedDict
from uuid import uuid4

from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from .agents.document_parser import DocumentParserAgent
from .agents.mf_xray import MFXRayAgent
from .config import settings
from .db import AuditStore
from .logging import logger
from .models import (
    FireNarrative,
    FirePlanRequest,
    PortfolioAnalyzeRequest,
    RebalancingAction,
    SchemeHolding,
    TaxAnalyzeRequest,
    TaxNarrative,
)
from .services.fire_engine import generate_fire_plan
from .services.llm import GeminiService
from .services.tax_engine import TaxInput, build_tax_analysis
from .services.utils import sha256_hex


class AgentState(TypedDict):
    request_id: str
    run_id: str
    task_type: str
    input_hash: str
    payload: dict[str, Any]
    artifacts: dict[str, Any]
    warnings: list[str]
    errors: list[dict[str, str]]
    partial_results: dict[str, Any]
    final_result: dict[str, Any] | None


class AgentOrchestrator:
    def __init__(
        self,
        parser_agent: DocumentParserAgent,
        mf_agent: MFXRayAgent,
        llm: GeminiService,
        audit_store: AuditStore,
    ) -> None:
        self.parser_agent = parser_agent
        self.mf_agent = mf_agent
        self.llm = llm
        self.audit_store = audit_store
        self._graphs: dict[str, Any] = {
            "portfolio_upload": self._build_portfolio_upload_graph(),
            "portfolio_analyze": self._build_portfolio_analyze_graph(),
            "tax_upload": self._build_tax_upload_graph(),
            "tax_analyze": self._build_tax_analyze_graph(),
            "fire_plan": self._build_fire_graph(),
        }

    async def run(self, task_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        if task_type not in self._graphs:
            raise ValueError(f"Unsupported task_type {task_type}")

        input_hash = self._calculate_input_hash(task_type, payload)
        request_id = str(uuid4())
        run_id = await self.audit_store.start_run(request_id, task_type, input_hash)

        initial_state: AgentState = {
            "request_id": request_id,
            "run_id": run_id,
            "task_type": task_type,
            "input_hash": input_hash,
            "payload": payload,
            "artifacts": {},
            "warnings": [],
            "errors": [],
            "partial_results": {},
            "final_result": None,
        }

        graph = self._graphs[task_type]
        final_state: AgentState = await graph.ainvoke(initial_state)

        result = final_state["final_result"] or self._build_fallback_result(task_type, final_state)

        status = "success"
        error_message = None
        if final_state["errors"]:
            status = "partial_success" if result is not None else "failed"
            error_message = final_state["errors"][0]["error"]

        await self.audit_store.finish_run(run_id, status, final_state["warnings"], error_message)

        if result is None:
            raise RuntimeError(error_message or "Agent chain did not produce a result")

        # Persist final analysis payloads when tables are present.
        if task_type.startswith("portfolio"):
            await self.audit_store.persist_portfolio_analysis(request_id, input_hash, result)
        elif task_type.startswith("tax"):
            await self.audit_store.persist_tax_analysis(request_id, result)
        elif task_type == "fire_plan":
            await self.audit_store.persist_fire_plan(request_id, result)

        return result

    def _calculate_input_hash(self, task_type: str, payload: dict[str, Any]) -> str:
        if "pdfBase64" in payload and isinstance(payload.get("pdfBase64"), str):
            try:
                raw = base64.b64decode(payload["pdfBase64"])
                return sha256_hex(raw)
            except Exception:
                pass
        return sha256_hex(f"{task_type}:{payload}".encode("utf-8", errors="ignore"))

    async def _run_step(self, state: AgentState, step_name: str, step_coro: Any) -> Any:
        step_id = await self.audit_store.log_step_start(state["run_id"], step_name)
        try:
            result = await asyncio.wait_for(step_coro, timeout=settings.node_timeout_seconds)
            await self.audit_store.log_step_finish(step_id, "success", summary="completed", retries=0)
            return result
        except Exception as exc:
            error_message = str(exc).strip() or repr(exc) or exc.__class__.__name__
            await self.audit_store.log_step_finish(step_id, "error", summary="failed", error_message=error_message)
            state["warnings"] = [*state["warnings"], f"{step_name} failed: {error_message}"]
            state["errors"] = [*state["errors"], {"step": step_name, "error": error_message}]
            logger.exception("Step %s failed for run %s", step_name, state["run_id"])
            return None

    async def _node_parse_portfolio(self, state: AgentState) -> dict[str, Any]:
        raw = base64.b64decode(state["payload"]["pdfBase64"])
        cache_key = f"parser:portfolio:{state['input_hash']}"
        outcome = await self._run_step(state, "DocumentParserAgent", self.parser_agent.parse_portfolio_pdf(raw, cache_key))
        if outcome is None:
            return {}
        warnings = [*state["warnings"], *outcome.warnings]
        return {
            "warnings": warnings,
            "artifacts": {**state["artifacts"], "parsed_portfolio": outcome.result.model_dump(mode="json")},
            "partial_results": {**state["partial_results"], "parsed_portfolio": outcome.result.model_dump(mode="json")},
        }

    async def _node_parse_form16(self, state: AgentState) -> dict[str, Any]:
        raw = base64.b64decode(state["payload"]["pdfBase64"])
        cache_key = f"parser:form16:{state['input_hash']}"
        outcome = await self._run_step(state, "DocumentParserAgent(Form16)", self.parser_agent.parse_form16_pdf(raw, cache_key))
        if outcome is None:
            return {}
        warnings = [*state["warnings"], *outcome.warnings]
        return {
            "warnings": warnings,
            "artifacts": {**state["artifacts"], "parsed_form16": outcome.result.model_dump(mode="json")},
            "partial_results": {**state["partial_results"], "parsed_form16": outcome.result.model_dump(mode="json")},
        }

    async def _node_mf_xray(self, state: AgentState) -> dict[str, Any]:
        if state["task_type"] == "portfolio_upload":
            source = state["artifacts"].get("parsed_portfolio", {})
            schemes = [SchemeHolding.model_validate(s) for s in source.get("schemes", [])]
            if not schemes:
                raise ValueError("No portfolio schemes available after document parsing")
        else:
            request = PortfolioAnalyzeRequest.model_validate(state["payload"])
            schemes = request.schemes

        risk_profile = state["payload"].get("riskProfile", "moderate")
        horizon = int(state["payload"].get("investmentHorizonYears", 10))

        result = await self._run_step(
            state,
            "MFXRayAgent",
            self.mf_agent.analyze(schemes, risk_profile=risk_profile, investment_horizon_years=horizon),
        )
        if result is None:
            return {}
        return {
            "partial_results": {**state["partial_results"], "portfolio_result": result.model_dump(mode="json")}
        }

    async def _node_rebalance_narrative(self, state: AgentState) -> dict[str, Any]:
        portfolio_result = state["partial_results"].get("portfolio_result")
        if not portfolio_result:
            return {}

        overlap_count = sum(1 for row in portfolio_result.get("overlapMatrix", []) if row.get("overlapPercent", 0) > 60)
        prompt = (
            "You are a mutual fund advisor assistant. Return only JSON with key 'actions' list. "
            f"Portfolio has {len(portfolio_result.get('schemes', []))} schemes and {overlap_count} high-overlap pairs. "
            "Give concise buy/sell/switch/hold actions with reason and priority."
        )

        llm_actions = await self._run_step(state, "RebalanceNarrativeNode", self.llm.safe_generate_json(prompt, RebalancingPlanEnvelope))
        if llm_actions and llm_actions.actions:
            portfolio_result["rebalancingPlan"] = [a.model_dump(mode="json") for a in llm_actions.actions]

        return {
            "partial_results": {**state["partial_results"], "portfolio_result": portfolio_result}
        }

    async def _node_tax_engine(self, state: AgentState) -> dict[str, Any]:
        if state["task_type"] == "tax_upload":
            parsed = state["artifacts"].get("parsed_form16", {})
            payload = {
                "grossSalary": parsed.get("grossSalary", 0),
                "basicSalary": parsed.get("basicSalary", 0),
                "hraReceived": parsed.get("hraReceived", 0),
                "specialAllowance": parsed.get("specialAllowance", 0),
                "tdsDeducted": parsed.get("tdsDeducted", 0),
                "employerPf": parsed.get("employerPf", 0),
                "employeePf": parsed.get("employeePf", 0),
                "declared80c": parsed.get("declared80c", 0),
                "declared80d": parsed.get("declared80d", 0),
                "declaredHraExemption": parsed.get("declaredHraExemption", 0),
                "financialYear": parsed.get("financialYear", "2025-26"),
                "riskProfile": state["payload"].get("riskProfile", "moderate"),
                "liquidityNeed": state["payload"].get("liquidityNeed", "medium"),
                "otherDeductions": {},
            }
        else:
            req = TaxAnalyzeRequest.model_validate(state["payload"])
            payload = req.model_dump(mode="json")

        tax_input = TaxInput(
            gross_salary=float(payload["grossSalary"]),
            basic_salary=float(payload.get("basicSalary") or payload["grossSalary"] * 0.4),
            hra_received=float(payload.get("hraReceived") or payload["grossSalary"] * 0.2),
            tds_deducted=float(payload.get("tdsDeducted") or 0),
            employer_pf=float(payload.get("employerPf") or 0),
            employee_pf=float(payload.get("employeePf") or 0),
            declared_80c=float(payload.get("declared80c") or 0),
            declared_80d=float(payload.get("declared80d") or 0),
            declared_hra_exemption=float(payload.get("declaredHraExemption") or 0),
            financial_year=str(payload.get("financialYear") or "2025-26"),
            other_deductions=payload.get("otherDeductions") or {},
            risk_profile=str(payload.get("riskProfile") or "moderate"),
            liquidity_need=str(payload.get("liquidityNeed") or "medium"),
        )

        result = await self._run_step(
            state,
            "TaxEngineAgent",
            asyncio.to_thread(build_tax_analysis, tax_input, "Generating recommendation..."),
        )
        if result is None:
            return {}

        return {"partial_results": {**state["partial_results"], "tax_result": result.model_dump(mode="json")}}

    async def _node_tax_recommendation(self, state: AgentState) -> dict[str, Any]:
        tax_result = state["partial_results"].get("tax_result")
        if not tax_result:
            return {}

        prompt = (
            "You are an Indian tax planner assistant. Return JSON with 'summary' and 'actionItems'. "
            f"Tax result context: {tax_result}"
        )
        narrative = await self._run_step(state, "TaxRecommendationNode", self.llm.safe_generate_json(prompt, TaxNarrative))
        if narrative:
            summary = narrative.summary
            if narrative.actionItems:
                summary = summary + " Action items: " + "; ".join(narrative.actionItems)
            tax_result["aiInsights"] = summary
        return {"partial_results": {**state["partial_results"], "tax_result": tax_result}}

    async def _node_fire_math(self, state: AgentState) -> dict[str, Any]:
        req = FirePlanRequest.model_validate(state["payload"])
        result = await self._run_step(
            state,
            "FireMathAgent",
            asyncio.to_thread(build_fire_plan_safe, req),
        )
        if result is None:
            return {}
        return {"partial_results": {**state["partial_results"], "fire_result": result}}

    async def _node_fire_narrative(self, state: AgentState) -> dict[str, Any]:
        fire_result = state["partial_results"].get("fire_result")
        if not fire_result:
            return {}

        prompt = (
            "You are a personal finance mentor. Return JSON with summary and priorityActions. "
            "Include educational disclaimer language."
            f" Context: {fire_result}"
        )
        narrative = await self._run_step(state, "FireNarrativeNode", self.llm.safe_generate_json(prompt, FireNarrative))
        disclaimer = "This is educational content, not investment advice."
        if narrative:
            text = narrative.summary
            if narrative.priorityActions:
                text += " Priority actions: " + "; ".join(narrative.priorityActions)
            fire_result["aiInsights"] = f"{text} {disclaimer}".strip()
        else:
            fire_result["aiInsights"] = f"{fire_result.get('aiInsights', '')} {disclaimer}".strip()

        return {"partial_results": {**state["partial_results"], "fire_result": fire_result}}

    async def _node_result_assembler(self, state: AgentState) -> dict[str, Any]:
        result = (
            state["partial_results"].get("portfolio_result")
            or state["partial_results"].get("tax_result")
            or state["partial_results"].get("fire_result")
        )
        if not result:
            return {"final_result": None}

        result["agentRunId"] = state["run_id"]
        result["processingWarnings"] = state["warnings"]
        return {"final_result": result}

    def _build_fallback_result(self, task_type: str, state: AgentState) -> dict[str, Any] | None:
        if task_type.startswith("portfolio"):
            parsed = state["artifacts"].get("parsed_portfolio", {})
            schemes = parsed.get("schemes", [])
            total_invested = float(
                parsed.get("totalInvested")
                or sum(float((s or {}).get("purchaseCost") or 0) for s in schemes)
            )
            total_current = float(
                sum(float((s or {}).get("currentValue") or (s or {}).get("purchaseCost") or 0) for s in schemes)
            )
            return {
                "schemes": schemes,
                "totalInvested": total_invested,
                "totalCurrentValue": total_current,
                "overallXirr": 0.0,
                "benchmarkXirr": 14.2,
                "expenseRatioDrag": 0.0,
                "overlapMatrix": [],
                "rebalancingPlan": [
                    {
                        "action": "hold",
                        "schemeName": "Portfolio",
                        "reason": "Advanced analysis unavailable due to transient backend issues.",
                        "priority": "low",
                    }
                ],
                "aiInsights": "Portfolio parsing completed, but advanced analysis failed. Review processingWarnings.",
                "asOfDate": parsed.get("asOfDate") or dt.date.today().isoformat(),
                "investorName": parsed.get("investorName"),
                "agentRunId": state["run_id"],
                "processingWarnings": state["warnings"],
            }

        if task_type.startswith("tax"):
            parsed = state["artifacts"].get("parsed_form16", {})
            gross_salary = float(state["payload"].get("grossSalary") or parsed.get("grossSalary") or 0)
            fy = str(state["payload"].get("financialYear") or parsed.get("financialYear") or "2025-26")
            empty_regime = {
                "grossIncome": gross_salary,
                "totalDeductions": 0.0,
                "taxableIncome": gross_salary,
                "taxBeforeRebate": 0.0,
                "rebate87a": 0.0,
                "surcharge": 0.0,
                "cess": 0.0,
                "totalTax": 0.0,
                "effectiveTaxRate": 0.0,
                "deductionBreakdown": {},
            }
            return {
                "financialYear": fy,
                "grossSalary": gross_salary,
                "oldRegime": empty_regime,
                "newRegime": empty_regime,
                "recommendation": "new",
                "taxSavings": 0.0,
                "missedDeductions": [],
                "taxSavingInstruments": [],
                "aiInsights": "Tax parsing completed, but advanced analysis failed. Review processingWarnings.",
                "agentRunId": state["run_id"],
                "processingWarnings": state["warnings"],
            }

        if task_type == "fire_plan":
            payload = state["payload"]
            current_age = int(payload.get("currentAge") or 0)
            retirement_age = int(payload.get("retirementAge") or current_age)
            return {
                "currentAge": current_age,
                "retirementAge": retirement_age,
                "fireCorpusNeeded": 0.0,
                "currentCorpus": float(payload.get("existingCorpus") or 0),
                "monthlyInvestmentRequired": 0.0,
                "projectedCorpusAtRetirement": float(payload.get("existingCorpus") or 0),
                "yearsToRetirement": max(retirement_age - current_age, 0),
                "sipRoadmap": [],
                "assetAllocationPlan": [],
                "goalProgress": [],
                "emergencyFundGap": 0.0,
                "insuranceGap": 0.0,
                "taxSavingShortfall": 0.0,
                "aiInsights": "FIRE planning math failed. Review processingWarnings.",
                "agentRunId": state["run_id"],
                "processingWarnings": state["warnings"],
            }
        return None

    def _build_portfolio_upload_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("parse_document", self._node_parse_portfolio)
        graph.add_node("mf_xray", self._node_mf_xray)
        graph.add_node("rebalance_narrative", self._node_rebalance_narrative)
        graph.add_node("assemble", self._node_result_assembler)
        graph.set_entry_point("parse_document")
        graph.add_edge("parse_document", "mf_xray")
        graph.add_edge("mf_xray", "rebalance_narrative")
        graph.add_edge("rebalance_narrative", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()

    def _build_portfolio_analyze_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("mf_xray", self._node_mf_xray)
        graph.add_node("rebalance_narrative", self._node_rebalance_narrative)
        graph.add_node("assemble", self._node_result_assembler)
        graph.set_entry_point("mf_xray")
        graph.add_edge("mf_xray", "rebalance_narrative")
        graph.add_edge("rebalance_narrative", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()

    def _build_tax_upload_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("parse_form16", self._node_parse_form16)
        graph.add_node("tax_engine", self._node_tax_engine)
        graph.add_node("tax_reco", self._node_tax_recommendation)
        graph.add_node("assemble", self._node_result_assembler)
        graph.set_entry_point("parse_form16")
        graph.add_edge("parse_form16", "tax_engine")
        graph.add_edge("tax_engine", "tax_reco")
        graph.add_edge("tax_reco", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()

    def _build_tax_analyze_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("tax_engine", self._node_tax_engine)
        graph.add_node("tax_reco", self._node_tax_recommendation)
        graph.add_node("assemble", self._node_result_assembler)
        graph.set_entry_point("tax_engine")
        graph.add_edge("tax_engine", "tax_reco")
        graph.add_edge("tax_reco", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()

    def _build_fire_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("fire_math", self._node_fire_math)
        graph.add_node("fire_narrative", self._node_fire_narrative)
        graph.add_node("assemble", self._node_result_assembler)
        graph.set_entry_point("fire_math")
        graph.add_edge("fire_math", "fire_narrative")
        graph.add_edge("fire_narrative", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()


class RebalancingPlanEnvelope(BaseModel):
    summary: str = ""
    actions: list[RebalancingAction] = Field(default_factory=list)


def build_fire_plan_safe(req: FirePlanRequest) -> dict[str, Any]:
    result = generate_fire_plan(req, "Building FIRE roadmap...")
    return result.model_dump(mode="json")
