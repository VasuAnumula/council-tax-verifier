"""
Tests for the validation rules engine.
"""
from validation.rules import validate_council_tax
from config.settings import STATUS_ACCEPTED, STATUS_NOT_ACCEPTED, STATUS_PENDING


def _make_extraction(**overrides):
    """Build a valid extraction dict with sensible defaults."""
    base = {
        "confidence": 0.95,
        "council_tax_band": "D",
        "council_name": "London Borough of Bromley",
        "account_holder_names": ["Mr John Smith"],
        "property_address": "42 High Street, Bromley, BR1 1AA",
        "net_annual_charge": 1800.00,
        "billing_months": 12,
        "billing_period_start": "2025-04-01",
        "billing_period_end": "2026-03-31",
    }
    base.update(overrides)
    return base


def _make_sf(**overrides):
    """Build matching Salesforce data."""
    base = {
        "applicant_name": "John Smith",
        "property_address": "42 High Street, Bromley BR1 1AA",
    }
    base.update(overrides)
    return base


class TestExtractionFailure:
    def test_none_extraction(self):
        result = validate_council_tax(None, {})
        assert result["status"] == STATUS_NOT_ACCEPTED

    def test_empty_extraction(self):
        result = validate_council_tax({}, {})
        # Empty dict has confidence 0 which is < 0.6
        assert result["status"] == STATUS_NOT_ACCEPTED


class TestLowConfidence:
    def test_below_threshold(self):
        result = validate_council_tax(
            _make_extraction(confidence=0.3),
            _make_sf(),
        )
        assert result["status"] == STATUS_NOT_ACCEPTED


class TestWrongDocument:
    def test_no_band_no_council(self):
        result = validate_council_tax(
            _make_extraction(council_tax_band=None, council_name=None),
            _make_sf(),
        )
        assert result["status"] == STATUS_NOT_ACCEPTED


class TestNameMatching:
    def test_name_mismatch_rejects(self):
        result = validate_council_tax(
            _make_extraction(account_holder_names=["Alice Brown"]),
            _make_sf(applicant_name="Charlie Wilson"),
        )
        assert result["status"] == STATUS_NOT_ACCEPTED

    def test_partial_name_triggers_manual_review(self):
        result = validate_council_tax(
            _make_extraction(account_holder_names=["Jonathan Smith"]),
            _make_sf(applicant_name="Jon Smithe"),
        )
        # Partial match (score 70–84) should trigger manual review
        assert result["status"] in (STATUS_PENDING, STATUS_NOT_ACCEPTED)
        # If it's pending, it should be flagged for manual review
        if result["status"] == STATUS_PENDING:
            assert result["needs_manual_review"] is True


class TestAddressMismatch:
    def test_different_postcode_triggers_review(self):
        result = validate_council_tax(
            _make_extraction(property_address="42 High St, Bromley BR2 2BB"),
            _make_sf(property_address="42 High St, Bromley BR1 1AA"),
        )
        # Address mismatch goes to manual review
        assert result["status"] == STATUS_PENDING
        assert result["needs_manual_review"] is True


class TestOutdatedBill:
    def test_old_bill_rejected(self):
        result = validate_council_tax(
            _make_extraction(billing_period_end="2020-03-31"),
            _make_sf(),
        )
        assert result["status"] == STATUS_NOT_ACCEPTED

    def test_date_parsing_failure_skips_check(self):
        """Invalid date format should not crash — check is skipped."""
        result = validate_council_tax(
            _make_extraction(billing_period_end="not-a-date"),
            _make_sf(),
        )
        # Should still pass all other checks
        assert result["status"] == STATUS_ACCEPTED


class TestAllPass:
    def test_valid_document_accepted(self):
        result = validate_council_tax(_make_extraction(), _make_sf())
        assert result["status"] == STATUS_ACCEPTED
        assert result["needs_manual_review"] is False
        assert result["calculations"] is not None
        assert result["calculations"]["monthly_expenditure"] == 150.00

    def test_no_sf_data_accepted(self):
        """No SF data means name/address checks are skipped."""
        result = validate_council_tax(_make_extraction(), {})
        assert result["status"] == STATUS_ACCEPTED
