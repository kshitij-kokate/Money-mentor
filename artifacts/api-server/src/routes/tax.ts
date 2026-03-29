import { Router, type IRouter, type Request, type Response } from "express";
import { callAgentRuntime } from "../services/agentRuntime.js";

const router: IRouter = Router();

router.post("/analyze", async (req: Request, res: Response) => {
  try {
    const input = req.body as { grossSalary?: number; financialYear?: string };
    if (!input.grossSalary || !input.financialYear) {
      res.status(400).json({
        error: "validation_error",
        message: "grossSalary and financialYear are required",
      });
      return;
    }

    const result = await callAgentRuntime("/v1/tax/analyze", req.body);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Tax analyze error");
    res.status(500).json({ error: "internal_error", message: "Failed to analyze tax data" });
  }
});

router.post("/upload", async (req: Request, res: Response) => {
  try {
    const body = req.body as { pdfBase64?: string; fileName?: string };
    if (!body.pdfBase64) {
      res.status(400).json({ error: "validation_error", message: "pdfBase64 is required" });
      return;
    }
    if (!body.fileName) {
      res.status(400).json({ error: "validation_error", message: "fileName is required" });
      return;
    }

    const result = await callAgentRuntime("/v1/tax/upload", req.body);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Tax upload error");
    res.status(500).json({ error: "parse_error", message: "Failed to parse Form 16 PDF." });
  }
});

export default router;
