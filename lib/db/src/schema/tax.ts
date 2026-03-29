import { pgTable, uuid, text, numeric, jsonb, timestamp } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod/v4";

export const taxAnalysesTable = pgTable("tax_analyses", {
  id: uuid("id").primaryKey().defaultRandom(),
  sessionId: text("session_id").notNull(),
  financialYear: text("financial_year").notNull(),
  grossSalary: numeric("gross_salary", { precision: 15, scale: 2 }),
  analysisData: jsonb("analysis_data"),
  recommendation: text("recommendation"),
  taxSavings: numeric("tax_savings", { precision: 15, scale: 2 }),
  aiInsights: text("ai_insights"),
  analyzedAt: timestamp("analyzed_at").defaultNow(),
});

export const insertTaxAnalysisSchema = createInsertSchema(taxAnalysesTable).omit({ id: true });
export type InsertTaxAnalysis = z.infer<typeof insertTaxAnalysisSchema>;
export type TaxAnalysis = typeof taxAnalysesTable.$inferSelect;
