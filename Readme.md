# 🧠 AI Money Mentor

> A personalized financial intelligence platform powered by multi-agent AI — making quality financial advisory accessible to the 95% of Indians without a structured financial plan.

---

## 📌 Overview

AI Money Mentor is a hybrid multi-layer financial platform that combines deterministic finance math with agentic AI orchestration. It provides:

- **Portfolio X-Ray** — Mutual fund analysis, XIRR, overlap matrix, expense drag
- **Tax Wizard** — Old vs. new regime comparison for FY 2025-26, missed deductions, tax-saving rankings
- **FIRE Planner** — Corpus targets, SIP requirements, glide-path allocation, emergency fund & insurance gap analysis
- **Agent Monitor** — Real-time observability into every agentic run and step

---

## 🏗️ Architecture

The system follows a **hybrid multi-layer architecture** separating frontend presentation, API gatewaying, and deep agentic orchestration.

| Frontend | API Gateway | Agent Runtime | Persistence | AI + Data |
|---|---|---|---|---|
| React + Vite | Express 5 | FastAPI + LangGraph | PostgreSQL + Redis | Gemini + AMFI APIs |

### Data Flow
- **Frontend** (React/Vite) communicates exclusively with the Express gateway via HTTPS JSON.
- **Express Gateway** validates requests and forwards to the agent-runtime over internal REST.
- **Agent Runtime** communicates with Gemini, market data APIs, Redis cache, and PostgreSQL audit tables.

This separation keeps frontend contracts stable while backend intelligence scales independently.

---

## 🤖 Agent Roles

The agent runtime hosts **five specialized agents** coordinated by a central **Orchestrator** (LangGraph).

| Agent | Responsibility | Primary Tools | Fallback |
|---|---|---|---|
| **Document Parser Agent** | Parses CAMS/KFintech CAS and Form 16 PDFs into structured JSON | pdfplumber, camelot, pdf2image, pytesseract | LLM-assisted extraction on low confidence |
| **MF X-Ray Agent** | Computes XIRR, fund overlap matrix, expense drag; fetches live NAV & TER | AMFI/NAV/Holdings APIs, mfapi.in | Deterministic rebalancing plan |
| **Tax Engine Agent** | Old vs new regime computation; detects missed deductions; ranks tax-saving options | Slab Engine (deterministic) | Pure rule-based, no LLM dependency |
| **FIRE Math Agent** | Computes FIRE corpus, SIP requirement, glide-path, emergency fund & insurance gap | Math engine (deterministic) | Returns corpus with warning flags |
| **Narrative Nodes (Gemini)** | Converts deterministic outputs into concise, schema-validated action narratives | gemini-2.0-flash | Skipped if timeout is breached |

### Orchestrator
The Orchestrator (LangGraph) receives the task type from the Express gateway, selects and sequences the appropriate agents, manages per-step timeouts via `asyncio.wait_for()`, and hands off the merged output to the **Result Assembler**, which appends `agentRunId` and `processingWarnings`.

---

## 🔀 API Endpoints & Agent Chains

| User Action | Public API Endpoint | Internal Agent Chain |
|---|---|---|
| Portfolio PDF Upload | `POST /api/portfolio/upload` | DocumentParserAgent → MFXRayAgent → RebalanceNarrativeNode → ResultAssembler |
| Portfolio JSON Analyze | `POST /api/portfolio/analyze` | MFXRayAgent → RebalanceNarrativeNode → ResultAssembler |
| Tax PDF Upload | `POST /api/tax/upload` | DocumentParserAgent(Form16) → TaxEngineAgent → TaxRecommendationNode → ResultAssembler |
| Tax JSON Analyze | `POST /api/tax/analyze` | TaxEngineAgent → TaxRecommendationNode → ResultAssembler |
| FIRE Planning Input | `POST /api/fire/plan` | FireMathAgent → FireNarrativeNode → ResultAssembler |
| Agent Run Monitoring | `GET /api/agents/runs/:id` | Direct read from agent_runs + agent_steps (PostgreSQL) |

---

## 🛠️ Tool Integrations

### Runtime & Orchestration
- Async-first execution with per-step timeouts via `asyncio.wait_for()`
- **FastAPI** for runtime endpoints with Pydantic v2 strict schema validation
- **LangGraph** for chain orchestration and step sequencing

