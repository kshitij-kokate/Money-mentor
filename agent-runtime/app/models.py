from __future__ import annotations

from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class ParsedTransaction(BaseModel):
    date: str
    type: Literal["purchase", "redemption", "switch_in", "switch_out", "dividend", "sip"]
    amount: float
    units: float
    nav: float
    unitBalance: float


class SchemeHolding(BaseModel):
    isin: str | None = None
    schemeName: str
    amc: str
    category: str | None = None
    folioNumber: str
    currentUnits: float
    currentNav: float | None = None
    currentValue: float | None = None
    purchaseCost: float
    xirr: float | None = None
    expenseRatio: float | None = None
    transactions: list[ParsedTransaction] = Field(default_factory=list)


class ParsedPortfolio(BaseModel):
    schemes: list[SchemeHolding] = Field(default_factory=list)
    totalInvested: float = 0
    asOfDate: str
    investorName: str | None = None


class ParsedForm16(BaseModel):
    grossSalary: float
    basicSalary: float
    hraReceived: float
    specialAllowance: float
    tdsDeducted: float
    employerPf: float
    employeePf: float
    declared80c: float
    declared80d: float
    declaredHraExemption: float
    financialYear: str
    employerName: str | None = None


class FundOverlap(BaseModel):
    fund1: str
    fund2: str
    overlapPercent: float
    commonStocks: int


class RebalancingAction(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    action: Literal["buy", "sell", "switch", "hold"] = Field(
        validation_alias=AliasChoices("action", "type"),
        serialization_alias="action",
    )
    schemeName: str = Field(
        validation_alias=AliasChoices("schemeName", "scheme", "fund", "scheme_name"),
        serialization_alias="schemeName",
    )
    reason: str
    suggestedAmount: float | None = None
    priority: Literal["high", "medium", "low"]


class PortfolioAnalysisResult(BaseModel):
    schemes: list[SchemeHolding]
    totalInvested: float
    totalCurrentValue: float
    overallXirr: float
    benchmarkXirr: float
    expenseRatioDrag: float
    overlapMatrix: list[FundOverlap]
    rebalancingPlan: list[RebalancingAction]
    aiInsights: str
    asOfDate: str
    investorName: str | None = None
    agentRunId: str | None = None
    processingWarnings: list[str] | None = None


class TaxRegimeResult(BaseModel):
    grossIncome: float
    totalDeductions: float
    taxableIncome: float
    taxBeforeRebate: float
    rebate87a: float
    surcharge: float
    cess: float
    totalTax: float
    effectiveTaxRate: float
    deductionBreakdown: dict[str, float]


class MissedDeduction(BaseModel):
    section: str
    description: str
    maxLimit: float
    currentAmount: float
    potentialSaving: float
    instruments: list[str]


class TaxSavingInstrument(BaseModel):
    name: str
    section: str
    maxDeduction: float
    expectedReturn: str
    lockInPeriod: str
    riskLevel: Literal["low", "medium", "high"]
    liquidity: Literal["low", "medium", "high"]
    rank: int


class TaxAnalysisResult(BaseModel):
    financialYear: str
    grossSalary: float
    oldRegime: TaxRegimeResult
    newRegime: TaxRegimeResult
    recommendation: Literal["old", "new"]
    taxSavings: float
    missedDeductions: list[MissedDeduction]
    taxSavingInstruments: list[TaxSavingInstrument]
    aiInsights: str
    agentRunId: str | None = None
    processingWarnings: list[str] | None = None


class SipMilestone(BaseModel):
    year: int
    age: int
    monthlySip: float
    projectedCorpus: float
    equityPercent: int
    debtPercent: int
    goldPercent: int
    milestone: str | None = None


class AssetAllocation(BaseModel):
    ageRange: str
    equity: int
    debt: int
    gold: int
    rationale: str


class GoalProgress(BaseModel):
    goalName: str
    targetAmount: float
    targetYear: int
    projectedAmount: float
    monthlySipNeeded: float
    onTrack: bool


class FirePlanResult(BaseModel):
    currentAge: int
    retirementAge: int
    fireCorpusNeeded: float
    currentCorpus: float
    monthlyInvestmentRequired: float
    projectedCorpusAtRetirement: float
    yearsToRetirement: int
    sipRoadmap: list[SipMilestone]
    assetAllocationPlan: list[AssetAllocation]
    goalProgress: list[GoalProgress]
    emergencyFundGap: float
    insuranceGap: float
    taxSavingShortfall: float
    aiInsights: str
    agentRunId: str | None = None
    processingWarnings: list[str] | None = None


class PdfUploadRequest(BaseModel):
    pdfBase64: str
    fileName: str
    riskProfile: Literal["conservative", "moderate", "aggressive"] | None = "moderate"
    investmentHorizonYears: int | None = 10


class PortfolioAnalyzeRequest(BaseModel):
    schemes: list[SchemeHolding]
    riskProfile: Literal["conservative", "moderate", "aggressive"] | None = "moderate"
    investmentHorizonYears: int | None = 10


class TaxAnalyzeRequest(BaseModel):
    grossSalary: float
    basicSalary: float | None = None
    hraReceived: float | None = None
    specialAllowance: float | None = None
    tdsDeducted: float | None = None
    employerPf: float | None = None
    employeePf: float | None = None
    declared80c: float | None = None
    declared80d: float | None = None
    declaredHraExemption: float | None = None
    financialYear: str
    riskProfile: Literal["conservative", "moderate", "aggressive"] | None = "moderate"
    liquidityNeed: Literal["low", "medium", "high"] | None = "medium"
    otherDeductions: dict[str, float] | None = None


class FireGoal(BaseModel):
    name: str
    targetAmount: float
    targetYear: int
    priority: Literal["essential", "important", "nice_to_have"]


class FirePlanRequest(BaseModel):
    currentAge: int
    retirementAge: int
    monthlyIncome: float
    monthlyExpenses: float
    existingCorpus: float
    riskProfile: Literal["conservative", "moderate", "aggressive"]
    goals: list[FireGoal] = Field(default_factory=list)
    inflationRate: float | None = 6
    expectedReturnEquity: float | None = 12
    expectedReturnDebt: float | None = 7


class NarrativeActions(BaseModel):
    summary: str = ""
    actions: list[RebalancingAction] = Field(
        default_factory=list,
        validation_alias=AliasChoices("actions", "rebalancingPlan", "rebalancing_plan"),
        serialization_alias="actions",
    )


class FireNarrative(BaseModel):
    summary: str
    priorityActions: list[str] = Field(default_factory=list)


class TaxNarrative(BaseModel):
    summary: str
    actionItems: list[str] = Field(default_factory=list)


class AgentError(BaseModel):
    step: str
    error: str


class AgentStateView(BaseModel):
    request_id: str
    task_type: str
    input_hash: str
    warnings: list[str]
    errors: list[AgentError]
    partial_results: dict[str, Any]
