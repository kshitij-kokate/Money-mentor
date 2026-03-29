from __future__ import annotations

from dataclasses import dataclass

from ..models import MissedDeduction, TaxAnalysisResult, TaxRegimeResult, TaxSavingInstrument


@dataclass
class TaxInput:
    gross_salary: float
    basic_salary: float
    hra_received: float
    tds_deducted: float
    employer_pf: float
    employee_pf: float
    declared_80c: float
    declared_80d: float
    declared_hra_exemption: float
    financial_year: str
    other_deductions: dict[str, float]
    risk_profile: str
    liquidity_need: str


OLD_SLABS = [
    (250000, 0.0),
    (500000, 0.05),
    (1000000, 0.20),
    (float("inf"), 0.30),
]

# FY 2025-26 (as requested for implementation)
NEW_SLABS = [
    (400000, 0.0),
    (800000, 0.05),
    (1200000, 0.10),
    (1600000, 0.15),
    (2000000, 0.20),
    (2400000, 0.25),
    (float("inf"), 0.30),
]


def _tax_by_slabs(income: float, slabs: list[tuple[float, float]]) -> float:
    tax = 0.0
    prev = 0.0
    for limit, rate in slabs:
        if income <= prev:
            break
        taxable = min(income, limit) - prev
        tax += taxable * rate
        prev = limit
    return max(tax, 0.0)


def _rebate_87a(income: float, regime: str) -> float:
    if regime == "old" and income <= 500000:
        return min(12500, _tax_by_slabs(income, OLD_SLABS))
    if regime == "new" and income <= 1200000:
        return min(60000, _tax_by_slabs(income, NEW_SLABS))
    return 0.0


def _surcharge(income: float, base_tax: float) -> float:
    if income <= 5000000:
        return 0.0
    if income <= 10000000:
        return base_tax * 0.1
    if income <= 20000000:
        return base_tax * 0.15
    if income <= 50000000:
        return base_tax * 0.25
    return base_tax * 0.37


def _regime_result(gross_salary: float, deductions: dict[str, float], slabs: list[tuple[float, float]], regime: str) -> TaxRegimeResult:
    total_deductions = sum(deductions.values())
    taxable_income = max(gross_salary - total_deductions, 0.0)
    tax_before_rebate = _tax_by_slabs(taxable_income, slabs)
    rebate = _rebate_87a(taxable_income, regime)
    after_rebate = max(tax_before_rebate - rebate, 0.0)
    surcharge = _surcharge(taxable_income, after_rebate)
    cess = (after_rebate + surcharge) * 0.04
    total_tax = after_rebate + surcharge + cess

    return TaxRegimeResult(
        grossIncome=round(gross_salary, 2),
        totalDeductions=round(total_deductions, 2),
        taxableIncome=round(taxable_income, 2),
        taxBeforeRebate=round(tax_before_rebate, 2),
        rebate87a=round(rebate, 2),
        surcharge=round(surcharge, 2),
        cess=round(cess, 2),
        totalTax=round(total_tax, 2),
        effectiveTaxRate=round((total_tax / taxable_income) * 100, 2) if taxable_income else 0.0,
        deductionBreakdown={k: round(v, 2) for k, v in deductions.items()},
    )