### Document Parsing
- `pdfplumber` + `camelot` — structured table/text extraction from CAS PDFs
- `pdf2image` + `pytesseract` — OCR fallback for scanned and image-only PDFs
- LLM-assisted extraction as final fallback when deterministic confidence threshold is not met

### AI & External Data
- **Gemini API:** `gemini-2.0-flash` (configurable via `GEMINI_MODEL`)
- **AMFI / mfapi.in:** Live NAV, TER, and benchmark data
- **Market Data APIs:** Holdings overlap matrix built from scheme-level holdings data

### Persistence & Cache
- **Redis:** Keyed by `sha256(file_bytes)` + task type, TTL = 1 hour
- **PostgreSQL:** `agent_runs`, `agent_steps`, `portfolio_analyses`, `tax_analyses`, `fire_plans`

### Frontend & API Layer
- OpenAPI spec + Orval codegen for type-safe React Query hooks
- Zod (zod/v4) + drizzle-zod for runtime schema validation end-to-end
- Express 5 gateway validates request shape before forwarding to agent-runtime

---

## 🛡️ Error Handling & Resilience

The system is designed for **graceful degradation** — a failed non-critical step never surfaces a hard 500 when deterministic results are available.

| Layer | Strategy |
|---|---|
| **Input Validation** | Express gateway validates request shape and required fields; malformed requests return descriptive 4xx errors |
| **Per-Step Timeout** | Each agent step is wrapped with `asyncio.wait_for()`; a timeout marks the step failed without crashing the entire run |
| **Retry + Backoff** | External API calls (Gemini, market data) use exponential backoff; LLM narrative nodes have a short configurable timeout (`REBALANCING_LLM_TIMEOUT_SECONDS`) |
| **Parsing Fallback** | Three-tier extraction: deterministic → OCR → LLM-assisted; each tier activates only when the previous tier's confidence is insufficient |
| **Partial Success** | Non-critical step failures return available deterministic results with a `processingWarnings` field; run status is marked `partial_success` |
| **Observability** | Every run and step is persisted with timestamps, retry counts, and error text; viewable via the Agent Monitor UI |

---

## 🐳 Deployment

Five Docker Compose services form the complete deployment unit:

| Service | Stack | Role |
|---|---|---|
| `frontend` | React + Vite (Node 24) | Serves the React SPA (Portfolio X-Ray, Tax Wizard, FIRE Planner, Agent Monitor) |
| `api-server` | Express 5 (Node 24, TS 5.9) | Public API gateway — validates, routes, and proxies to agent-runtime |
| `agent-runtime` | FastAPI + LangGraph (Python) | Orchestrates multi-agent workflows; calls Gemini and market data APIs |
| `postgres` | postgres:16-alpine | Persistent storage for agent_runs, agent_steps, analysis results |
| `redis` | redis:7-alpine | Short-lived SHA-keyed cache (TTL 1hr) for parsed documents and market data |

### Environment Variables
```env
DATABASE_URL=
REDIS_URL=
AGENT_RUNTIME_URL=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
REBALANCING_LLM_TIMEOUT_SECONDS=
```

### Health Checks
- Express Gateway: `GET /api/healthz`
- Agent Runtime: `GET /healthz`

---

## ⚙️ Getting Started
```bash
# Clone the repository
git clone https://github.com/your-org/ai-money-mentor.git
cd ai-money-mentor

# Copy and configure environment variables
cp .env.example .env

# Start all services
docker compose up --build
```

---

## 🧭 Design Rationale

| Decision | Rationale |
|---|---|
| **Deterministic Core** | Finance math (tax, XIRR, FIRE) is always deterministic — AI enriches but never overrides numbers |
| **Agentic Orchestration** | LangGraph enables retry, branching, and fallback without cascading failures |
| **Document Intelligence** | CAS PDF and Form 16 parsing handles scanned, digital, and edge-case documents |
| **Audit & Monitorability** | Every run is fully logged and queryable via the Agent Monitor UI for trust and transparency |
| **Backward-Compatible APIs** | Express gateway contracts remain stable while the Python agent-runtime evolves — frontend never breaks during backend upgrades |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
