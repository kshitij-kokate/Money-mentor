from app.services.tax_engine import TaxInput, build_tax_analysis


def test_tax_engine_recommends_regime_and_deductions() -> None:
    result = build_tax_analysis(
        TaxInput(
            gross_salary=1_800_000,
            basic_salary=700_000,
            hra_received=280_000,
            tds_deducted=120_000,
            employer_pf=72_000,
            employee_pf=72_000,
            declared_80c=90_000,
            declared_80d=10_000,
            declared_hra_exemption=30_000,
            financial_year="2025-26",
            other_deductions={},
            risk_profile="moderate",
            liquidity_need="medium",
        ),
        ai_summary="summary",
    )

    assert result.financialYear == "2025-26"
    assert result.oldRegime.totalTax >= 0
    assert result.newRegime.totalTax >= 0
    assert result.recommendation in {"old", "new"}
    assert len(result.taxSavingInstruments) >= 3
