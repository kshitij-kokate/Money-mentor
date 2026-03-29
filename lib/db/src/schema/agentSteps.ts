import { integer, pgTable, serial, text, timestamp, uuid } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod/v4";

import { agentRunsTable } from "./agentRuns";

export const agentStepsTable = pgTable("agent_steps", {
  id: serial("id").primaryKey(),
  runId: uuid("run_id")
    .notNull()
    .references(() => agentRunsTable.id, { onDelete: "cascade" }),
  stepName: text("step_name").notNull(),
  status: text("status").notNull(),
  retries: integer("retries").default(0).notNull(),
  summary: text("summary"),
  errorMessage: text("error_message"),
  startedAt: timestamp("started_at", { withTimezone: true }).defaultNow().notNull(),
  finishedAt: timestamp("finished_at", { withTimezone: true }),
});

export const insertAgentStepSchema = createInsertSchema(agentStepsTable).omit({
  id: true,
  startedAt: true,
});

export type InsertAgentStep = z.infer<typeof insertAgentStepSchema>;
export type AgentStep = typeof agentStepsTable.$inferSelect;
