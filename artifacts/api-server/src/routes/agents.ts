import { Router, type IRouter, type Request, type Response } from "express";
import { getAgentRuntime } from "../services/agentRuntime.js";

interface AgentRunSummary {
  id: string;
  request_id: string;
  task_type: string;
  status: string;
  error_message: string | null;
  warnings: string[];
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
}

interface AgentStep {
  id: number;
  step_name: string;
  status: string;
  retries: number;
  summary: string | null;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

interface AgentRunDetailsResponse {
  run: AgentRunSummary;
  steps: AgentStep[];
}

interface AgentRunsResponse {
  runs: AgentRunSummary[];
}

const router: IRouter = Router();

router.get("/runs", async (req: Request, res: Response) => {
  try {
    const parsedLimit = Number(req.query["limit"]);
    const limit = Number.isFinite(parsedLimit) ? Math.max(1, Math.min(100, parsedLimit)) : 20;
    const result = await getAgentRuntime<AgentRunsResponse>(`/v1/agent-runs?limit=${limit}`);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Agent runs list error");
    res.status(500).json({ error: "internal_error", message: "Failed to fetch agent runs" });
  }
});

router.get("/runs/:runId", async (req: Request, res: Response) => {
  try {
    const runIdParam = req.params["runId"];
    const runId = Array.isArray(runIdParam) ? runIdParam[0] : runIdParam;
    if (!runId) {
      res.status(400).json({ error: "validation_error", message: "runId is required" });
      return;
    }

    const result = await getAgentRuntime<AgentRunDetailsResponse>(`/v1/agent-runs/${encodeURIComponent(runId)}`);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Agent run details error");
    res.status(500).json({ error: "internal_error", message: "Failed to fetch agent run details" });
  }
});

export default router;
