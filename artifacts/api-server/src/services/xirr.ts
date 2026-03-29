export interface CashFlow {
  date: Date;
  amount: number;
}

function daysBetween(d1: Date, d2: Date): number {
  return (d2.getTime() - d1.getTime()) / (1000 * 60 * 60 * 24);
}

function npv(rate: number, cashflows: CashFlow[]): number {
  if (cashflows.length === 0) return 0;
  const startDate = cashflows[0].date;
  return cashflows.reduce((acc, cf) => {
    const t = daysBetween(startDate, cf.date) / 365;
    return acc + cf.amount / Math.pow(1 + rate, t);
  }, 0);
}

function npvDerivative(rate: number, cashflows: CashFlow[]): number {
  if (cashflows.length === 0) return 0;
  const startDate = cashflows[0].date;
  return cashflows.reduce((acc, cf) => {
    const t = daysBetween(startDate, cf.date) / 365;
    if (t === 0) return acc;
    return acc - (t * cf.amount) / Math.pow(1 + rate, t + 1);
  }, 0);
}

export function calculateXIRR(cashflows: CashFlow[]): number | null {
  if (cashflows.length < 2) return null;

  const sorted = [...cashflows].sort((a, b) => a.date.getTime() - b.date.getTime());

  const positives = sorted.filter((cf) => cf.amount > 0);
  const negatives = sorted.filter((cf) => cf.amount < 0);
  if (positives.length === 0 || negatives.length === 0) return null;

  let guess = 0.1;
  const maxIter = 100;
  const tolerance = 1e-7;

  for (let i = 0; i < maxIter; i++) {
    const npvVal = npv(guess, sorted);
    const npvDeriv = npvDerivative(guess, sorted);

    if (Math.abs(npvDeriv) < 1e-10) break;

    const newGuess = guess - npvVal / npvDeriv;

    if (Math.abs(newGuess - guess) < tolerance) {
      return Math.round(newGuess * 10000) / 100;
    }

    guess = newGuess;
    if (guess < -0.999) guess = -0.999;
  }

  return null;
}

export function calculateSimpleXIRR(
  invested: number,
  currentValue: number,
  investmentDate: Date,
  currentDate: Date,
): number {
  const years = daysBetween(investmentDate, currentDate) / 365;
  if (years <= 0) return 0;
  const ratio = currentValue / invested;
  const xirr = (Math.pow(ratio, 1 / years) - 1) * 100;
  return Math.round(xirr * 100) / 100;
}
