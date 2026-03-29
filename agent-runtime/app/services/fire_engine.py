from __future__ import annotations

import datetime as dt

from ..models import AssetAllocation, FireGoal, FirePlanRequest, FirePlanResult, GoalProgress, SipMilestone


def _allocation_for_age(age: int, risk_profile: str) -> tuple[int, int, int]:
    base_equity = 80 if risk_profile == "aggressive" else 70 if risk_profile == "moderate" else 60
    age_adjustment = max(0, int((age - 30) * 0.5))
    equity = max(30, min(90, base_equity - age_adjustment))
    gold = 5
    debt = 100 - equity - gold
    return equity, debt, gold


def _future_value(pv: float, monthly_sip: float, annual_rate: float, years: int) -> float:
    r = annual_rate / 100 / 12
    n = years * 12
    fv_lumpsum = pv * ((1 + r) ** n)
    fv_sip = monthly_sip * (((1 + r) ** n - 1) / r) if r > 0 else monthly_sip * n
    return fv_lumpsum + fv_sip


def _sip_required(target_fv: float, existing_corpus: float, annual_rate: float, years: int) -> float:
    r = annual_rate / 100 / 12
    n = years * 12
    if n <= 0:
        return 0.0
    fv_existing = existing_corpus * ((1 + r) ** n)
    remaining = target_fv - fv_existing
    if remaining <= 0:
        return 0.0
    if r == 0:
        return remaining / n
    return (remaining * r) / (((1 + r) ** n) - 1)


def generate_fire_plan(request: FirePlanRequest, ai_summary: str) -> FirePlanResult:
    years_to_retirement = request.retirementAge - request.currentAge
    inflation_rate = float(request.inflationRate or 6)
    expected_return_equity = float(request.expectedReturnEquity or 12)
    expected_return_debt = float(request.expectedReturnDebt or 7)

    eq, debt, gold = _allocation_for_age(request.currentAge, request.riskProfile)
    blended_return = (eq * expected_return_equity + debt * expected_return_debt + gold * 9) / 100

    monthly_expense_at_retirement = request.monthlyExpenses * ((1 + inflation_rate / 100) ** years_to_retirement)
    fire_corpus_needed = monthly_expense_at_retirement * 12 * 25

    monthly_investment_required = _sip_required(
        fire_corpus_needed,
        request.existingCorpus,
        blended_return,
        years_to_retirement,
    )

    current_year = dt.date.today().year
    milestones: list[SipMilestone] = []
    for year in range(0, years_to_retirement + 1):
        age = request.currentAge + year
        eq_y, debt_y, gold_y = _allocation_for_age(age, request.riskProfile)
        yearly_return = (eq_y * expected_return_equity + debt_y * expected_return_debt + gold_y * 9) / 100
        step_up_sip = monthly_investment_required * (1.05 ** year)
        corpus = _future_value(request.existingCorpus, monthly_investment_required, yearly_return, year)

        milestone = None
        if year == 0:
            milestone = "Start your FIRE journey"
        elif year == years_to_retirement:
            milestone = "FIRE achieved"

        milestones.append(
            SipMilestone(
                year=current_year + year,
                age=age,
                monthlySip=round(step_up_sip, 2),
                projectedCorpus=round(corpus, 2),
                equityPercent=eq_y,
                debtPercent=debt_y,
                goldPercent=gold_y,
                milestone=milestone,
            )
        )

    allocation_plan = _build_allocation_plan(request.currentAge, request.retirementAge, request.riskProfile)

    monthly_savings = request.monthlyIncome - request.monthlyExpenses
    goals_progress = [_goal_progress(g, monthly_savings, blended_return) for g in request.goals]

    emergency_fund_needed = request.monthlyExpenses * 6
    emergency_fund_gap = max(0.0, emergency_fund_needed - min(request.existingCorpus * 0.1, emergency_fund_needed))

    recommended_insurance = request.monthlyIncome * 12 * 10
    insurance_gap = max(0.0, recommended_insurance - (request.existingCorpus * 0.5))

    tax_saving_shortfall = max(0.0, 150000 - (request.monthlyIncome * 0.12 * 12))

    projected_retirement_corpus = _future_value(
        request.existingCorpus,
        monthly_investment_required,
        blended_return,
        years_to_retirement,
    )

    return FirePlanResult(
        currentAge=request.currentAge,
        retirementAge=request.retirementAge,
        fireCorpusNeeded=round(fire_corpus_needed, 2),
        currentCorpus=round(request.existingCorpus, 2),
        monthlyInvestmentRequired=round(monthly_investment_required, 2),
        projectedCorpusAtRetirement=round(projected_retirement_corpus, 2),
        yearsToRetirement=years_to_retirement,
        sipRoadmap=milestones,
        assetAllocationPlan=allocation_plan,
        goalProgress=goals_progress,
        emergencyFundGap=round(emergency_fund_gap, 2),
        insuranceGap=round(insurance_gap, 2),
        taxSavingShortfall=round(tax_saving_shortfall, 2),
        aiInsights=ai_summary,
    )


def _build_allocation_plan(current_age: int, retirement_age: int, risk_profile: str) -> list[AssetAllocation]:
    ranges = [
        (current_age, min(current_age + 10, retirement_age)),
        (min(current_age + 10, retirement_age), min(current_age + 20, retirement_age)),
        (min(current_age + 20, retirement_age), retirement_age),
    ]
    output: list[AssetAllocation] = []
    for i, (start, end) in enumerate(ranges):
        if start >= end:
            continue
        if i == 0:
            equity = 75 if risk_profile == "aggressive" else 65
            debt = 20 if risk_profile == "aggressive" else 30
            rationale = "Growth phase with higher equity allocation"
        elif i == 1:
            equity = 65 if risk_profile == "aggressive" else 55
            debt = 30 if risk_profile == "aggressive" else 40
            rationale = "Consolidation phase with gradual debt increase"
        else:
            equity = 40
            debt = 55
            rationale = "Pre-retirement capital preservation"
        output.append(
            AssetAllocation(
                ageRange=f"{start}-{end}",
                equity=equity,
                debt=debt,
                gold=5,
                rationale=rationale,
            )
        )
    return output


def _goal_progress(goal: FireGoal, monthly_savings: float, blended_return: float) -> GoalProgress:
    years_to_goal = max(1, goal.targetYear - dt.date.today().year)
    sip_needed = _sip_required(goal.targetAmount, 0, blended_return, years_to_goal)
    projected = _future_value(0, min(monthly_savings * 0.3, sip_needed), blended_return, years_to_goal)
    return GoalProgress(
        goalName=goal.name,
        targetAmount=round(goal.targetAmount, 2),
        targetYear=goal.targetYear,
        projectedAmount=round(projected, 2),
        monthlySipNeeded=round(sip_needed, 2),
        onTrack=projected >= goal.targetAmount * 0.9,
    )
