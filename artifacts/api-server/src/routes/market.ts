import { Router, type IRouter, type Request, type Response } from "express";
import { getNavByIsin } from "../services/marketData.js";

const router: IRouter = Router();

router.get("/nav/:isin", async (req: Request, res: Response) => {
  try {
    const { isin } = req.params;
    const isinValue = Array.isArray(isin) ? isin[0] : isin;

    if (!isinValue) {
      res.status(400).json({ error: "validation_error", message: "isin parameter is required" });
      return;
    }

    const navData = await getNavByIsin(isinValue);
    if (!navData) {
      res.status(404).json({ error: "not_found", message: `NAV data not found for ISIN: ${isinValue}` });
      return;
    }

    res.json(navData);
  } catch (err) {
    req.log?.error({ err }, "Market NAV fetch error");
    res.status(500).json({ error: "internal_error", message: "Failed to fetch NAV data" });
  }
});

export default router;
