import { integer, jsonb, pgTable, text, timestamp, uuid } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod/v4";

export const agentRunsTable = pgTable("agent_runs", {
  id: uuid("id").primaryKey().defaultRandom(),
  requestId: text("request_id").notNull(),
  taskType: text("task_type").notNull(),
  inputHash: text("input_hash").notNull(),
  status: text("status").notNull(),
  errorMessage: text("error_message"),
  warnings: jsonb("warnings"),
  startedAt: timestamp("started_at", { withTimezone: true }).defaultNow().notNull(),
  finishedAt: timestamp("finished_at", { withTimezone: true }),
  durationMs: integer("duration_ms"),
});

export const insertAgentRunSchema = createInsertSchema(agentRunsTable).omit({
  id: true,
  startedAt: true,
});

export type InsertAgentRun = z.infer<typeof insertAgentRunSchema>;
export type AgentRun = typeof agentRunsTable.$inferSelect;
