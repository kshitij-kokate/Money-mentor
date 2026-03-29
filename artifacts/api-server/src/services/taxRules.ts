export interface TaxSlabs {
  upTo: number;
  rate: number;
}

const OLD_REGIME_SLABS_FY2425: TaxSlabs[] = [
  { upTo: 250000, rate: 0 },
  { upTo: 500000, rate: 0.05 },
  { upTo: 1000000, rate: 0.2 },
  { upTo: Infinity, rate: 0.3 },
];

const NEW_REGIME_SLABS_FY2425: TaxSlabs[] = [
  { upTo: 300000, rate: 0 },
  { upTo: 700000, rate: 0.05 },
  { upTo: 1000000, rate: 0.1 },
  { upTo: 1200000, rate: 0.15 },
  { upTo: 1500000, rate: 0.2 },
  { upTo: Infinity, rate: 0.3 },
];

export function calculateTaxFromSlabs(income: number, slabs: TaxSlabs[]): number {
  let tax = 0;
  let prevLimit = 0;

  for (const slab of slabs) {
    if (income <= prevLimit) break;
    const taxableInSlab = Math.min(income, slab.upTo) - prevLimit;
    tax += taxableInSlab * slab.rate;
    prevLimit = slab.upTo;
  }

  return Math.max(0, tax);
}

export function calculateSurcharge(income: number, baseTax: number): number {
  if (income <= 5000000) return 0;
  if (income <= 10000000) return baseTax * 0.1;
  if (income <= 20000000) return baseTax * 0.15;
  if (income <= 50000000) return baseTax * 0.25;
  return baseTax * 0.37;
}

export function calculateCess(taxWithSurcharge: number): number {
  return taxWithSurcharge * 0.04;
}

export function calculateRebate87A(income: number, regime: "old" | "new"): number {
  if (regime === "old" && income <= 500000) return Math.min(12500, income * 0.05);
  if (regime === "new" && income <= 700000) return Math.min(25000, calculateTaxFromSlabs(income, NEW_REGIME_SLABS_FY2425));
  return 0;
}

export interface TaxCalculationInput {
  grossSalary: number;
  basicSalary: number;
  hraReceived: number;
  specialAllowance: number;
  tdsDeducted: number;
  employerPf: number;
  employeePf: number;
  declared80c: number;
  declared80d: number;
  declaredHraExemption: number;
  otherDeductions?: Record<string, number>;
}

export interface TaxCalculationResult {
  grossIncome: number;
  totalDeductions: number;
  taxableIncome: number;
  taxBeforeRebate: number;
  rebate87a: number;
  surcharge: number;
  cess: number;
  totalTax: number;
  effectiveTaxRate: number;
  deductionBreakdown: Record<string, number>;
}

export function calculateOldRegimeTax(input: TaxCalculationInput): TaxCalculationResult {
  const standardDeduction = 50000;
  const section80c = Math.min(input.declared80c + input.employeePf, 150000);
  const section80d = Math.min(input.declared80d, 25000);
  const hraExemption = input.declaredHraExemption;
  const professionalTax = 2400;
  const npsDeduction = Math.min(input.employerPf, input.grossSalary * 0.1);

  const deductionBreakdown: Record<string, number> = {
    "Standard Deduction": standardDeduction,
    "Section 80C": section80c,
    "Section 80D": section80d,
    "HRA Exemption": hraExemption,
    "Professional Tax": professionalTax,
    "NPS (Employer 80CCD(2))": npsDeduction,
  };

  if (input.otherDeductions) {
    for (const [key, val] of Object.entries(input.otherDeductions)) {
      deductionBreakdown[key] = val;
    }
  }

  const totalDeductions = Object.values(deductionBreakdown).reduce((a, b) => a + b, 0);
  const taxableIncome = Math.max(0, input.grossSalary - totalDeductions);
  const taxBeforeRebate = calculateTaxFromSlabs(taxableIncome, OLD_REGIME_SLABS_FY2425);
  const rebate87a = calculateRebate87A(taxableIncome, "old");
  const taxAfterRebate = Math.max(0, taxBeforeRebate - rebate87a);
  const surcharge = calculateSurcharge(taxableIncome, taxAfterRebate);
  const cess = calculateCess(taxAfterRebate + surcharge);
  const totalTax = taxAfterRebate + surcharge + cess;
  const effectiveTaxRate = taxableIncome > 0 ? (totalTax / taxableIncome) * 100 : 0;

  return {
    grossIncome: input.grossSalary,
    totalDeductions,
    taxableIncome,
    taxBeforeRebate,
    rebate87a,
    surcharge,
    cess,
    totalTax,
    effectiveTaxRate: Math.round(effectiveTaxRate * 100) / 100,
    deductionBreakdown,
  };
}

export function calculateNewRegimeTax(input: TaxCalculationInput): TaxCalculationResult {
  const standardDeduction = 75000;
  const npsDeduction = Math.min(input.employerPf, input.grossSalary * 0.1);

  const deductionBreakdown: Record<string, number> = {
    "Standard Deduction": standardDeduction,
    "NPS (Employer 80CCD(2))": npsDeduction,
  };

  const totalDeductions = Object.values(deductionBreakdown).reduce((a, b) => a + b, 0);
  const taxableIncome = Math.max(0, input.grossSalary - totalDeductions);
  const taxBeforeRebate = calculateTaxFromSlabs(taxableIncome, NEW_REGIME_SLABS_FY2425);
  const rebate87a = calculateRebate87A(taxableIncome, "new");
  const taxAfterRebate = Math.max(0, taxBeforeRebate - rebate87a);
  const surcharge = calculateSurcharge(taxableIncome, taxAfterRebate);
  const cess = calculateCess(taxAfterRebate + surcharge);
  const totalTax = taxAfterRebate + surcharge + cess;
  const effectiveTaxRate = taxableIncome > 0 ? (totalTax / taxableIncome) * 100 : 0;

  return {
    grossIncome: input.grossSalary,
    totalDeductions,
    taxableIncome,
    taxBeforeRebate,
    rebate87a,
    surcharge,
    cess,
    totalTax,
    effectiveTaxRate: Math.round(effectiveTaxRate * 100) / 100,
    deductionBreakdown,
  };
}
