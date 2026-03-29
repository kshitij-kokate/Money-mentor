import { Router, type IRouter, type Request, type Response } from "express";
import { callAgentRuntime } from "../services/agentRuntime.js";

const router: IRouter = Router();

router.post("/plan", async (req: Request, res: Response) => {
  try {
    const input = req.body as {
      currentAge?: number;
      retirementAge?: number;
      monthlyIncome?: number;
      monthlyExpenses?: number;
    };

    if (!input.currentAge || !input.retirementAge || !input.monthlyIncome || !input.monthlyExpenses) {
      res.status(400).json({
        error: "validation_error",
        message:
          "currentAge, retirementAge, monthlyIncome, monthlyExpenses are required",
      });
      return;
    }

    const result = await callAgentRuntime("/v1/fire/plan", req.body);
    res.json(result);
  } catch (err) {
    req.log?.error({ err }, "FIRE plan error");
    res.status(500).json({ error: "internal_error", message: "Failed to generate FIRE plan" });
  }
});

export default router;
