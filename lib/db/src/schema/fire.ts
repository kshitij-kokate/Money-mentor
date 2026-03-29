import { pgTable, uuid, text, numeric, integer, jsonb, timestamp } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod/v4";

export const firePlansTable = pgTable("fire_plans", {
  id: uuid("id").primaryKey().defaultRandom(),
  sessionId: text("session_id").notNull(),
  currentAge: integer("current_age").notNull(),
  retirementAge: integer("retirement_age").notNull(),
  monthlyIncome: numeric("monthly_income", { precision: 15, scale: 2 }),
  fireCorpusNeeded: numeric("fire_corpus_needed", { precision: 15, scale: 2 }),
  planData: jsonb("plan_data"),
  aiInsights: text("ai_insights"),
  createdAt: timestamp("created_at").defaultNow(),
});

export const insertFirePlanSchema = createInsertSchema(firePlansTable).omit({ id: true });
export type InsertFirePlan = z.infer<typeof insertFirePlanSchema>;
export type FirePlan = typeof firePlansTable.$inferSelect;
