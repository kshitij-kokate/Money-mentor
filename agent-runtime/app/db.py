from __future__ import annotations

import asyncio
import json
from typing import Any

import asyncpg

from .logging import logger


class AuditStore:
    def __init__(self, database_url: str):
        self._database_url = database_url
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        if self._pool is None:
            self._pool = await asyncpg.create_pool(self._database_url, min_size=1, max_size=10)
            await self.ensure_tables()

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def ensure_tables(self) -> None:
        if self._pool is None:
            return
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                CREATE EXTENSION IF NOT EXISTS pgcrypto;

                CREATE TABLE IF NOT EXISTS agent_runs (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    request_id TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    input_hash TEXT NOT NULL,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    warnings JSONB DEFAULT '[]'::jsonb,
                    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    finished_at TIMESTAMPTZ,
                    duration_ms INTEGER
                );

                CREATE TABLE IF NOT EXISTS agent_steps (
                    id BIGSERIAL PRIMARY KEY,
                    run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
                    step_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    retries INTEGER NOT NULL DEFAULT 0,
                    summary TEXT,
                    error_message TEXT,
                    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    finished_at TIMESTAMPTZ
                );
                """
            )

    async def start_run(self, request_id: str, task_type: str, input_hash: str) -> str:
        if self._pool is None:
            raise RuntimeError("AuditStore is not connected")
        async with self._pool.acquire() as conn:
            run_id = await conn.fetchval(
                """
                INSERT INTO agent_runs(request_id, task_type, input_hash, status)
                VALUES ($1, $2, $3, 'running')
                RETURNING id::text
                """,
                request_id,
                task_type,
                input_hash,
            )
            return str(run_id)

    async def finish_run(self, run_id: str, status: str, warnings: list[str], error_message: str | None = None) -> None:
        if self._pool is None:
            return
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE agent_runs
                SET status = $2,
                    warnings = $3::jsonb,
                    error_message = $4,
                    finished_at = now(),
                    duration_ms = (EXTRACT(EPOCH FROM (now() - started_at)) * 1000)::int
                WHERE id = $1::uuid
                """,
                run_id,
                status,
                json.dumps(warnings),
                error_message,
            )

    async def log_step_start(self, run_id: str, step_name: str) -> int | None:
        if self._pool is None:
            return None
        async with self._pool.acquire() as conn:
            return await conn.fetchval(
                """
                INSERT INTO agent_steps(run_id, step_name, status)
                VALUES ($1::uuid, $2, 'running')
                RETURNING id
                """,
                run_id,
                step_name,
            )

    async def log_step_finish(
        self,
        step_id: int | None,
        status: str,
        summary: str | None,
        retries: int = 0,
        error_message: str | None = None,
    ) -> None:
        if self._pool is None or step_id is None:
            return
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE agent_steps
                SET status = $2,
                    summary = $3,
                    retries = $4,
                    error_message = $5,
                    finished_at = now()
                WHERE id = $1
                """,
                step_id,
                status,
                summary,
                retries,
                error_message,
            )

    async def get_run_details(self, run_id: str) -> dict[str, Any] | None:
        if self._pool is None:
            return None

        async with self._pool.acquire() as conn:
            run_row = await conn.fetchrow(
                """
                SELECT
                    id::text AS id,
                    request_id,
                    task_type,
                    input_hash,
                    status,
                    error_message,
                    warnings,
                    started_at,
                    finished_at,
                    duration_ms
                FROM agent_runs
                WHERE id = $1::uuid
                """,
                run_id,
            )
            if run_row is None:
                return None

            step_rows = await conn.fetch(
                """
                SELECT
                    id,
                    step_name,
                    status,
                    retries,
                    summary,
                    error_message,
                    started_at,
                    finished_at
                FROM agent_steps
                WHERE run_id = $1::uuid
                ORDER BY id ASC
                """,
                run_id,
            )

        return {
            "run": dict(run_row),
            "steps": [dict(row) for row in step_rows],
        }

    async def list_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        if self._pool is None:
            return []

        safe_limit = max(1, min(limit, 100))
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT
                    id::text AS id,
                    request_id,
                    task_type,
                    status,
                    error_message,
                    warnings,
                    started_at,
                    finished_at,
                    duration_ms
                FROM agent_runs
                ORDER BY started_at DESC
                LIMIT $1
                """,
                safe_limit,
            )
        return [dict(row) for row in rows]

    async def persist_portfolio_analysis(self, session_id: str, input_hash: str, result: dict[str, Any]) -> None:
        await self._insert_if_table_exists(
            "portfolio_analyses",
            """
            INSERT INTO portfolio_analyses(session_id, pdf_hash, parsed_data, total_value, total_invested, overall_xirr, ai_insights)
            VALUES ($1, $2, $3::jsonb, $4::numeric, $5::numeric, $6::numeric, $7)
            """,
            session_id,
            input_hash,
            json.dumps(result),
            result.get("totalCurrentValue", 0),
            result.get("totalInvested", 0),
            result.get("overallXirr", 0),
            result.get("aiInsights", ""),
        )

    async def persist_tax_analysis(self, session_id: str, result: dict[str, Any]) -> None:
        await self._insert_if_table_exists(
            "tax_analyses",
            """
            INSERT INTO tax_analyses(session_id, financial_year, gross_salary, analysis_data, recommendation, tax_savings, ai_insights)
            VALUES ($1, $2, $3::numeric, $4::jsonb, $5, $6::numeric, $7)
            """,
            session_id,
            result.get("financialYear", "2025-26"),
            result.get("grossSalary", 0),
            json.dumps(result),
            result.get("recommendation", "new"),
            result.get("taxSavings", 0),
            result.get("aiInsights", ""),
        )

    async def persist_fire_plan(self, session_id: str, result: dict[str, Any]) -> None:
        await self._insert_if_table_exists(
            "fire_plans",
            """
            INSERT INTO fire_plans(session_id, current_age, retirement_age, monthly_income, fire_corpus_needed, plan_data, ai_insights)
            VALUES ($1, $2::int, $3::int, $4::numeric, $5::numeric, $6::jsonb, $7)
            """,
            session_id,
            result.get("currentAge", 0),
            result.get("retirementAge", 0),
            result.get("monthlyIncome", 0),
            result.get("fireCorpusNeeded", 0),
            json.dumps(result),
            result.get("aiInsights", ""),
        )

    async def _insert_if_table_exists(self, table_name: str, query: str, *params: Any) -> None:
        if self._pool is None:
            return
        try:
            async with self._pool.acquire() as conn:
                exists = await conn.fetchval(
                    "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = $1)",
                    table_name,
                )
                if exists:
                    await conn.execute(query, *params)
        except Exception as exc:
            logger.warning("Skipping persistence for %s due to error: %s", table_name, exc)


async def safe_close(store: AuditStore) -> None:
    try:
        await asyncio.wait_for(store.close(), timeout=5)
    except Exception:
        logger.exception("Failed to close audit store cleanly")
