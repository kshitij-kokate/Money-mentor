import { logger } from "../lib/logger.js";

const DEFAULT_AGENT_RUNTIME_URL = "http://agent-runtime:8000";
const REQUEST_TIMEOUT_MS = 60_000;

type AgentRuntimePostPath =
  | "/v1/portfolio/upload"
  | "/v1/portfolio/analyze"
  | "/v1/tax/upload"
  | "/v1/tax/analyze"
  | "/v1/fire/plan";

type AgentRuntimeGetPath = `/v1/agent-runs${string}`;

function getAgentRuntimeBaseUrl(): string {
  const value = process.env["AGENT_RUNTIME_URL"] ?? DEFAULT_AGENT_RUNTIME_URL;
  return value.replace(/\/$/, "");
}

async function requestAgentRuntime<T>(
  method: "GET" | "POST",
  path: string,
  payload?: unknown,
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch(`${getAgentRuntimeBaseUrl()}${path}`, {
      method,
      headers:
        method === "POST"
          ? {
              "content-type": "application/json",
            }
          : undefined,
      body: method === "POST" ? JSON.stringify(payload) : undefined,
      signal: controller.signal,
    });

    const contentType = response.headers.get("content-type") ?? "";
    const responseBody = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      logger.error(
        { path, status: response.status, body: responseBody },
        "agent-runtime call failed",
      );
      const detail =
        typeof responseBody === "string"
          ? responseBody
          : (responseBody as Record<string, unknown>)?.["detail"];
      throw new Error(
        `agent-runtime returned ${response.status}: ${String(detail ?? "unknown error")}`,
      );
    }

    return responseBody as T;
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("agent-runtime request timed out");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function callAgentRuntime<T>(
  path: AgentRuntimePostPath,
  payload: unknown,
): Promise<T> {
  return requestAgentRuntime<T>("POST", path, payload);
}

export async function getAgentRuntime<T>(path: AgentRuntimeGetPath): Promise<T> {
  return requestAgentRuntime<T>("GET", path);
}
