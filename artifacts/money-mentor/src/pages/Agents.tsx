import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CircleCheck,
  CircleDashed,
  LoaderCircle,
  Radar,
  ScanText,
  Sigma,
  Sparkles,
  ClipboardList,
  Search,
  Calculator,
  Flag,
} from "lucide-react";

type RunStatus = "running" | "success" | "partial_success" | "failed" | string;
type StepStatus = "running" | "success" | "error" | string;

interface AgentRunSummary {
  id: string;
  request_id: string;
  task_type: string;
  status: RunStatus;
  error_message: string | null;
  warnings: string[];
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
}

interface AgentStep {
  id: number;
  step_name: string;
  status: StepStatus;
  retries: number;
  summary: string | null;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

interface AgentRunsResponse {
  runs: AgentRunSummary[];
}

interface AgentRunDetailsResponse {
  run: AgentRunSummary;
  steps: AgentStep[];
}

interface PipelineNode {
  key: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

function asArray<T>(value: unknown): T[] {
  return Array.isArray(value) ? (value as T[]) : [];
}

function asStringArray(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.filter((item): item is string => typeof item === "string");
  }
  if (typeof value === "string" && value.trim()) {
    return [value];
  }
  return [];
}

const PIPELINES: Record<string, PipelineNode[]> = {
  portfolio_upload: [
    { key: "DocumentParserAgent", label: "Document Parser", icon: ScanText },
    { key: "MFXRayAgent", label: "MF X-Ray", icon: Radar },
    { key: "RebalanceNarrativeNode", label: "Rebalancer", icon: Sparkles },
    { key: "ResultAssembler", label: "Response", icon: ClipboardList },
  ],
  portfolio_analyze: [
    { key: "MFXRayAgent", label: "MF X-Ray", icon: Radar },
    { key: "RebalanceNarrativeNode", label: "Rebalancer", icon: Sparkles },
    { key: "ResultAssembler", label: "Response", icon: ClipboardList },
  ],
  tax_upload: [
    { key: "DocumentParserAgent(Form16)", label: "Form16 Parser", icon: Search },
    { key: "TaxEngineAgent", label: "Tax Engine", icon: Calculator },
    { key: "TaxRecommendationNode", label: "Tax Reco", icon: Sparkles },
    { key: "ResultAssembler", label: "Response", icon: ClipboardList },
  ],
  tax_analyze: [
    { key: "TaxEngineAgent", label: "Tax Engine", icon: Calculator },
    { key: "TaxRecommendationNode", label: "Tax Reco", icon: Sparkles },
    { key: "ResultAssembler", label: "Response", icon: ClipboardList },
  ],
  fire_plan: [
    { key: "FireMathAgent", label: "FIRE Math", icon: Sigma },
    { key: "FireNarrativeNode", label: "FIRE Narrative", icon: Flag },
    { key: "ResultAssembler", label: "Response", icon: ClipboardList },
  ],
};

function buildApiUrl(path: string): string {
  const base = import.meta.env.VITE_API_BASE_URL;
  return base ? `${base}${path}` : path;
}

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(buildApiUrl(path));
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

function formatTime(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleTimeString();
}

function formatDuration(durationMs: number | null): string {
  if (!durationMs || durationMs <= 0) {
    return "in progress";
  }
  if (durationMs < 1000) {
    return `${durationMs} ms`;
  }
  return `${(durationMs / 1000).toFixed(1)} s`;
}

function normalizeNodeStatus(
  nodeKey: string,
  runStatus: RunStatus | undefined,
  step: AgentStep | undefined,
): "done" | "running" | "error" | "pending" {
  if (step?.status === "success") {
    return "done";
  }
  if (step?.status === "running") {
    return "running";
  }
  if (step?.status === "error") {
    return "error";
  }

  if (nodeKey === "ResultAssembler") {
    if (runStatus === "success" || runStatus === "partial_success") {
      return "done";
    }
    if (runStatus === "failed") {
      return "error";
    }
    if (runStatus === "running") {
      return "running";
    }
  }

  return "pending";
}

export default function Agents() {
  const [runIdInput, setRunIdInput] = useState("");
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  const runsQuery = useQuery({
    queryKey: ["agent-runs-list"],
    queryFn: () => fetchJson<AgentRunsResponse>("/api/agents/runs?limit=15"),
    refetchInterval: 4000,
  });

  const runs = asArray<AgentRunSummary>(runsQuery.data?.runs);

  useEffect(() => {
    if (selectedRunId) {
      return;
    }
    const stored = window.localStorage.getItem("moneyMentor:lastAgentRunId");
    if (stored) {
      setSelectedRunId(stored);
      setRunIdInput(stored);
      return;
    }
    const latest = runs[0]?.id;
    if (latest) {
      setSelectedRunId(latest);
      setRunIdInput(latest);
    }
  }, [runs, selectedRunId]);

  const detailsQuery = useQuery({
    queryKey: ["agent-run-details", selectedRunId],
    queryFn: () => fetchJson<AgentRunDetailsResponse>(`/api/agents/runs/${selectedRunId}`),
    enabled: Boolean(selectedRunId),
    refetchInterval: (query) => {
      const status = (query.state.data as AgentRunDetailsResponse | undefined)?.run?.status;
      return status === "running" ? 1500 : 5000;
    },
  });

  const run = detailsQuery.data?.run;
  const steps = asArray<AgentStep>(detailsQuery.data?.steps);
  const warnings = asStringArray(run?.warnings);
  const pipeline = PIPELINES[run?.task_type ?? ""] ?? [];
  const stepByName = useMemo(() => new Map(steps.map((step) => [step.step_name, step])), [steps]);

  const logLines = useMemo(() => {
    const stepLogs = steps.map((step) => {
      const statusToken = step.status === "success" ? "DONE" : step.status === "running" ? "RUN" : "ERR";
      const detail = step.error_message || step.summary || "";
      return `[${formatTime(step.started_at)}] ${statusToken} ${step.step_name}${detail ? ` - ${detail}` : ""}`;
    });
    const warningLogs = warnings.map((warning) => `[warn] ${warning}`);
    return [...stepLogs, ...warningLogs];
  }, [steps, warnings]);

  const globalHealthy = run?.status === "success";
  const globalPartial = run?.status === "partial_success";

  return (
    <div className="min-h-screen pt-24 pb-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        <div className="glass-card rounded-2xl p-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h1 className="text-3xl font-display font-bold">Agent Monitor</h1>
              <p className="text-sm text-muted-foreground mt-1">
                Real-time view of the backend orchestration pipeline.
              </p>
            </div>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-semibold border border-white/10 bg-white/5">
              {globalHealthy ? (
                <>
                  <CircleCheck className="w-4 h-4 text-emerald-400" />
                  <span className="text-emerald-400">All systems operational</span>
                </>
              ) : globalPartial ? (
                <>
                  <LoaderCircle className="w-4 h-4 text-amber-400" />
                  <span className="text-amber-400">Partial success</span>
                </>
              ) : (
                <>
                  <CircleDashed className="w-4 h-4 text-muted-foreground" />
                  <span className="text-muted-foreground">Awaiting run</span>
                </>
              )}
            </div>
          </div>

          <div className="mt-5 flex flex-col sm:flex-row gap-3">
            <input
              value={runIdInput}
              onChange={(event) => setRunIdInput(event.target.value)}
              placeholder="Paste agent run id"
              className="w-full sm:w-[420px] bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none"
            />
            <button
              onClick={() => {
                const trimmed = runIdInput.trim();
                if (!trimmed) return;
                setSelectedRunId(trimmed);
                window.localStorage.setItem("moneyMentor:lastAgentRunId", trimmed);
              }}
              className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-semibold hover:bg-primary/90 transition-colors"
            >
              Track Run
            </button>
            <button
              onClick={() => {
                const latest = runs[0]?.id;
                if (!latest) return;
                setSelectedRunId(latest);
                setRunIdInput(latest);
                window.localStorage.setItem("moneyMentor:lastAgentRunId", latest);
              }}
              className="px-4 py-2 rounded-lg bg-white/5 border border-white/10 text-sm font-semibold hover:bg-white/10 transition-colors"
            >
              Use Latest
            </button>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6">
          <h2 className="text-2xl font-display font-bold mb-6">Live Agent Pipeline</h2>
          {pipeline.length === 0 ? (
            <p className="text-sm text-muted-foreground">No pipeline loaded yet. Select a valid run id.</p>
          ) : (
            <div className="overflow-x-auto">
              <div className="min-w-[880px] flex items-center gap-2">
                {pipeline.map((node, index) => {
                  const step = stepByName.get(node.key);
                  const status = normalizeNodeStatus(node.key, run?.status, step);
                  const Icon = node.icon;

                  return (
                    <div key={node.key} className="flex items-center gap-2">
                      <div className="w-44 glass-card rounded-xl p-3 border border-white/10">
                        <div className="flex items-center gap-2">
                          <div
                            className={`w-8 h-8 rounded-full flex items-center justify-center border ${
                              status === "done"
                                ? "border-emerald-400/50 bg-emerald-400/10 text-emerald-300"
                                : status === "running"
                                ? "border-amber-400/50 bg-amber-400/10 text-amber-300"
                                : status === "error"
                                ? "border-destructive/50 bg-destructive/10 text-destructive"
                                : "border-white/20 bg-white/5 text-muted-foreground"
                            }`}
                          >
                            <Icon className="w-4 h-4" />
                          </div>
                          <p className="text-sm font-semibold">{node.label}</p>
                        </div>
                        <p className="text-xs text-muted-foreground mt-2">
                          {status === "done" && "Completed"}
                          {status === "running" && "Running"}
                          {status === "error" && "Failed"}
                          {status === "pending" && "Pending"}
                        </p>
                      </div>
                      {index < pipeline.length - 1 && <div className="w-8 h-[2px] bg-primary/60" />}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <div className="lg:col-span-3 glass-card rounded-2xl p-6">
            <h3 className="text-2xl font-display font-bold mb-4">Agent Execution Log</h3>
            <div className="rounded-xl border border-white/10 bg-[#050b25] p-4 h-[420px] overflow-y-auto">
              {detailsQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Loading logs...</p>
              ) : logLines.length === 0 ? (
                <p className="text-sm text-muted-foreground">No execution logs available yet.</p>
              ) : (
                <div className="space-y-2 font-mono text-xs">
                  {logLines.map((line, index) => (
                    <p key={index} className="text-emerald-300/90 break-words">{line}</p>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="lg:col-span-2 glass-card rounded-2xl p-6">
            <h3 className="text-2xl font-display font-bold mb-4">Agent Health</h3>
            <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
              {pipeline.length === 0 ? (
                <p className="text-sm text-muted-foreground">Run details not loaded.</p>
              ) : (
                pipeline.map((node) => {
                  const step = stepByName.get(node.key);
                  const status = normalizeNodeStatus(node.key, run?.status, step);
                  const Icon = node.icon;

                  return (
                    <div key={node.key} className="rounded-xl border border-white/10 bg-white/5 p-3">
                      <div className="flex items-center justify-between gap-3">
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-9 h-9 rounded-full border border-white/15 flex items-center justify-center text-primary">
                            <Icon className="w-4 h-4" />
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-semibold truncate">{node.label}</p>
                            <p className="text-xs text-muted-foreground truncate">
                              {step?.summary || step?.error_message || "Waiting for execution"}
                            </p>
                          </div>
                        </div>
                        <span
                          className={`text-xs px-2 py-1 rounded-full font-semibold ${
                            status === "done"
                              ? "bg-emerald-500/15 text-emerald-400"
                              : status === "running"
                              ? "bg-amber-500/15 text-amber-400"
                              : status === "error"
                              ? "bg-destructive/15 text-destructive"
                              : "bg-white/10 text-muted-foreground"
                          }`}
                        >
                          {status === "done" ? "Done" : status === "running" ? "Running" : status === "error" ? "Failed" : "Pending"}
                        </span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <RunStatCard title="Run ID" value={run?.id ?? "-"} />
          <RunStatCard title="Task" value={run?.task_type ?? "-"} />
          <RunStatCard title="Duration" value={formatDuration(run?.duration_ms ?? null)} />
        </div>

        <div className="glass-card rounded-2xl p-4">
          <h4 className="font-semibold mb-2">Recent Runs</h4>
          <div className="space-y-2">
            {runs.slice(0, 6).map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setSelectedRunId(item.id);
                  setRunIdInput(item.id);
                  window.localStorage.setItem("moneyMentor:lastAgentRunId", item.id);
                }}
                className="w-full text-left rounded-lg border border-white/10 bg-white/5 px-3 py-2 hover:bg-white/10 transition-colors"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-medium truncate">{item.task_type}</p>
                  <p className="text-xs text-muted-foreground">{formatTime(item.started_at)}</p>
                </div>
                <p className="text-xs text-muted-foreground truncate">{item.id}</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function RunStatCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="glass-card rounded-xl p-4">
      <p className="text-xs uppercase tracking-wide text-muted-foreground">{title}</p>
      <p className="text-sm mt-1 font-semibold break-all">{value}</p>
    </div>
  );
}
