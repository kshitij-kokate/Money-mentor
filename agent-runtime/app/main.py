from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .agents.document_parser import DocumentParserAgent
from .agents.mf_xray import MFXRayAgent
from .cache import CacheStore
from .config import settings
from .db import AuditStore, safe_close
from .logging import configure_logging, logger
from .models import FirePlanRequest, PdfUploadRequest, PortfolioAnalyzeRequest, TaxAnalyzeRequest
from .orchestrator import AgentOrchestrator
from .services.llm import GeminiService
from .services.market_data import MarketDataService

configure_logging()

app = FastAPI(title="AI Money Mentor Agent Runtime", version="1.0.0")


class AppContainer:
    def __init__(self) -> None:
        self.cache = CacheStore(settings.redis_url)
        self.audit = AuditStore(settings.database_url)
        self.llm = GeminiService()
        self.market_data = MarketDataService()
        self.parser = DocumentParserAgent(
            cache=self.cache,
            llm=self.llm,
            cache_ttl_seconds=settings.parser_cache_ttl_seconds,
        )
        self.mf_xray = MFXRayAgent(market_data=self.market_data, llm=self.llm)
        self.orchestrator = AgentOrchestrator(
            parser_agent=self.parser,
            mf_agent=self.mf_xray,
            llm=self.llm,
            audit_store=self.audit,
        )


container = AppContainer()


@app.on_event("startup")
async def startup_event() -> None:
    await container.audit.connect()
    if not container.llm.configured:
        logger.warning(
            "Gemini is not configured. LLM-assisted parsing and narrative generation are disabled. "
            "Set GEMINI_API_KEY to enable full agent capabilities."
        )
    logger.info("agent-runtime started")


@app.on_event("shutdown")
async def shutdown_event() -> None:
    await safe_close(container.audit)
    await container.cache.close()
    await container.market_data.close()


@app.get("/healthz")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/portfolio/upload")
async def portfolio_upload(request: PdfUploadRequest) -> dict:
    try:
        return await container.orchestrator.run("portfolio_upload", request.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Portfolio upload failed: {exc}") from exc


@app.post("/v1/portfolio/analyze")
async def portfolio_analyze(request: PortfolioAnalyzeRequest) -> dict:
    try:
        return await container.orchestrator.run("portfolio_analyze", request.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Portfolio analysis failed: {exc}") from exc


@app.post("/v1/tax/upload")
async def tax_upload(request: PdfUploadRequest) -> dict:
    try:
        return await container.orchestrator.run("tax_upload", request.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tax upload failed: {exc}") from exc


@app.post("/v1/tax/analyze")
async def tax_analyze(request: TaxAnalyzeRequest) -> dict:
    try:
        return await container.orchestrator.run("tax_analyze", request.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tax analysis failed: {exc}") from exc


@app.post("/v1/fire/plan")
async def fire_plan(request: FirePlanRequest) -> dict:
    try:
        return await container.orchestrator.run("fire_plan", request.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"FIRE planning failed: {exc}") from exc


@app.get("/v1/agent-runs")
async def list_agent_runs(limit: int = 20) -> dict:
    runs = await container.audit.list_runs(limit=limit)
    return {"runs": runs}


@app.get("/v1/agent-runs/{run_id}")
async def get_agent_run(run_id: str) -> dict:
    details = await container.audit.get_run_details(run_id)
    if details is None:
        raise HTTPException(status_code=404, detail=f"Agent run not found: {run_id}")
    return details
