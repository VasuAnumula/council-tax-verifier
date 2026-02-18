"""
Tests for the Y3S council tax calculation engine.
"""
from validation.calculator import calculate_monthly_expenditure


class TestFullYear:
    """Scenario A: Full-year bill."""

    def test_simple_annual(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 1800,
            "billing_months": 12,
        })
        assert result["annual_charge"] == 1800.00
        assert result["monthly_expenditure"] == 150.00
        assert result["is_partial_year"] is False
        assert "A (Full Year)" in result["scenario"]

    def test_uses_total_payable_when_no_net(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 0,
            "total_amount_payable": 1200,
            "billing_months": 12,
        })
        assert result["annual_charge"] == 1200.00
        assert result["monthly_expenditure"] == 100.00


class TestPartialYear:
    """Scenario B: Partial-year bill (annualise)."""

    def test_six_months_annualised(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 900,
            "billing_months": 6,
        })
        assert result["annual_charge"] == 1800.00
        assert result["monthly_expenditure"] == 150.00
        assert result["is_partial_year"] is True
        assert "B (Partial Year" in result["scenario"]

    def test_three_months_annualised(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 450,
            "billing_months": 3,
        })
        assert result["annual_charge"] == 1800.00
        assert result["monthly_expenditure"] == 150.00


class TestDiscount:
    """Scenario C: Discounts present."""

    def test_single_person_discount(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 1350,
            "gross_annual_charge": 1800,
            "billing_months": 12,
            "discount_percentage": 25,
            "discount_type": "Single Person",
        })
        assert result["annual_charge"] == 1350.00
        assert result["monthly_expenditure"] == 112.50
        assert result["discount_applied"] == "Single Person"
        assert result["discount_percentage"] == 25
        assert "C (Discount Applied)" in result["scenario"]


class TestPaymentsMade:
    """Scenario D: Payments already made."""

    def test_payments_added_back(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 600,
            "payments_already_made": 600,
            "billing_months": 12,
        })
        # 600 remaining + 600 paid = 1200 total annual
        assert result["annual_charge"] == 1200.00
        assert result["monthly_expenditure"] == 100.00
        assert result["payments_added_back"] == 600.00
        assert "D (Payments Added Back)" in result["scenario"]


class TestCombinedScenarios:
    """Multiple scenarios combining."""

    def test_partial_year_with_payments(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 300,
            "payments_already_made": 300,
            "billing_months": 6,
        })
        # (300 + 300) / 6 * 12 = 1200
        assert result["annual_charge"] == 1200.00
        assert result["monthly_expenditure"] == 100.00

    def test_all_scenarios_combined(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 400,
            "gross_annual_charge": 600,
            "payments_already_made": 200,
            "billing_months": 6,
            "discount_percentage": 25,
            "discount_type": "Single Person",
        })
        # (400 + 200) / 6 * 12 = 1200
        assert result["annual_charge"] == 1200.00
        assert result["monthly_expenditure"] == 100.00


class TestScottishWater:
    """Bills that include water charges."""

    def test_water_charges_separated(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 2400,
            "billing_months": 12,
            "includes_water_charges": True,
            "water_charges_amount": 600,
        })
        assert result["annual_charge"] == 2400.00
        assert result["monthly_expenditure"] == 200.00
        assert result["includes_water_charges"] is True
        assert result["council_tax_only_annual"] == 1800.00
        assert result["council_tax_only_monthly"] == 150.00


class TestEdgeCases:
    """Zero, null, and edge-case inputs."""

    def test_none_input(self):
        assert calculate_monthly_expenditure(None) is None

    def test_empty_dict(self):
        """Empty dict is falsy, so calculate_monthly_expenditure returns None."""
        result = calculate_monthly_expenditure({})
        assert result is None

    def test_all_zeros(self):
        result = calculate_monthly_expenditure({
            "net_annual_charge": 0,
            "billing_months": 12,
        })
        assert result["annual_charge"] == 0
        assert result["monthly_expenditure"] == 0.0

    def test_billing_months_zero_treated_as_full_year(self):
        """billing_months=0 falls through to else branch (treated as 12)."""
        result = calculate_monthly_expenditure({
            "net_annual_charge": 1200,
            "billing_months": 0,
        })
        # 0 < billing_months < 12 is False when billing_months=0, so no annualisation
        assert result["annual_charge"] == 1200.00
        assert result["monthly_expenditure"] == 100.00
