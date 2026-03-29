from app.models import FireGoal, FirePlanRequest
from app.services.fire_engine import generate_fire_plan


def test_fire_engine_generates_plan() -> None:
    result = generate_fire_plan(
        FirePlanRequest(
            currentAge=30,
            retirementAge=50,
            monthlyIncome=150000,
            monthlyExpenses=60000,
            existingCorpus=2_500_000,
            riskProfile="moderate",
            goals=[
                FireGoal(name="Child Education", targetAmount=5_000_000, targetYear=2038, priority="important")
            ],
        ),
        ai_summary="FIRE narrative",
    )

    assert result.yearsToRetirement == 20
    assert result.fireCorpusNeeded > 0
    assert len(result.sipRoadmap) == 21
    assert result.aiInsights == "FIRE narrative"
