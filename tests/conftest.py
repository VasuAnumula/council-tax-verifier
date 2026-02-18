"""
Shared test fixtures for council tax verifier tests.
"""
import sys
import os
import pytest

# Ensure project root is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def full_year_extraction():
    """A typical full-year council tax bill extraction."""
    return {
        "confidence": 0.95,
        "council_tax_band": "D",
        "council_name": "London Borough of Bromley",
        "account_holder_names": ["Mr John Smith"],
        "property_address": "42 High Street, Bromley, BR1 1AA",
        "net_annual_charge": 1800.00,
        "gross_annual_charge": 1800.00,
        "total_amount_payable": 1800.00,
        "payments_already_made": 0,
        "billing_months": 12,
        "discount_percentage": 0,
        "discount_type": None,
        "includes_water_charges": False,
        "water_charges_amount": 0,
        "council_tax_only_amount": 0,
        "billing_period_start": "2025-04-01",
        "billing_period_end": "2026-03-31",
    }


@pytest.fixture
def matching_sf_data():
    """Salesforce data that matches the full_year_extraction."""
    return {
        "applicant_name": "John Smith",
        "property_address": "42 High Street, Bromley BR1 1AA",
        "record_id": "a0B5f000001ABC12",
    }
