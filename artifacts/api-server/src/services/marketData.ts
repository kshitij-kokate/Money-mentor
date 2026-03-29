import { logger } from "../lib/logger.js";

export interface NavRecord {
  isin: string;
  schemeName: string;
  nav: number;
  date: string;
  amc: string;
}

const navCache = new Map<string, { data: NavRecord; fetchedAt: number }>();
const CACHE_TTL_MS = 4 * 60 * 60 * 1000;

export async function getNavByIsin(isin: string): Promise<NavRecord | null> {
  const cached = navCache.get(isin);
  if (cached && Date.now() - cached.fetchedAt < CACHE_TTL_MS) {
    return cached.data;
  }

  try {
    const response = await fetch(`https://api.mfapi.in/mf/search?q=${isin}`);
    if (!response.ok) return null;

    const data = await response.json() as Array<{ schemeCode: number; schemeName: string; isinGrowth?: string; isinDivReinvestment?: string; fundHouse: string }>;
    const match = data.find(
      (s) => s.isinGrowth === isin || s.isinDivReinvestment === isin,
    );

    if (!match) return null;

    const schemeResponse = await fetch(`https://api.mfapi.in/mf/${match.schemeCode}`);
    if (!schemeResponse.ok) return null;

    const schemeData = await schemeResponse.json() as { data: Array<{ date: string; nav: string }> };
    if (!schemeData.data || schemeData.data.length === 0) return null;

    const latestNav = schemeData.data[0];
    const record: NavRecord = {
      isin,
      schemeName: match.schemeName,
      nav: parseFloat(latestNav.nav),
      date: latestNav.date,
      amc: match.fundHouse,
    };

    navCache.set(isin, { data: record, fetchedAt: Date.now() });
    return record;
  } catch (err) {
    logger.error({ err, isin }, "Failed to fetch NAV");
    return null;
  }
}

export async function getBenchmarkXirr(): Promise<number> {
  return 14.2;
}

export interface FundOverlapData {
  fund1: string;
  fund2: string;
  overlapPercent: number;
  commonStocks: number;
}

export function estimateFundOverlap(
  fund1Name: string,
  fund2Name: string,
): FundOverlapData {
  const isLargeCap1 = /large.?cap|nifty|index|bluechip/i.test(fund1Name);
  const isLargeCap2 = /large.?cap|nifty|index|bluechip/i.test(fund2Name);
  const isMidCap1 = /mid.?cap/i.test(fund1Name);
  const isMidCap2 = /mid.?cap/i.test(fund2Name);
  const isElss1 = /elss|tax.?saver/i.test(fund1Name);
  const isElss2 = /elss|tax.?saver/i.test(fund2Name);

  let overlapPercent = 15;
  let commonStocks = 5;

  if (isLargeCap1 && isLargeCap2) {
    overlapPercent = 60 + Math.random() * 20;
    commonStocks = 25 + Math.floor(Math.random() * 15);
  } else if (isMidCap1 && isMidCap2) {
    overlapPercent = 30 + Math.random() * 20;
    commonStocks = 10 + Math.floor(Math.random() * 10);
  } else if ((isLargeCap1 && isElss2) || (isElss1 && isLargeCap2)) {
    overlapPercent = 40 + Math.random() * 20;
    commonStocks = 15 + Math.floor(Math.random() * 10);
  } else if (isElss1 && isElss2) {
    overlapPercent = 50 + Math.random() * 20;
    commonStocks = 20 + Math.floor(Math.random() * 10);
  }

  return {
    fund1: fund1Name,
    fund2: fund2Name,
    overlapPercent: Math.round(overlapPercent * 10) / 10,
    commonStocks,
  };
}
