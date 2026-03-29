# Workspace

## Overview

AI Money Mentor — a personalized financial intelligence platform built for ET AI Hackathon 2026 (PS 9). Solves the gap where 95% of Indians have no financial plan and quality advice is locked behind high-cost advisors.

## Stack

- **Monorepo tool**: Yarn workspaces
- **Node.js version**: 24
- **Package manager**: yarn
- **TypeScript version**: 5.9
- **API framework**: Express 5
- **Database**: PostgreSQL + Drizzle ORM
- **Validation**: Zod (`zod/v4`), `drizzle-zod`
- **API codegen**: Orval (from OpenAPI spec)
- **Build**: esbuild (ESM bundle)
- **AI**: Gemini (`gemini-2.0-flash`) via Python agent runtime
- **Agent runtime**: Python FastAPI + LangGraph (`agent-runtime/`)

## Features

1. **MF Portfolio X-Ray** — Upload CAMS/KFintech PDF → instant XIRR, fund overlap analysis, expense drag, AI-powered rebalancing plan
2. **Tax Wizard** — Upload Form 16 → old vs new regime comparison, missed deductions (80C/80D/HRA/NPS), ranked tax-saving instruments
3. **FIRE Path Planner** — Age/income/goals → month-by-month SIP roadmap, asset allocation shifts, goal tracking, gap analysis

## Structure

```text
artifacts-monorepo/
├── artifacts/
│   ├── api-server/         # Express API server (all backend routes)
│   └── money-mentor/       # React+Vite frontend (previewPath: /)
├── lib/                    # Shared libraries
│   ├── api-spec/           # OpenAPI spec + Orval codegen config
│   ├── api-client-react/   # Generated React Query hooks
│   ├── api-zod/            # Generated Zod schemas from OpenAPI
│   └── db/                 # Drizzle ORM schema + DB connection
├── tsconfig.base.json
├── tsconfig.json
└── package.json
```

## API Routes (Express at /api)

- `GET /api/healthz` — Health check
- `POST /api/portfolio/upload` — Upload CAMS PDF (base64), returns full analysis
- `POST /api/portfolio/analyze` — Analyze pre-parsed scheme data
- `POST /api/tax/upload` — Upload Form 16 PDF (base64), returns tax analysis
- `POST /api/tax/analyze` — Analyze pre-structured tax data
- `POST /api/fire/plan` — Generate FIRE path plan
- `GET /api/market/nav/:isin` — Get current NAV for a mutual fund ISIN

Express now acts as a gateway and forwards portfolio/tax/fire execution to the internal Python `agent-runtime` service.

## Database Tables (PostgreSQL via Drizzle)

- `portfolio_analyses` — Stores portfolio analysis results with AI insights
- `tax_analyses` — Stores tax analysis results
- `fire_plans` — Stores FIRE plan results

## Key Services

- `artifacts/api-server/src/services/xirr.ts` — XIRR calculation using Newton-Raphson
- `artifacts/api-server/src/services/taxRules.ts` — Indian tax slab calculations (Old/New regime, FY2024-25)
- `artifacts/api-server/src/services/marketData.ts` — Live NAV fetching from mfapi.in + fund overlap estimation
- `artifacts/api-server/src/services/agentRuntime.ts` — Gateway client to internal LangGraph runtime

## AI Integration

Uses Gemini through `agent-runtime` for structured, schema-validated outputs.
Environment vars: `AGENT_RUNTIME_URL`, `GEMINI_API_KEY`, and `GEMINI_MODEL`.

## Frontend Pages

- `/` — Home (hero + feature overview)
- `/portfolio` — MF Portfolio X-Ray (upload + dashboard with demo data)
- `/tax` — Tax Wizard (upload + regime comparison with demo data)
- `/fire` — FIRE Path Planner (input form + SIP roadmap + corpus projection chart)

## TypeScript & Composite Projects

Every package extends `tsconfig.base.json` which sets `composite: true`. Root `tsconfig.json` lists lib packages as project references.

## Start-Up Commands

-** docker compose -d --build **
