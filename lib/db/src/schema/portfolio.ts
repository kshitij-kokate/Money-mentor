import { pgTable, uuid, text, numeric, jsonb, timestamp } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod/v4";

export const portfolioAnalysesTable = pgTable("portfolio_analyses", {
  id: uuid("id").primaryKey().defaultRandom(),
  sessionId: text("session_id").notNull(),
  pdfHash: text("pdf_hash"),
  parsedData: jsonb("parsed_data"),
  totalValue: numeric("total_value", { precision: 15, scale: 2 }),
  totalInvested: numeric("total_invested", { precision: 15, scale: 2 }),
  overallXirr: numeric("overall_xirr", { precision: 8, scale: 4 }),
  aiInsights: text("ai_insights"),
  analyzedAt: timestamp("analyzed_at").defaultNow(),
});

export const insertPortfolioAnalysisSchema = createInsertSchema(portfolioAnalysesTable).omit({ id: true });
export type InsertPortfolioAnalysis = z.infer<typeof insertPortfolioAnalysisSchema>;
export type PortfolioAnalysis = typeof portfolioAnalysesTable.$inferSelect;
