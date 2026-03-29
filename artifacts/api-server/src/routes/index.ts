import { Router, type IRouter } from "express";
import healthRouter from "./health";
import portfolioRouter from "./portfolio";
import taxRouter from "./tax";
import fireRouter from "./fire";
import marketRouter from "./market";
import agentsRouter from "./agents";

const router: IRouter = Router();

router.use(healthRouter);
router.use("/portfolio", portfolioRouter);
router.use("/tax", taxRouter);
router.use("/fire", fireRouter);
router.use("/market", marketRouter);
router.use("/agents", agentsRouter);

export default router;
