import { Router, type IRouter, type Request, type Response } from "express";
import { callAgentRuntime } from "../services/agentRuntime.js";

const router: IRouter = Router();

router.post("/analyze", async (req: Request, res: Response) => {
  try {
    const body = req.body as { schemes?: unknown[] };
    if (!body.schemes || !Array.isArray(body.schemes) || body.schemes.length === 0) {
      res.status(400).json({
        error: "validation_error",
        message: "schemes array is required and must not be empty",
      });
      return;
    }

    const result = await callAgentRuntime("/v1/portfolio/analyze", req.body);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Portfolio analyze error");
    res.status(500).json({ error: "internal_error", message: "Failed to analyze portfolio" });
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

    const result = await callAgentRuntime("/v1/portfolio/upload", req.body);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "Portfolio upload error");
    res.status(500).json({
      error: "parse_error",
      message: "Failed to parse PDF. Please ensure it is a valid CAMS/KFintech statement.",
    });
  }
});

export default router;