def build_tax_analysis(data: TaxInput, ai_summary: str) -> TaxAnalysisResult:
    old_deductions = {
        "Standard Deduction": 50000,
        "Section 80C": min(data.declared_80c + data.employee_pf, 150000),
        "Section 80D": min(data.declared_80d, 25000),
        "HRA Exemption": max(data.declared_hra_exemption, 0),
        "NPS (Employer 80CCD(2))": min(data.employer_pf, data.gross_salary * 0.1),
    }
    old_deductions.update(data.other_deductions)

    new_deductions = {
        "Standard Deduction": 75000,
    }

    old_result = _regime_result(data.gross_salary, old_deductions, OLD_SLABS, "old")
    new_result = _regime_result(data.gross_salary, new_deductions, NEW_SLABS, "new")

    recommendation = "old" if old_result.totalTax <= new_result.totalTax else "new"
    tax_savings = abs(old_result.totalTax - new_result.totalTax)

    missed: list[MissedDeduction] = []
    if data.declared_80c < 150000:
        gap = 150000 - data.declared_80c
        missed.append(
            MissedDeduction(
                section="80C",
                description="Investments in ELSS, PPF, EPF, NSC, tax saver FD",
                maxLimit=150000,
                currentAmount=round(data.declared_80c, 2),
                potentialSaving=round(gap * 0.3, 2),
                instruments=["ELSS", "PPF", "Tax Saver FD", "NPS Tier 1"],
            )
        )

    if data.declared_80d < 25000:
        gap = 25000 - data.declared_80d
        missed.append(
            MissedDeduction(
                section="80D",
                description="Health insurance premium",
                maxLimit=25000,
                currentAmount=round(data.declared_80d, 2),
                potentialSaving=round(gap * 0.3, 2),
                instruments=["Family Floater Health Insurance"],
            )
        )

    missed.append(
        MissedDeduction(
            section="80CCD(1B)",
            description="Additional NPS contribution beyond 80C",
            maxLimit=50000,
            currentAmount=0,
            potentialSaving=15000,
            instruments=["NPS Tier 1"],
        )
    )

    instruments = rank_instruments(data.risk_profile, data.liquidity_need)

    return TaxAnalysisResult(
        financialYear=data.financial_year,
        grossSalary=round(data.gross_salary, 2),
        oldRegime=old_result,
        newRegime=new_result,
        recommendation=recommendation,
        taxSavings=round(tax_savings, 2),
        missedDeductions=missed,
        taxSavingInstruments=instruments,
        aiInsights=ai_summary,
    )


def rank_instruments(risk_profile: str, liquidity_need: str) -> list[TaxSavingInstrument]:
    options = [
        {
            "name": "ELSS Mutual Fund",
            "section": "80C",
            "maxDeduction": 150000,
            "expectedReturn": "12-15% p.a.",
            "lockInPeriod": "3 years",
            "riskLevel": "high",
            "liquidity": "medium",
        },
        {
            "name": "NPS (National Pension System)",
            "section": "80CCD(1B)",
            "maxDeduction": 50000,
            "expectedReturn": "9-11% p.a.",
            "lockInPeriod": "Till retirement",
            "riskLevel": "medium",
            "liquidity": "low",
        },
        {
            "name": "PPF",
            "section": "80C",
            "maxDeduction": 150000,
            "expectedReturn": "7.1% p.a.",
            "lockInPeriod": "15 years",
            "riskLevel": "low",
            "liquidity": "low",
        },
        {
            "name": "Tax Saver Fixed Deposit",
            "section": "80C",
            "maxDeduction": 150000,
            "expectedReturn": "6.5-7% p.a.",
            "lockInPeriod": "5 years",
            "riskLevel": "low",
            "liquidity": "low",
        },
        {
            "name": "Health Insurance",
            "section": "80D",
            "maxDeduction": 25000,
            "expectedReturn": "Protection benefit",
            "lockInPeriod": "1 year renewable",
            "riskLevel": "low",
            "liquidity": "high",
        },
    ]

    risk_weight = {"conservative": 0, "moderate": 1, "aggressive": 2}.get(risk_profile, 1)
    liquidity_weight = {"low": 0, "medium": 1, "high": 2}.get(liquidity_need, 1)

    def score(item: dict[str, str | float]) -> float:
        risk_val = {"low": 0, "medium": 1, "high": 2}[str(item["riskLevel"])]
        liq_val = {"low": 0, "medium": 1, "high": 2}[str(item["liquidity"])]
        return abs(risk_val - risk_weight) * 1.2 + abs(liq_val - liquidity_weight)

    ranked = sorted(options, key=score)
    return [
        TaxSavingInstrument(
            name=str(item["name"]),
            section=str(item["section"]),
            maxDeduction=float(item["maxDeduction"]),
            expectedReturn=str(item["expectedReturn"]),
            lockInPeriod=str(item["lockInPeriod"]),
            riskLevel=str(item["riskLevel"]),
            liquidity=str(item["liquidity"]),
            rank=i + 1,
        )
        for i, item in enumerate(ranked)
    ]
